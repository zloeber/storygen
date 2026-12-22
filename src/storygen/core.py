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
    return world_path / "stories" / story_id


def passages_dir(story_path: Path) -> Path:
    return story_path / "passages"


def load_story(world_path: Path, story_id: str) -> dict[str, Any]:
    return read_json(story_dir(world_path, story_id) / "story.json")


def save_story(world_path: Path, story: dict[str, Any]) -> None:
    story["updated_at"] = utc_now()
    write_json(story_dir(world_path, story["id"]) / "story.json", story)


def load_passages(story_path: Path) -> dict[str, dict[str, Any]]:
    pdir = passages_dir(story_path)
    if not pdir.exists():
        return {}
    passages = {}
    for f in pdir.glob("*.json"):
        p = read_json(f)
        passages[p["id"]] = p
    return passages


def save_passage(story_path: Path, passage: dict[str, Any]) -> None:
    passage["updated_at"] = utc_now()
    write_json(passages_dir(story_path) / f"{passage['id']}.json", passage)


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
    return {
        "story_id": read_json(story_path / "story.json")["id"],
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
