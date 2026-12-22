"""Core story operations: init, load, save, graph building."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def stable_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def read_json(path: Path) -> dict[str, Any]:
    with open(path) as f:
        return json.load(f)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")


def story_dir(world_path: Path, story_id: str) -> Path:
    """Resolve the story working directory.

    Supports two layouts:
    - storygen-native (default): stories/<story-id>/ containing story.json,
      passages/, playthroughs/, build/, graph.json
    - worldgen-native: stories/<story-id>.json + stories/passages/ +
      stories/playthroughs/ at world level.

    For worldgen-native worlds, returns stories/<story-id>/ anyway when it
    exists (mixed layout), else synthesizes the nested path for build artifacts
    while record I/O goes through the flat files.
    """
    nested = world_path / "stories" / story_id
    flat = world_path / "stories" / f"{story_id}.json"
    if nested.exists():
        return nested
    if flat.exists():
        # Worldgen-native: build artifacts still live nested; record I/O
        # resolves flat via _story_json_path/_passage_root.
        return nested
    return nested


def passages_dir(story_path: Path) -> Path:
    return story_path / "passages"


def _story_json_path(world_path: Path, story_id: str) -> Path:
    """Resolve the Story record file.

    Supports two layouts:
    - storygen-native: stories/<story-id>/story.json
    - worldgen-native: stories/<story-id>.json
    """
    nested = story_dir(world_path, story_id) / "story.json"
    if nested.exists():
        return nested
    flat = world_path / "stories" / f"{story_id}.json"
    if flat.exists():
        return flat
    raise FileNotFoundError(f"No Story record for {story_id!r} in {world_path / 'stories'}")


def _passage_root(world_path: Path, story_id: str) -> Path:
    """Resolve the passage directory for either layout."""
    nested = story_dir(world_path, story_id) / "passages"
    if nested.exists():
        return nested
    flat = world_path / "stories" / "passages"
    return flat


def load_story(world_path: Path, story_id: str) -> dict[str, Any]:
    return read_json(_story_json_path(world_path, story_id))


def save_story(world_path: Path, story: dict[str, Any]) -> None:
    story["updated_at"] = utc_now()
    # Write to whichever layout the story already uses; default nested.
    if (world_path / "stories" / f"{story['id']}.json").exists():
        write_json(world_path / "stories" / f"{story['id']}.json", story)
    else:
        write_json(story_dir(world_path, story["id"]) / "story.json", story)


def _find_passage_files(world_path: Path, story_id: str) -> list[Path]:
    root = _passage_root(world_path, story_id)
    if root.exists():
        return sorted(root.glob("*.json"))
    return []


def load_passages(story_path: Path) -> dict[str, dict[str, Any]]:
    """Load passages from a story directory.

    Tries nested layout first (stories/<story-id>/passages/), then falls back
    to worldgen-native flat layout (stories/passages/ relative to the world,
    filtered by the story_id recorded in each passage).
    """
    pdir = passages_dir(story_path)
    passages = {}
    if pdir.exists():
        for f in pdir.glob("*.json"):
            p = read_json(f)
            passages[p["id"]] = p
        return passages
    # Worldgen-native fallback: world_root/stories/passages/
    # story_path is <world>/stories/<story-id>, so world root is two levels up.
    world_stories = story_path.parent
    flat_dir = world_stories / "passages"
    if flat_dir.exists():
        story_id = story_path.name
        for f in flat_dir.glob("*.json"):
            p = read_json(f)
            if p.get("story_id") and p["story_id"] != story_id:
                continue
            passages[p["id"]] = p
    return passages


def load_passages_world(world_path: Path, story_id: str) -> dict[str, dict[str, Any]]:
    """Load passages for a story from a worldgen-native world package.

    Worldgen layout stores all passages under stories/passages/ regardless of
    story, so filter by story_id. Nested storygen layout is per-story already.
    """
    passages = {}
    for f in _find_passage_files(world_path, story_id):
        p = read_json(f)
        if p.get("story_id") and p["story_id"] != story_id:
            continue
        passages[p["id"]] = p
    return passages


def save_passage(story_path: Path, passage: dict[str, Any]) -> None:
    passage["updated_at"] = utc_now()
    pdir = passages_dir(story_path)
    if pdir.exists() or not (story_path.parent / "passages").exists():
        # Nested layout (or no flat layout yet): write nested.
        write_json(pdir / f"{passage['id']}.json", passage)
    else:
        # Worldgen-native flat layout already in use: write flat.
        write_json(story_path.parent / "passages" / f"{passage['id']}.json", passage)


def build_graph(story_path: Path) -> dict[str, Any]:
    """Build the passage graph: nodes, edges, reachability, endings."""
    passages = load_passages(story_path)
    start_id = None
    nodes = {}
    edges = []
    for pid, p in passages.items():
        nodes[pid] = {
            "title": p["title"],
            "is_start": p.get("is_start", False),
            "is_ending": p.get("is_ending", False),
            "choice_count": len(p.get("choices", [])),
        }
        if p.get("is_start"):
            start_id = pid
        for i, choice in enumerate(p.get("choices", [])):
            edges.append({
                "from": pid,
                "to": choice["target"],
                "choice_index": i,
                "text": choice["text"],
            })
    # reachability from start
    reachable = set()
    if start_id:
        frontier = [start_id]
        while frontier:
            node = frontier.pop()
            if node in reachable:
                continue
            reachable.add(node)
            for e in edges:
                if e["from"] == node and e["to"] in passages:
                    frontier.append(e["to"])
    unreachable = set(passages.keys()) - reachable
    endings = {pid for pid, p in passages.items() if p.get("is_ending")}
    story_id = next(
        (p["story_id"] for p in passages.values() if p.get("story_id")),
        story_path.name,
    )
    return {
        "story_id": story_id,
        "start_passage_id": start_id,
        "nodes": nodes,
        "edges": edges,
        "reachable": sorted(reachable),
        "unreachable": sorted(unreachable),
        "endings": sorted(endings),
        "passage_count": len(passages),
    }


def save_graph(story_path: Path) -> dict[str, Any]:
    graph = build_graph(story_path)
    write_json(story_path / "graph.json", graph)
    return graph
