#!/usr/bin/env python3
"""Build The Salt Marsh as a real worldgen world package.

Creates:
- worldgen world via init_world
- 10 entities (cast + locations + artifacts)
- 1 source (the story itself, as fiction source material)
- Story record in worldgen-native flat layout
- All 52 passages migrated from /tmp/saltmarsh-world with story_id set
- Validated end-to-end with worldgen validate_world
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, "/home/zloeber/Projects/zachs-assistant/.metagit/worldgen/worldgen/src")
from worldgen.utils import utc_now, write_json
from worldgen.world import init_world
from worldgen.contracts import validate_world

WORLD = Path("/tmp/saltmarsh-worldgen")
OLD_STORY = Path("/tmp/saltmarsh-world/stories/salt-marsh")

if WORLD.exists():
    shutil.rmtree(WORLD)

init_world(WORLD, name="Brinehaven", description="The drowned fishing village of Brinehaven and its marsh — home of the Archivist, the ferryman Tomas, the gull-keeper Wren, and the census that never ended.")

NOW = utc_now()

# --- Entities -------------------------------------------------------------
ENTITIES = [
    ("e-keeper-tomas", "Tomas", "tomas", ["the ferryman", "boat keeper"], "character",
     "Ferryman of Brinehaven. Burned the road ledger years ago; carries the guilt of it."),
    ("e-archivist", "The Archivist", "archivist", ["Ezra", "the census-taker"], "character",
     "Ezra, Brinehaven's census-taker. Filed himself into the chapel records the winter the road burned."),
    ("e-maren", "Maren", "maren", [], "character",
     "Ezra's apprentice. Works the flats, keeps the four names. Bitter about the filing."),
    ("e-wren", "Wren", "wren", ["the gull-keeper"], "character",
     "Twelve years old. Keeps the gulls because someone has to. Sharp, unimpressed by mythology."),
    ("e-lida", "Lida", "lida", [], "character",
     "Wren's gull. Dead. Buried by the census-taker."),
    ("e-census-ledger", "The Census Ledger", "census-ledger", ["the ledger", "the book"], "artifact",
     "The parish census. Ezra's final work. Contains a blank third name — the census-taker's own."),
    ("e-drowned-chapel", "The Drowned Chapel", "drowned-chapel", ["the chapel", "parish chapel"], "location",
     "Brinehaven's chapel, half-swallowed by the marsh. The records room inside stays impossibly dry."),
    ("e-marsh", "The Marsh", "marsh", ["the brine", "the drowning"], "location",
     "The marsh that took Brinehaven. A record that learned to eat — two hundred years of the village filed itself into mud and water."),
    ("e-fire-event", "The Road Fire", "road-fire", ["the fire", "the burning of the road"], "event",
     "The night the road ledger burned. Ezra marshalled every record into the chapel and filed himself into the shelves."),
    ("e-wind-entity", "The Wind's Name", "winds-name", ["the wind"], "concept",
     "What the marsh whispers back. Wren knows it. Ezra wrote it down and paid for it."),
]

for eid, label, norm, aliases, etype, desc in ENTITIES:
    write_json(WORLD / "entities" / f"{eid}.json", {
        "id": eid,
        "kind": "Entity",
        "contract_version": "1.0.0",
        "created_at": NOW,
        "status": "accepted",
        "label": label,
        "normalized_label": norm,
        "aliases": aliases,
        "entity_type": etype,
        "description": desc,
    })

# --- Source: the story itself ---------------------------------------------
write_json(WORLD / "sources" / "manifests" / "src-salt-marsh.json", {
    "id": "src-salt-marsh",
    "kind": "Source",
    "contract_version": "1.0.0",
    "created_at": NOW,
    "status": "ingested",
    "source_type": "markdown_repo",
    "display_name": "The Salt Marsh (storygen v2)",
    "origin": "storygen://salt-marsh/v2",
    "content_hash": "salt-marsh-v2-52-passages",
})

# --- Story record: worldgen-native flat layout -----------------------------
write_json(WORLD / "stories" / "salt-marsh.json", {
    "id": "salt-marsh",
    "kind": "Story",
    "contract_version": "1.0.0",
    "created_at": NOW,
    "status": "compiled",
    "title": "The Salt Marsh",
    "premise": "A census worker arrives in Brinehaven, a fishing village half-swallowed by the marsh, to complete a census that was never finished. The Archivist filed himself into the chapel records. The ferryman burned the road ledger. The gull-keeper knows the wind's name. And the marsh has been waiting for the third name in the census — the one that's still blank.",
    "themes": ["memory", "guilt", "small-town-secrets", "records-and-drowning"],
    "world_entity_ids": [eid for eid, *_ in ENTITIES],
    "target_format": "sugarcube-2",
    "start_passage_id": "p-arrival",
})

# --- Migrate passages to flat layout ---------------------------------------
(WORLD / "stories" / "passages").mkdir(parents=True)
count = 0
for f in sorted((OLD_STORY / "passages").glob("*.json")):
    p = json.loads(f.read_text())
    p["story_id"] = "salt-marsh"
    write_json(WORLD / "stories" / "passages" / f.name, p)
    count += 1

print(f"Entities: {len(ENTITIES)}")
print(f"Passages migrated: {count}")

# --- Validate ---------------------------------------------------------------
errors = validate_world(WORLD)
if errors:
    print(f"\nVALIDATION FAILED ({len(errors)} errors):")
    for e in errors[:20]:
        print(f"  {e.path.name}: {e.message}")
    sys.exit(1)
print("\nworldgen validate_world: CLEAN")

# --- Index ------------------------------------------------------------------
from worldgen.indexer import rebuild_index
db = rebuild_index(WORLD)
import sqlite3
conn = sqlite3.connect(db)
kinds = dict(conn.execute("SELECT kind, COUNT(*) FROM records GROUP BY kind"))
print(f"Index: {kinds}")
conn.close()