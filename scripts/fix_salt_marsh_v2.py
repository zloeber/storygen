#!/usr/bin/env python3
"""Fix v2 gaps: add missing passages, fix unreachable ones."""
import json
import subprocess
import sys
from pathlib import Path

WORLD = "/tmp/saltmarsh-world"
STORY = "salt-marsh"

def run(*args):
    r = subprocess.run(["uv", "run", "storygen", *args], capture_output=True, text=True, cwd="/home/zloeber/Projects/storygen")
    if r.returncode != 0:
        print(f"FAIL: {' '.join(args)}\n{r.stderr}\n{r.stdout}", file=sys.stderr)
        sys.exit(1)
    print(r.stdout.strip())

# p-tomas-marsh-story
run("add-passage", WORLD, STORY,
    "--passage-id", "p-tomas-marsh-story",
    "--title", "Tomas on the Marsh",
    "--body", """The marsh story." Tomas sits on the hull like he's been waiting for someone to ask. "Ezra told me once that the marsh isn't natural. Not really. It's a record that learned to eat. Two hundred years of Brinehaven dumped into mud and water and the marsh started... organizing itself. Filing itself. Keeping itself."

"The night the road burned, Ezra marshalled everything into the chapel. Every record. Every sin. And then he filed himself into the shelves because if the marsh wanted Brinehaven, it could have all of it. Even the Archivist."

He looks out at the water. "The marsh has been waiting ever since for the third name in your census. The one that's still blank. That's you, census-taker. Ezra wrote it three winters before you arrived."

"So. That's the marsh story. What's yours?""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-archivist,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Ask about the blank entry", "target": "p-tomas-third-name",
         "effects": [{"set_flag": "asked_third_name", "value": True}],
         "world_refs": ["e-keeper-tomas"]},
        {"text": "Find Maren. She was Ezra's apprentice.", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "The chapel. Now.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "knows_about_blank", "value": True}]}
    ]))

# p-tomas-both
run("add-passage", WORLD, STORY,
    "--passage-id", "p-tomas-both",
    "--title", "Tomas Tells Both",
    "--body", """Tomas looks at you like you've asked him to breathe underwater. Then he laughs — short, surprised, like a door opening in a house nobody enters.

"Both. You want both stories. Fine." He hands you the hull rope and sits down like he's settling in for a sermon. "Fire first. Then marsh. In that order, because the marsh doesn't make sense without the fire."

And he tells you. The road ledger. Maren's match. Ezra's filing. The chapel that stayed dry because Ezra wanted it dry. The marsh that's been waiting for your name since three winters before you were born in this story.

When he's done, he looks at you. "That's both. Now you know what Brinehaven is. A record that learned to eat. A ferryman who burns ledgers. An Archivist who filed himself. A girl who keeps gulls because someone has to. And a census-taker with a blank entry and a name already written in it."

"So. What are you going to do about it?""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-archivist,e-maren,e-census-ledger",
    "--choices", json.dumps([
        {"text": "The chapel. Finish the census.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "knows_about_blank", "value": True}]},
        {"text": "Find Maren. Hear her side.", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Find Wren. The girl knows the wind.", "target": "p-wren-wind",
         "effects": [{"set_flag": "seeking_wren", "value": True}],
         "world_refs": ["e-wren"]}
    ]))

# Make marsh-crossing and call-echo reachable from dune
run("add-passage", WORLD, STORY,
    "--passage-id", "p-dune-marsh",
    "--title", "The Dune Path",
    "--body", """From the dune you can see a path through the marsh — not a real path, just a suggestion of firm ground between the pools. Herons pick their way across it like it matters to them.

The sunken houses are visible from here too. Roofless. Skeletal. And among them, something that catches the light. A lantern, maybe. Or a window that shouldn't still be intact.

The path leads toward the chapel. Or past it. From up here you can't tell the difference.""",
    "--status", "accepted",
    "--world-refs", "e-drowned-chapel",
    "--choices", json.dumps([
        {"text": "Follow the path into the marsh", "target": "p-marsh-crossing",
         "effects": [{"set_flag": "took_marsh_path", "value": True}]},
        {"text": "Head for the chapel directly", "target": "p-chapel-approach",
         "effects": []},
        {"text": "Go back to the beach", "target": "p-arrival",
         "effects": []}
    ]))

# Link dune to marsh path
import json as j
pdir = Path(WORLD) / "stories" / STORY / "passages"
dune_path = pdir / "p-dune.json"
dune = j.loads(dune_path.read_text())
dune["choices"].append({
    "text": "Follow the path toward the sunken houses",
    "target": "p-dune-marsh",
    "effects": [{"set_flag": "saw_sunken_houses", "value": True}]
})
dune_path.write_text(j.dumps(dune, indent=2) + "\n")
print("Updated p-dune with marsh path choice")

print("\n=== Fixes applied ===")
run("validate", WORLD, STORY)