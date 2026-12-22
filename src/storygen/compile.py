"""Twee 3 / SugarCube 2 compiler: passages → playable HTML."""

from __future__ import annotations

import json
import re
import subprocess
import uuid
from pathlib import Path
from typing import Any

from .core import load_passages, load_story, write_json

SUGARCUBE_PREAMBLE = """\
/* Storygen runtime preamble */
<<set $flags to $flags || {}>>
<<set $inventory to $inventory || []>>
<<set $relationships to $relationships || {}>>

/* Helper macros */
<<macro "flag" (...args)>>
{{(args.length === 1) ? ($flags[args[0]] || false) : ($flags[args[0]] = args[1])}}
<</macro>>

<<macro "hasItem" (itemName)>>
$inventory.includes(itemName)
<</macro>>

<<macro "addItem" (itemName)>>
<<run $inventory.pushUnique(itemName)>>
<</macro>>

<<macro "rel" (character, trait)>>
($relationships[character] && $relationships[character][trait]) || 0
<</macro>>

<<macro "setRel" (character, trait, delta)>>
<<run $relationships[character] = $relationships[character] || {};
$relationships[character][trait] = ($relationships[character][trait] || 0) + delta>>
<</macro>>
"""


def _escape_twee(text: str) -> str:
    """Escape characters that conflict with Twee/SugarCube syntax."""
    # Twee passage names can't contain [] or <>
    return text.replace("[", "(").replace("]", ")").replace("<", "(").replace(">", ")")


def _compile_condition(cond: dict[str, Any]) -> str:
    """Compile a condition dict to SugarCube <<if>> expression."""
    op = cond.get("op", "is_true")
    if "flag" in cond:
        flag = cond["flag"]
        if op == "is_true":
            return f"$flags['{flag}']"
        elif op == "is_false":
            return f"!$flags['{flag}']"
        elif op == "equals":
            return f"$flags['{flag}'] === {json.dumps(cond.get('value'))}"
        elif op == "not_equals":
            return f"$flags['{flag}'] !== {json.dumps(cond.get('value'))}"
    elif "item" in cond:
        item = cond["item"]
        if op == "has":
            return f"$inventory.includes('{item}')"
        elif op == "has_not":
            return f"!$inventory.includes('{item}')"
    return "true"


def _compile_effects(effects: list[dict[str, Any]]) -> str:
    """Compile effects list to SugarCube macro calls."""
    parts = []
    for eff in effects:
        if "set_flag" in eff:
            val = json.dumps(eff.get("value", True))
            parts.append(f"<<set $flags['{eff['set_flag']}'] to {val}>>")
        elif "add_item" in eff:
            parts.append(f"<<addItem '{eff['add_item']}'>>")
        elif "remove_item" in eff:
            parts.append(f"<<run $inventory.remove('{eff['remove_item']}')>>")
        elif "set_rel" in eff:
            rel = eff["set_rel"]
            parts.append(
                f"<<setRel '{rel['character']}' '{rel['trait']}' {rel.get('delta', 1)}>>"
            )
    return " ".join(parts)


def _compile_choice(choice: dict[str, Any]) -> str:
    """Compile a single choice to Twee link syntax with conditions/effects."""
    target = _escape_twee(choice["target"])
    text = choice["text"]
    conditions = choice.get("conditions", [])
    effects = choice.get("effects", [])

    link = f"[[{text}->{target}|{target}]]"

    if not conditions and not effects:
        return link

    # Build conditional link with effects
    cond_exprs = []
    for cond in conditions:
        cond_exprs.append(_compile_condition(cond))

    effect_code = _compile_effects(effects)

    if cond_exprs:
        cond_str = " and ".join(cond_exprs)
        if effect_code:
            return f"<<if {cond_str}>>{link} {_compile_effects(effects)}<</if>>"
        return f"<<if {cond_str}>>{link}<</if>>"
    else:
        return f"{link} {effect_code}"


def _markdown_to_sugarcube(md: str) -> str:
    """Convert markdown to SugarCube-compatible text.

    SugarCube uses its own wiki markup, but handles basic markdown-ish things:
    - **bold** -> **bold** (same)
    - *italic* -> ''italic''
    - `code` -> @@code@@
    - Links [[text->target]] pass through
    - Paragraphs separated by blank lines
    """
    lines = md.split("\n")
    out = []
    for line in lines:
        # Preserve existing SugarCube links and macros
        if line.strip().startswith("[[") or line.strip().startswith("<<"):
            out.append(line)
            continue
        # Convert markdown italic to SugarCube ''
        line = re.sub(r"\*([^*]+)\*", r"''\1''", line)
        # Convert markdown code to SugarCube @@
        line = re.sub(r"`([^`]+)`", r"@@\1@@", line)
        out.append(line)
    return "\n".join(out)


def compile_twee(world_path: Path, story_id: str) -> Path:
    """Compile accepted passages to Twee 3 source. Returns path to .twee file."""
    story_path = world_path / "stories" / story_id
    story = load_story(world_path, story_id)
    passages = load_passages(story_path)

    # Filter to accepted passages only
    accepted = {pid: p for pid, p in passages.items() if p["status"] == "accepted"}
    if not accepted:
        raise ValueError(f"No accepted passages in story '{story_id}'")

    # Generate IFID
    ifid = str(uuid.uuid4())

    lines = []
    lines.append(":: StoryTitle")
    lines.append(story["title"])
    lines.append("")
    lines.append(":: StoryData")
    lines.append(json.dumps({
        "ifid": ifid,
        "format": "sugarcube-2",
        "start": next((p["title"] for p in accepted.values() if p.get("is_start")), None),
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

        # Compile choices
        for choice in p.get("choices", []):
            lines.append(_compile_choice(choice))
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

    # Update story status
    story = load_story(world_path, story_id)
    story["status"] = "compiled"
    write_json(story_path / "story.json", story)

    return html_path
