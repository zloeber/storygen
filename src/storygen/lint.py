"""Twee 3 / SugarCube 2 artifact linter: validate compiled output before runtime."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class LintIssue:
    severity: str  # error, warning
    code: str
    message: str
    line: int | None = None


@dataclass
class LintReport:
    source: str
    issues: list[LintIssue] = field(default_factory=list)

    @property
    def errors(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [
                {"severity": i.severity, "code": i.code, "message": i.message, "line": i.line}
                for i in self.issues
            ],
        }


def _parse_passages(twee_text: str) -> dict[str, dict]:
    """Parse Twee 3 source into passages: name -> {tags, body, line}."""
    passages = {}
    current_name = None
    current_tags = []
    current_body = []
    current_line = 0

    for line_no, line in enumerate(twee_text.split("\n"), 1):
        # Passage header: :: Name [tags]
        m = re.match(r"^:: (.+?)(?: \[(.+?)])?$", line)
        if m:
            if current_name:
                passages[current_name] = {
                    "tags": current_tags,
                    "body": "\n".join(current_body),
                    "line": current_line,
                }
            current_name = m.group(1)
            current_tags = m.group(2).split() if m.group(2) else []
            current_body = []
            current_line = line_no
            continue
        if current_name:
            current_body.append(line)

    if current_name:
        passages[current_name] = {
            "tags": current_tags,
            "body": "\n".join(current_body),
            "line": current_line,
        }

    return passages


def _extract_widgets(twee_text: str) -> dict[str, int]:
    """Find all widget definitions: name -> line number."""
    widgets = {}
    for line_no, line in enumerate(twee_text.split("\n"), 1):
        m = re.match(r'^<<widget\s+"([^"]+)"', line)
        if m:
            widgets[m.group(1)] = line_no
    return widgets


def _extract_widget_calls(twee_text: str) -> list[tuple[str, int]]:
    """Find all widget calls: [(name, line), ...]."""
    calls = []
    for line_no, line in enumerate(twee_text.split("\n"), 1):
        for m in re.finditer(r"<<(\w+)\s", line):
            name = m.group(1)
            # Skip SugarCube built-ins and control macros
            if name in ("if", "else", "elseif", "set", "print", "run", "include",
                        "return", "script", "scripting", "for", "each", "nop",
                        "macro", "widget", "custom", "cache", "automacro", "chapter"):
                continue
            calls.append((name, line_no))
    return calls


def _extract_links(body: str) -> list[tuple[str, int]]:
    """Extract [[text->target]] links from passage body. Returns [(target, offset), ...]."""
    links = []
    for m in re.finditer(r"\[\[(.+?)->(.+?)\]\]", body):
        links.append((m.group(2).strip(), m.start()))
    # Also [[target]] simple links
    for m in re.finditer(r"\[\[([^->\]]+)\]\]", body):
        links.append((m.group(1).strip(), m.start()))
    return links


def lint_twee(twee_path: Path) -> LintReport:
    """Lint a compiled Twee 3 file for structural and semantic errors."""
    text = twee_path.read_text()
    report = LintReport(source=str(twee_path))

    passages = _parse_passages(text)
    widgets = _extract_widgets(text)
    widget_calls = _extract_widget_calls(text)

    # 1. Required special passages
    if "StoryTitle" not in passages:
        report.issues.append(LintIssue("error", "missing_story_title", "No :: StoryTitle passage"))
    if "StoryData" not in passages:
        report.issues.append(LintIssue("error", "missing_story_data", "No :: StoryData passage"))

    # 2. StoryData must have a start passage that exists
    if "StoryData" in passages:
        import json
        try:
            data = json.loads(passages["StoryData"]["body"].strip())
            start = data.get("start")
            if not start:
                report.issues.append(LintIssue("error", "no_start", "StoryData has no 'start' field"))
            elif start not in passages:
                report.issues.append(LintIssue(
                    "error", "start_not_found",
                    f"StoryData start '{start}' does not match any passage",
                    line=passages["StoryData"]["line"],
                ))
        except json.JSONDecodeError as e:
            report.issues.append(LintIssue(
                "error", "invalid_story_data",
                f"StoryData is not valid JSON: {e}",
                line=passages["StoryData"]["line"],
            ))

    # 3. Widget calls must have definitions
    call_names = {name for name, _ in widget_calls}
    for name in sorted(call_names - set(widgets.keys())):
        # Find first occurrence line
        line = next((ln for n, ln in widget_calls if n == name), None)
        report.issues.append(LintIssue(
            "error", "undefined_widget",
            f"Widget '<<{name}>>' is called but never defined",
            line=line,
        ))

    # 4. Link targets must resolve to passage names
    all_passage_names = set(passages.keys())
    for pname, pdata in passages.items():
        if pname in ("StoryTitle", "StoryData", "StoryInit", "StoryAuthor",
                     "StorySubtitle", "StoryBanner", "StoryCaption", "StoryMenu",
                     "StoryShare", "PassageDone", "PassageFooter", "PassageHeader",
                     "PassageReady"):
            continue
        for target, offset in _extract_links(pdata["body"]):
            if target not in all_passage_names:
                report.issues.append(LintIssue(
                    "error", "dangling_link",
                    f"Passage '{pname}' links to '{target}' which does not exist",
                    line=pdata["line"],
                ))

    # 5. Balanced <<if>> / <</if>>
    for pname, pdata in passages.items():
        body = pdata["body"]
        opens = len(re.findall(r"<<if\b", body))
        closes = len(re.findall(r"<</if>>", body))
        if opens != closes:
            report.issues.append(LintIssue(
                "error", "unbalanced_if",
                f"Passage '{pname}': {opens} <<if>> vs {closes} <</if>>",
                line=pdata["line"],
            ))

    # 6. Balanced <<widget>> / <</widget>>
    for pname, pdata in passages.items():
        body = pdata["body"]
        opens = len(re.findall(r'<<widget\s+"', body))
        closes = len(re.findall(r"<</widget>>", body))
        if opens != closes:
            report.issues.append(LintIssue(
                "error", "unbalanced_widget",
                f"Passage '{pname}': {opens} <<widget>> vs {closes} <</widget>>",
                line=pdata["line"],
            ))

    # 7. Widget definitions should be in StoryInit or a [widget]-tagged passage
    widget_passages = {n for n, d in passages.items() if "widget" in d["tags"]}
    for wname, wline in widgets.items():
        # Find which passage this widget is in
        in_widget_passage = False
        for pname, pdata in passages.items():
            if pdata["line"] <= wline:
                last_pname = pname
        if "widget" not in passages.get(last_pname, {}).get("tags", []):
            report.issues.append(LintIssue(
                "warning", "widget_outside_widget_passage",
                f"Widget '{wname}' defined in non-widget passage '{last_pname}'",
                line=wline,
            ))

    # 8. Empty passages (no body, no choices)
    for pname, pdata in passages.items():
        if pname in ("StoryTitle", "StoryData"):
            continue
        body = pdata["body"].strip()
        if not body:
            report.issues.append(LintIssue(
                "warning", "empty_passage",
                f"Passage '{pname}' is empty",
                line=pdata["line"],
            ))

    # 9. Duplicate passage names
    seen = {}
    for line_no, line in enumerate(text.split("\n"), 1):
        m = re.match(r"^:: (.+?)(?: \[(.+?)])?$", line)
        if m:
            name = m.group(1)
            if name in seen:
                report.issues.append(LintIssue(
                    "warning", "duplicate_passage",
                    f"Passage '{name}' defined twice (lines {seen[name]} and {line_no})",
                    line=line_no,
                ))
            else:
                seen[name] = line_no

    # 10. JS method sanity in widget bodies (catch pushUnique-style errors)
    js_methods = {
        "pushUnique": "Array.prototype.pushUnique does not exist in JS/SugarCube. Use indexOf + push.",
        "includes": "Array.prototype.includes may not exist in older SugarCube targets. Use indexOf.",
    }
    for pname, pdata in passages.items():
        body = pdata["body"]
        for method, msg in js_methods.items():
            if f".$inventory.{method}(" in body or f".$flags.{method}(" in body:
                report.issues.append(LintIssue(
                    "warning", "js_method_compat",
                    f"Passage '{pname}': {msg}",
                    line=pdata["line"],
                ))

    return report
