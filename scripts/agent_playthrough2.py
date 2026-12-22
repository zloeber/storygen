#!/usr/bin/env python3
"""Agent playthrough #2: The Archivist's Path — deep chapel dive, files Ezra, completes census."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/home/zloeber/Projects/storygen/src")
from storygen.core import load_passages
from storygen.playtest import PlaytestState, _apply_effects, _eval_condition

world = Path("/tmp/saltmarsh-world")
passages = load_passages(world / "stories" / "salt-marsh")
accepted = {pid: p for pid, p in passages.items() if p["status"] == "accepted"}

state = PlaytestState()
current = "p-arrival"
steps = 0
visited = set()

# Archivist path: straight to chapel, force door, records room, get book, find Ezra, file everyone
path = {
    "p-arrival": 1,           # Say nothing, walk to chapel
    "p-chapel-approach": 0,   # Force the door
    "p-chapel-forced": 1,     # Search records room
    "p-chapel-records": 0,    # Take the book, meet whoever's arriving
    "p-meet-maren": 0,        # File myself (requires has_archivist_book)
    "p-end-filing": 0,        # The End
}

while steps < 15:
    p = accepted[current]
    steps += 1
    visited.add(current)

    print(f"\n{'='*60}")
    print(f"STEP {steps}: {p['title']} ({pid if (pid := current) else ''})")
    print(f"{'='*60}")
    print(p["body_markdown"][:250])
    if len(p["body_markdown"]) > 250:
        print("...")

    choices = p.get("choices", [])
    if p.get("is_ending"):
        print(f"\n*** ENDING: {p['title']} ***")
        break

    if not choices:
        print("\n*** DEAD END ***")
        break

    available = [(i, c) for i, c in enumerate(choices)
                 if all(_eval_condition(cd, state) for cd in c.get("conditions", []))]

    if not available:
        print(f"\n*** NO AVAILABLE CHOICES (gated) ***")
        for i, c in enumerate(choices):
            print(f"  {i}: {c['text']} -> {c['target']} conds={c.get('conditions', [])}")
        break

    # Use planned path if available
    if current in path:
        idx = path[current]
        if idx < len(available):
            chosen_idx, chosen = available[idx]
        else:
            chosen_idx, chosen = available[0]
    else:
        # Fallback: pick first available with world_refs
        chosen_idx, chosen = available[0]
        for i, c in available:
            if c.get("world_refs"):
                chosen_idx, chosen = i, c
                break

    print(f"\n  CHOICE: {chosen['text']} -> {chosen['target']}")

    _apply_effects(chosen.get("effects", []), state)
    state.events.append({
        "passage_id": current,
        "choice_index": chosen_idx,
        "timestamp": "2026-12-22T16:35:00Z",
        "state_snapshot": {
            "flags": dict(state.flags),
            "inventory": list(state.inventory),
            "relationships": {k: dict(v) for k, v in state.relationships.items()},
        },
    })

    current = chosen["target"]
    if current not in accepted:
        print(f"\n*** DANGLING: {current} ***")
        break

print(f"\n{'='*60}")
print(f"ARCHIVIST PATH COMPLETE")
print(f"{'='*60}")
print(f"Steps: {steps}")
print(f"Coverage: {len(visited)}/{len(accepted)} ({len(visited)/len(accepted)*100:.1f}%)")
print(f"Ending: {current}")
print(f"Flags: {sorted(state.flags.keys())}")
print(f"Items: {state.inventory}")
print(f"Relationships: {state.relationships}")