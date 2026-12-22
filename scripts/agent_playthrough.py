#!/usr/bin/env python3
"""Agent playthrough: The Salt Marsh v2 — thoughtful explorer personality.

Simulates a player who:
- Reads the prose carefully
- Explores side content before converging
- Tries to gather all information before making the final choice
- Cares about character relationships (Tomas, Maren, Wren)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/home/zloeber/Projects/storygen/src")
from storygen.core import load_passages, load_story
from storygen.playtest import PlaytestState, _apply_effects, _eval_condition

world = Path("/tmp/saltmarsh-world")
passages = load_passages(world / "stories" / "salt-marsh")
accepted = {pid: p for pid, p in passages.items() if p["status"] == "accepted"}

state = PlaytestState()
current = "p-arrival"
steps = 0
log = []

def show(pid):
    p = accepted[pid]
    print(f"\n{'='*60}")
    print(f"PASSAGE: {p['title']} ({pid})")
    print(f"{'='*60}")
    print(p["body_markdown"][:300])
    if len(p["body_markdown"]) > 300:
        print("...")
    print()
    for i, c in enumerate(p.get("choices", [])):
        conds = c.get("conditions", [])
        effs = c.get("effects", [])
        avail = all(_eval_condition(cd, state) for cd in conds)
        marker = ">>" if avail else "  "
        cond_str = f" [GATED: {json.dumps(conds)}]" if conds else ""
        eff_str = f" [effects: {json.dumps(effs)}]" if effs else ""
        print(f"  {marker} {i}: {c['text']} -> {c['target']}{cond_str}{eff_str}")
    print(f"\n  State: flags={list(state.flags.keys())}, items={state.inventory}")
    print(f"  Relationships: {state.relationships}")

# Agent playthrough: gather everything, then decide
# Path: arrival -> dune -> wren -> tomas -> maren -> chapel -> records -> find ezra -> ending

path_plan = [
    # Act I: Arrival + orientation
    ("p-arrival", 2),   # Climb the dune (orientation, meet Wren)
    ("p-dune", 0),      # Ask Wren about holdouts
    ("p-wren-holdouts", 1),  # Ask Wren to row to Maren
    # Act II: Gathering - Tomas
    ("p-maren-flats", 0),    # Give me the four names
    ("p-four-names", 1),     # Ask Maren what the wind knows
    ("p-wind-secret", 2),    # Find Ezra first
    ("p-find-ezra", 0),      # Count Ezra (requires has_archivist_book - we don't have it yet)
    # Backtrack: need the book
    ("p-find-ezra", 2),      # Take Ezra's book and leave
    # Act II continued: Maren again
    ("p-end-counting", None),  # Ending: The Counting
]

# Actually play it properly with state
current = "p-arrival"
visited = set()

while steps < 20:
    p = accepted[current]
    steps += 1
    visited.add(current)
    show(current)

    if p.get("is_ending"):
        print(f"\n*** ENDING REACHED: {p['title']} ***")
        break

    choices = p.get("choices", [])
    if not choices:
        print("\n*** DEAD END ***")
        break

    # Agent strategy: pick the most informative available choice
    available = []
    for i, c in enumerate(choices):
        if all(_eval_condition(cd, state) for cd in c.get("conditions", [])):
            available.append((i, c))

    if not available:
        print("\n*** NO AVAILABLE CHOICES ***")
        break

    # Agent picks: prefer unvisited targets, prefer choices with world_refs, prefer effects
    scored = []
    for i, c in available:
        score = 0
        if c["target"] not in visited:
            score += 10
        if c.get("world_refs"):
            score += 5
        if c.get("effects"):
            score += 3
        if c.get("conditions"):
            score += 2  # gated choices are interesting
        scored.append((score, i, c))

    scored.sort(reverse=True)
    _, chosen_idx, chosen = scored[0]

    print(f"\n  AGENT CHOICE: {chosen_idx} - {chosen['text']} -> {chosen['target']}")

    _apply_effects(chosen.get("effects", []), state)
    state.events.append({
        "passage_id": current,
        "choice_index": chosen_idx,
        "timestamp": "2026-12-22T16:30:00Z",
        "state_snapshot": {
            "flags": dict(state.flags),
            "inventory": list(state.inventory),
            "relationships": {k: dict(v) for k, v in state.relationships.items()},
        },
    })

    current = chosen["target"]
    if current not in accepted:
        print(f"\n*** DANGLING TARGET: {current} ***")
        break

print(f"\n{'='*60}")
print(f"PLAYTHROUGH COMPLETE")
print(f"{'='*60}")
print(f"Steps: {steps}")
print(f"Passages visited: {len(visited)}/{len(accepted)}")
print(f"Coverage: {len(visited)/len(accepted)*100:.1f}%")
print(f"Ending: {current if accepted[current].get('is_ending') else 'none'}")
print(f"Flags: {sorted(state.flags.keys())}")
print(f"Items: {state.inventory}")
print(f"Relationships: {state.relationships}")