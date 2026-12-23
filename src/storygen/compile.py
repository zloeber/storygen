"""Twee 3 / SugarCube 2 compiler: passages → playable HTML."""

from __future__ import annotations

import json
import re
import subprocess
import uuid
from pathlib import Path
from typing import Any

from .core import load_passages, load_story, save_story

SUGARCUBE_PREAMBLE = """\
/* Storygen runtime preamble */
<<set $flags to $flags || {}>>
<<set $inventory to $inventory || []>>
<<set $relationships to $relationships || {}>>

<<widget "sgFlag">>
    <<if _args === undefined>>
        <<print false>>
    <<elseif _args.length === 1>>
        <<print $flags[_args[0]] || false>>
    <<else>>
        <<set $flags[_args[0]] to _args[1]>>
    <</if>>
<</widget>>

<<widget "sgHasItem">>
    <<print _args !== undefined && $inventory.indexOf(_args[0]) !== -1>>
<</widget>>

<<widget "sgAddItem">>
    <<run if (_args !== undefined && $inventory.indexOf(_args[0]) === -1) { $inventory.push(_args[0]); }>>
<</widget>>

<<widget "sgRel">>
    <<print _args !== undefined && $relationships[_args[0]] && $relationships[_args[0]][_args[1]] || 0>>
<</widget>>

<<widget "sgSetRel">>
    <<run if (_args !== undefined) {
        if (!$relationships[_args[0]]) { $relationships[_args[0]] = {}; }
        $relationships[_args[0]][_args[1]] = ($relationships[_args[0]][_args[1]] || 0) + _args[2];
    }>>
<</widget>>
"""


def _escape_twee(text: str) -> str:
    """Escape characters that conflict with Twee/SugarCube syntax."""
    return text.replace("[", "(").replace("]", ")").replace("<", "(").replace(">", ")")


def _sq_string(s: str) -> str:
    """Wrap a string in SugarCube-compatible single quotes, escaping internal quotes."""
    escaped = s.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def _compile_condition(cond: dict[str, Any]) -> str:
    """Compile a condition dict to SugarCube <<if>> expression."""
    op = cond.get("op", "is_true")
    if "flag" in cond:
        flag = _sq_string(cond["flag"])
        if op == "is_true":
            return f"$flags[{flag}]"
        elif op == "is_false":
            return f"!$flags[{flag}]"
        elif op == "equals":
            return f"$flags[{flag}] === {json.dumps(cond.get('value'))}"
        elif op == "not_equals":
            return f"$flags[{flag}] !== {json.dumps(cond.get('value'))}"
    elif "item" in cond:
        item = _sq_string(cond["item"])
        if op == "has":
            return f"$inventory.includes({item})"
        elif op == "has_not":
            return f"!$inventory.includes({item})"
    return "true"


def _compile_effects(effects: list[dict[str, Any]]) -> str:
    """Compile effects list to inline SugarCube macros.

    Effects are emitted as inline <<run>>/<<set>> rather than widget calls:
    SugarCube 2.30 does not bind _args for widgets invoked in passage-body
    macro position, so <<sgAddItem 'x'>> would fail with _args undefined.
    Inline macros carry their arguments literally and always work.
    """
    parts = []
    for eff in effects:
        if "set_flag" in eff:
            flag = _sq_string(eff["set_flag"])
            val = json.dumps(eff.get("value", True))
            parts.append(f"<<set $flags[{flag}] to {val}>>")
        elif "add_item" in eff:
            item = _sq_string(eff["add_item"])
            parts.append(
                f"<<run if ($inventory.indexOf({item}) === -1) {{ $inventory.push({item}); }}>>"
            )
        elif "remove_item" in eff:
            item = _sq_string(eff["remove_item"])
            parts.append(f"<<run $inventory.remove({item})>>")
        elif "set_rel" in eff:
            rel = eff["set_rel"]
            char = _sq_string(rel["character"])
            trait = _sq_string(rel["trait"])
            delta = rel.get("delta", 1)
            parts.append(
                f"<<run if (!$relationships[{char}]) {{ $relationships[{char}] = {{}}; }} "
                f"$relationships[{char}][{trait}] = ($relationships[{char}][{trait}] || 0) + {delta}>>"
            )
    return " ".join(parts)


def _compile_choice(choice: dict[str, Any], id_to_title: dict[str, str]) -> str:
    """Compile a single choice to Twee link syntax with conditions/effects."""
    target_id = choice["target"]
    target = id_to_title.get(target_id, _escape_twee(target_id))
    text = choice["text"]
    conditions = choice.get("conditions", [])
    effects = choice.get("effects", [])

    link = f"[[{text}->{target}]]"

    if not conditions and not effects:
        return link

    cond_exprs = [_compile_condition(c) for c in conditions]
    effect_code = _compile_effects(effects)

    if cond_exprs:
        cond_str = " and ".join(cond_exprs)
        if effect_code:
            return f"<<if {cond_str}>>{link} {effect_code}<</if>>"
        return f"<<if {cond_str}>>{link}<</if>>"
    else:
        return f"{link} {effect_code}"


def _markdown_to_sugarcube(md: str) -> str:
    """Convert markdown to SugarCube-compatible text."""
    lines = md.split("\n")
    out = []
    for line in lines:
        if line.strip().startswith("[[") or line.strip().startswith("<<"):
            out.append(line)
            continue
        line = re.sub(r"\*([^*]+)\*", r"''\1''", line)
        line = re.sub(r"`([^`]+)`", r"@@\1@@", line)
        out.append(line)
    return "\n".join(out)


def compile_twee(world_path: Path, story_id: str) -> Path:
    """Compile accepted passages to Twee 3 source. Returns path to .twee file."""
    story_path = world_path / "stories" / story_id
    story = load_story(world_path, story_id)
    passages = load_passages(story_path)

    accepted = {pid: p for pid, p in passages.items() if p["status"] == "accepted"}
    if not accepted:
        raise ValueError(f"No accepted passages in story '{story_id}'")

    # Build id→title map for link resolution
    id_to_title = {pid: _escape_twee(p["title"]) for pid, p in accepted.items()}

    ifid = str(uuid.uuid4())

    lines = []
    lines.append(":: StoryTitle")
    lines.append(story["title"])
    lines.append("")
    lines.append(":: StoryData")
    lines.append(json.dumps({
        "ifid": ifid,
        "format": "sugarcube-2",
        "start": id_to_title.get(
            next((pid for pid, p in accepted.items() if p.get("is_start")), ""),
            None
        ),
    }))
    lines.append("")

    # StoryInit passage with preamble
    lines.append(":: StoryInit [widget]")
    lines.append(SUGARCUBE_PREAMBLE.strip())
    lines.append("")

    # Passage order: start first, then alphabetical by title
    start_passages = [p for p in accepted.values() if p.get("is_start")]
    other_passages = sorted(
        [p for p in accepted.values() if not p.get("is_start")],
        key=lambda p: p["title"].lower(),
    )

    for p in start_passages + other_passages:
        title = _escape_twee(p["title"])
        tags = []
        if p.get("is_ending"):
            tags.append("done")
        for tag in p.get("tags", []):
            tags.append(tag)

        header = f":: {title}"
        if tags:
            header += " [" + " ".join(tags) + "]"
        lines.append(header)
        lines.append(_markdown_to_sugarcube(p["body_markdown"]))
        lines.append("")

        for choice in p.get("choices", []):
            lines.append(_compile_choice(choice, id_to_title))
        lines.append("")

    twee_path = story_path / "build" / "story.twee"
    twee_path.parent.mkdir(parents=True, exist_ok=True)
    twee_path.write_text("\n".join(lines))
    return twee_path


def compile_html(world_path: Path, story_id: str, tweego_path: str = "tweego") -> Path:
    """Compile story to standalone HTML. Returns path to .html file."""
    story_path = world_path / "stories" / story_id
    twee_path = compile_twee(world_path, story_id)
    html_path = story_path / "build" / "story.html"

    # Lint the Twee source before handing it to tweego
    from .lint import lint_twee
    report = lint_twee(twee_path)
    if not report.ok:
        errs = "\n".join(f"  [{i.severity}] {i.code}: {i.message}" for i in report.issues)
        raise RuntimeError(f"Twee lint failed ({len(report.errors)} errors):\n{errs}")

    import os
    env = os.environ.copy()
    tweego_dir = Path.home() / ".local" / "share" / "tweego" / "storyformats"
    if tweego_dir.exists():
        env["TWEEGO_PATH"] = str(tweego_dir)

    result = subprocess.run(
        [tweego_path, str(twee_path), "-o", str(html_path), "-f", "sugarcube-2"],
        capture_output=True,
        text=True,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(f"tweego failed:\n{result.stderr}\n{result.stdout}")

    story = load_story(world_path, story_id)
    story["status"] = "compiled"
    save_story(world_path, story)

    return html_path
