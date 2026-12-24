"""Deterministic passage graph validation."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .continuity import check_continuity
from .core import load_passages, load_story


@dataclass
class ValidationIssue:
    severity: str  # error, warning
    code: str
    message: str
    passage_id: str | None = None


@dataclass
class ValidationReport:
    story_id: str
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "story_id": self.story_id,
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [
                {
                    "severity": i.severity,
                    "code": i.code,
                    "message": i.message,
                    "passage_id": i.passage_id,
                }
                for i in self.issues
            ],
        }


def validate_story(world_path: Path, story_id: str) -> ValidationReport:
    story_path = world_path / "stories" / story_id
    passages = load_passages(story_path)
    report = ValidationReport(story_id=story_id)

    if not passages:
        report.issues.append(ValidationIssue("error", "no_passages", "Story has no passages"))
        return report

    # Check start passage
    starts = [pid for pid, p in passages.items() if p.get("is_start")]
    if len(starts) == 0:
        report.issues.append(ValidationIssue("error", "no_start", "No passage marked is_start"))
    elif len(starts) > 1:
        report.issues.append(
            ValidationIssue("error", "multiple_starts", f"Multiple start passages: {starts}")
        )

    start_id = starts[0] if starts else None

    # Check endings
    endings = [pid for pid, p in passages.items() if p.get("is_ending")]
    if not endings:
        report.issues.append(
            ValidationIssue("warning", "no_endings", "No passages marked is_ending")
        )

    # Build edge set and check dangling targets
    edge_targets: dict[str, list[str]] = {}
    for pid, p in passages.items():
        targets = []
        for i, choice in enumerate(p.get("choices", [])):
            target = choice["target"]
            targets.append(target)
            if target not in passages:
                report.issues.append(ValidationIssue(
                    "error", "dangling_target",
                    f"Passage '{pid}' choice {i} targets nonexistent passage '{target}'",
                    passage_id=pid,
                ))
        edge_targets[pid] = targets

    # Reachability from start
    reachable: set[str] = set()
    if start_id:
        frontier = [start_id]
        while frontier:
            node = frontier.pop()
            if node in reachable:
                continue
            reachable.add(node)
            for target in edge_targets.get(node, []):
                if target in passages:
                    frontier.append(target)

    unreachable = set(passages.keys()) - reachable
    for pid in sorted(unreachable):
        report.issues.append(ValidationIssue(
            "warning", "unreachable",
            f"Passage '{pid}' is not reachable from start",
            passage_id=pid,
        ))

    # Ending reachability
    for eid in endings:
        if eid not in reachable:
            report.issues.append(ValidationIssue(
                "error", "unreachable_ending",
                f"Ending '{eid}' is not reachable from start",
                passage_id=eid,
            ))

    # Dead ends (non-ending passages with no choices)
    for pid, p in passages.items():
        if not p.get("is_ending") and len(p.get("choices", [])) == 0:
            report.issues.append(ValidationIssue(
                "warning", "dead_end",
                f"Passage '{pid}' is not an ending but has no choices",
                passage_id=pid,
            ))

    # Endings with choices: the playtest engine stops at an ending before
    # rendering its choices, so every choice on an ending passage is a
    # selection path that can never be taken. Either drop the choices or
    # un-mark the passage as an ending.
    for pid, p in passages.items():
        if p.get("is_ending") and p.get("choices"):
            report.issues.append(ValidationIssue(
                "error", "ending_with_choices",
                f"Ending '{pid}' has {len(p['choices'])} choice(s) but the engine stops "
                f"at endings — these selection paths are unreachable: "
                + ", ".join(
                    f"'{c.get('text', c.get('target'))}' -> {c['target']}" for c in p["choices"]
                ),
                passage_id=pid,
            ))

    # Endings that are also hubs: a non-ending passage whose only inbound
    # edges come from endings is only reachable through those dead choices.
    inbound: dict[str, list[str]] = {}
    for pid, p in passages.items():
        for choice in p.get("choices", []):
            inbound.setdefault(choice["target"], []).append(pid)
    for eid in endings:
        sources = inbound.get(eid, [])
        if sources and all(src in endings for src in sources):
            report.issues.append(ValidationIssue(
                "error", "ending_hub_from_endings",
                f"Ending '{eid}' is only reachable from other endings "
                f"({', '.join(sorted(sources))}); no live selection path reaches it",
                passage_id=eid,
            ))

    # Flag coverage: flags set by effects vs flags tested by conditions
    flags_set: set[str] = set()
    flags_tested: set[str] = set()
    for pid, p in passages.items():
        for choice in p.get("choices", []):
            for effect in choice.get("effects", []):
                if "set_flag" in effect:
                    flags_set.add(effect["set_flag"])
            for cond in choice.get("conditions", []):
                if "flag" in cond:
                    flags_tested.add(cond["flag"])

    undeclared = flags_tested - flags_set
    for flag in sorted(undeclared):
        report.issues.append(ValidationIssue(
            "warning", "undeclared_flag",
            f"Flag '{flag}' is tested but never set by any effect",
        ))

    # Items coverage
    items_added: set[str] = set()
    items_tested: set[str] = set()
    for pid, p in passages.items():
        for choice in p.get("choices", []):
            for effect in choice.get("effects", []):
                if "add_item" in effect:
                    items_added.add(effect["add_item"])
            for cond in choice.get("conditions", []):
                if "item" in cond:
                    items_tested.add(cond["item"])

    undeclared_items = items_tested - items_added
    for item in sorted(undeclared_items):
        report.issues.append(ValidationIssue(
            "warning", "undeclared_item",
            f"Item '{item}' is tested but never added by any effect",
        ))

    # World refs resolution (soft check — we don't have the world here, just report)
    for pid, p in passages.items():
        for ref in p.get("world_refs", []):
            if not ref.startswith(("e-", "a-", "ev-", "r-")):
                report.issues.append(ValidationIssue(
                    "warning", "suspicious_world_ref",
                    f"Passage '{pid}' world_ref '{ref}' doesn't match expected prefix",
                    passage_id=pid,
                ))

    # Prose continuity: unestablished nouns in choices, convergent siblings.
    try:
        story = load_story(world_path, story_id)
        entity_labels: dict[str, str] = {}
        for eid in story.get("world_entity_ids", []):
            epath = world_path / "entities" / f"{eid}.json"
            if epath.exists():
                data = json.loads(epath.read_text())
                label = data.get("label", eid)
                aliases = data.get("aliases") or []
                entity_labels[eid] = f"{label} {' '.join(aliases)}".strip()
    except Exception:
        entity_labels = {}
    continuity = check_continuity(passages, story_id, entity_labels=entity_labels)
    for issue in continuity.issues:
        report.issues.append(ValidationIssue(
            issue.severity, issue.code, issue.message, passage_id=issue.passage_id,
        ))

    return report
