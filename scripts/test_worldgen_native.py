#!/usr/bin/env python3
"""Test storygen against a worldgen-native flat layout world."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

WORLD = Path("/tmp/wg-native-world")
if WORLD.exists():
    shutil.rmtree(WORLD)

# Build a worldgen-native world: init_world layout + stories/ flat records
sys.path.insert(0, "/home/zloeber/Projects/zachs-assistant/.metagit/worldgen/worldgen/src")
from worldgen.utils import utc_now, write_json
from worldgen.world import init_world

init_world(WORLD, name="Native Test World", description="Worldgen-native layout test")

# Story record: flat stories/salt-marsh.json
write_json(WORLD / "stories" / "salt-marsh.json", {
    "id": "salt-marsh",
    "kind": "Story",
    "contract_version": "1.0.0",
    "created_at": utc_now(),
    "status": "writing",
    "title": "The Salt Marsh",
    "premise": "Test story in worldgen-native layout.",
    "themes": ["test"],
    "world_entity_ids": [],
    "target_format": "sugarcube-2",
    "start_passage_id": "p-start",
})

# Passages: flat stories/passages/*.json with story_id
for pid, title, body, is_start, is_ending, choices in [
    ("p-start", "Arrival", "You arrive.", True, False, [
        {"text": "Enter", "target": "p-middle"},
    ]),
    ("p-middle", "The Middle", "Halfway.", False, False, [
        {"text": "Continue", "target": "p-end"},
    ]),
    ("p-end", "The End", "Done.", False, True, []),
]:
    write_json(WORLD / "stories" / "passages" / f"{pid}.json", {
        "id": pid,
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "accepted",
        "story_id": "salt-marsh",
        "title": title,
        "body_markdown": body,
        "is_start": is_start,
        "is_ending": is_ending,
        "choices": choices,
        "world_refs": [],
    })

SG = "/home/zloeber/Projects/storygen"

def run(*args, expect=0):
    r = subprocess.run(["uv", "run", "storygen", *args], capture_output=True, text=True, cwd=SG)
    status = "OK" if r.returncode == expect else "FAIL"
    print(f"[{status}] storygen {' '.join(args)}")
    if r.returncode != expect:
        print(r.stdout[-500:])
        print(r.stderr[-500:])
    return r

# show
r = run("show", str(WORLD), "salt-marsh")
data = json.loads(r.stdout)
assert data["passage_count"] == 3, f"expected 3 passages, got {data['passage_count']}"
assert data["graph"]["start_passage_id"] == "p-start"

# validate
run("validate", str(WORLD), "salt-marsh")

# playtest
r = run("playtest", str(WORLD), "salt-marsh", "--personality", "cautious")
data = json.loads(r.stdout)
assert data["steps"] == 3, f"expected 3 steps, got {data['steps']}"
assert data["ending_id"] == "p-end"

# add-passage writes flat
run("add-passage", str(WORLD), "salt-marsh", "--passage-id", "p-extra",
    "--title", "Extra", "--body", "Added.", "--status", "accepted",
    "--choices", json.dumps([{"text": "Go", "target": "p-end"}]))
assert (WORLD / "stories" / "passages" / "p-extra.json").exists(), "passage not written flat"
print("[OK] add-passage wrote to flat layout")

# compile (twee-only doesn't update status; full compile does)
run("compile", str(WORLD), "salt-marsh", "--twee-only")
twee = WORLD / "stories" / "salt-marsh" / "build" / "story.twee"
assert twee.exists(), "twee not built"
print("[OK] compile produced Twee at nested build dir")

run("compile", str(WORLD), "salt-marsh")

# story status updated to compiled via save_story (flat)
story = json.loads((WORLD / "stories" / "salt-marsh.json").read_text())
assert story["status"] == "compiled", f"story status not updated: {story['status']}"
print("[OK] story.json status updated in flat layout")

print("\nALL WORLDGEN-NATIVE LAYOUT TESTS PASSED")