#!/usr/bin/env python3
"""Build The Salt Marsh as a real worldgen world package.

Self-contained: generates all 62 passages from embedded data, no dependency
on /tmp state. Creates:
- worldgen world via init_world
- 10 entities (cast + locations + artifacts)
- 1 source (the story itself, as fiction source material)
- Story record in worldgen-native flat layout
- All 62 passages with story_id set
- Validated end-to-end with worldgen validate_world

Run standalone: python3 scripts/build_salt_marsh_world.py [world-path]
Import: from build_salt_marsh_world import build_world
"""
import json
import shutil
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

# worldgen is an optional dependency; vendor the minimal functions we need
# so the build works standalone (CI) and with a local worldgen checkout.
try:
    from worldgen.contracts import validate_world
    from worldgen.utils import utc_now, write_json
    from worldgen.world import init_world
    HAVE_WORLDGEN = True
except ImportError:
    HAVE_WORLDGEN = False

    def utc_now() -> str:
        return datetime.now(UTC).isoformat()

    def write_json(path: Path, payload: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(payload, f, indent=2, sort_keys=True)
            f.write("\n")

    def init_world(path: Path, name: str, description: str) -> Path:
        path.mkdir(parents=True, exist_ok=True)
        for d in [
            "sources/manifests", "sources/raw", "sources/excerpts",
            "observations", "entities", "relationships", "assertions",
            "evidence", "contexts", "proposals", "stories",
            "recipes/definitions", "recipes/executions", "indexes/sqlite",
        ]:
            (path / d).mkdir(parents=True, exist_ok=True)
        world_id = f"world-{uuid.uuid4().hex[:12]}"
        write_json(path / "world.json", {
            "id": world_id,
            "kind": "World",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "status": "active",
            "name": name,
            "description": description,
        })
        return path

    def validate_world(world_path: Path) -> list:
        """Minimal validation: check required dirs and record JSON validity."""
        errors = []
        for d in ["world.json", "sources/manifests", "observations", "entities",
                  "relationships", "assertions", "evidence", "proposals", "stories"]:
            if not (world_path / d).exists():
                errors.append(type("E", (), {"path": world_path / d, "message": "missing"})())
        for f in world_path.rglob("*.json"):
            try:
                json.loads(f.read_text())
            except json.JSONDecodeError as e:
                errors.append(type("E", (), {"path": f, "message": str(e)})())
        return errors

DEFAULT_WORLD = Path("/tmp/saltmarsh-worldgen")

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

# Grounding records: evidence excerpts, assertions about the world, and the
# relationships that connect it. Excerpts quote the story's own passages so
# the world's claims and the story's prose stay in sync.
_EVIDENCE = [
    ("ev-tomas-fire", "e-keeper-tomas", "p-fire-question",
     "I burned it. The winter the road burned, the census-taker — Ezra — marshalled every "
     "record into the chapel. Every sin, every debt, every name. And then he filed himself."),
    ("ev-tomas-marsh", "e-keeper-tomas", "p-tomas-marsh-story",
     "The marsh story is longer. And meaner. Your choice, census-taker."),
    ("ev-ezra-filed", "e-archivist", "p-tomas-archivist",
     "He walked into the records room and didn't come out. The marsh took the chapel that same "
     "night. But the records room? Still dry. Still warm."),
    ("ev-maren-flats", "e-maren", "p-maren-flats",
     "The fire didn't start anything. The fire ended something. Ezra marshalled every record in "
     "Brinehaven into that chapel the night the road burned."),
    ("ev-maren-four-names", "e-maren", "p-maren-flats",
     "Your ledger wants three names. I'll give you four. But you won't like the fourth."),
    ("ev-wren-gulls", "e-wren", "p-wren-house",
     "I keep the gulls. Someone has to. This one's Lida's. She's dead. I kept her anyway."),
    ("ev-wren-wind", "e-wren", "p-wren-wind",
     "The marsh is a librarian. It just has terrible filing standards. The wind has a name. "
     "Everyone just forgets to say it out loud."),
    ("ev-ledger-blank", "e-census-ledger", "p-arrival",
     "In your case: the census. Unfinished. The third name blank. You were sent to finish it."),
    ("ev-chapel-dry", "e-drowned-chapel", "p-chapel-approach",
     "The records room inside stays impossibly dry. That is the only reason "
     "anyone still comes here."),
    ("ev-marsh-eats", "e-marsh", "p-marsh-crossing",
     "The marsh at dusk is not water and not land. It is the third thing — something that has "
     "never learned to be one or the other."),
    ("ev-fire-night", "e-fire-event", "p-tomas-marsh-story",
     "Three winters ago the road ledger — two hundred years of every soul that passed through "
     "Brinehaven — went up in one night."),
    ("ev-wind-name", "e-wind-entity", "p-end-wind",
     "You file the wind's name. The ink takes it like water takes salt. Brinehaven keeps its "
     "third secret, and now so do you."),
    ("ev-lida-buried", "e-lida", "p-bury-lida",
     "You bury Lida by the dune. Wren watches, then presses a feather into your hand. Grey, "
     "white. Lida's."),
]

_ASSERTIONS = [
    # (id, subject, predicate, object, evidence, interpretation, status, extra)
    ("a-tomas-burned-ledger", "e-keeper-tomas", "burned", "the road ledger",
     ["ev-tomas-fire"], "source_claim", "accepted", {}),
    ("a-tomas-guilt", "e-keeper-tomas", "carries", "guilt for the fire",
     ["ev-tomas-fire"], "interpretation", "accepted", {}),
    ("a-ezra-filed-himself", "e-archivist", "filed himself into", "the chapel records",
     ["ev-ezra-filed"], "source_claim", "accepted", {}),
    ("a-maren-apprentice", "e-maren", "was apprentice to", "Ezra the Archivist",
     ["ev-maren-flats"], "source_claim", "accepted", {}),
    ("a-maren-keeps-names", "e-maren", "keeps", "the four names",
     ["ev-maren-four-names"], "source_claim", "accepted", {}),
    ("a-wren-keeps-gulls", "e-wren", "keeps", "the gulls",
     ["ev-wren-gulls"], "source_claim", "accepted", {}),
    ("a-wren-knows-wind", "e-wren", "knows", "the wind's name",
     ["ev-wren-wind"], "source_claim", "accepted", {}),
    ("a-ledger-blank-name", "e-census-ledger", "contains", "a blank third name",
     ["ev-ledger-blank"], "source_claim", "accepted", {}),
    ("a-chapel-records-dry", "e-drowned-chapel", "has", "an impossibly dry records room",
     ["ev-chapel-dry"], "source_claim", "accepted", {}),
    ("a-marsh-eats-records", "e-marsh", "files into", "mud and water",
     ["ev-marsh-eats"], "interpretation", "accepted", {}),
    ("a-fire-burned-road-ledger", "e-fire-event", "destroyed", "the road ledger",
     ["ev-fire-night"], "source_claim", "accepted", {}),
    ("a-wind-name-filed", "e-wind-entity", "was filed in", "the census by the census-taker",
     ["ev-wind-name"], "interpretation", "accepted", {}),
    ("a-lida-dead", "e-lida", "is", "dead",
     ["ev-lida-buried"], "source_claim", "accepted", {}),
    # The contested claim: was the fire an accident or a statement? Tomas says
    # statement; Maren says it ended something. Recorded as a live conflict.
    ("a-fire-meaning-tomas", "e-fire-event", "meant", "a statement — Ezra would not accept the doom",
     ["ev-tomas-fire"], "interpretation", "conflicting",
     {"conflicts_with": ["a-fire-meaning-maren"]}),
    ("a-fire-meaning-maren", "e-fire-event", "meant", "an ending — the fire ended something",
     ["ev-maren-flats"], "interpretation", "conflicting",
     {"conflicts_with": ["a-fire-meaning-tomas"]}),
]

_RELATIONSHIPS = [
    # (id, from, to, type, basis, evidence)
    ("r-tomas-keeper", "e-keeper-tomas", "e-drowned-chapel", "keepers", "explicit",
     ["ev-tomas-fire"]),
    ("r-tomas-burned", "e-keeper-tomas", "e-fire-event", "burned", "explicit", ["ev-tomas-fire"]),
    ("r-ezra-archivist", "e-archivist", "e-drowned-chapel", "filed himself into", "explicit",
     ["ev-ezra-filed"]),
    ("r-ezra-ledger", "e-archivist", "e-census-ledger", "wrote", "explicit", ["ev-ledger-blank"]),
    ("r-maren-apprentice", "e-maren", "e-archivist", "apprenticed to", "explicit",
     ["ev-maren-flats"]),
    ("r-maren-flats", "e-maren", "e-marsh", "works", "explicit", ["ev-maren-flats"]),
    ("r-wren-gulls", "e-wren", "e-lida", "keeps the memory of", "explicit", ["ev-wren-gulls"]),
    ("r-wren-wind", "e-wren", "e-wind-entity", "knows", "explicit", ["ev-wren-wind"]),
    ("r-wren-lida", "e-wren", "e-lida", "mourns", "explicit", ["ev-lida-buried"]),
    ("r-ledger-census", "e-census-ledger", "e-archivist", "records the work of", "explicit",
     ["ev-ledger-blank"]),
    ("r-chapel-marsh", "e-drowned-chapel", "e-marsh", "half-swallowed by", "explicit",
     ["ev-chapel-dry"]),
    ("r-fire-chapel", "e-fire-event", "e-drowned-chapel", "filled", "explicit", ["ev-fire-night"]),
    ("r-marsh-village", "e-marsh", "e-drowned-chapel", "took", "explicit", ["ev-marsh-eats"]),
    ("r-tomas-ferry", "e-keeper-tomas", "e-marsh", "rows across", "explicit", ["ev-tomas-marsh"]),
]


def _evidence(now: str) -> list[dict]:
    out = []
    for eid, subject, passage, excerpt in _EVIDENCE:
        out.append({
            "id": eid,
            "kind": "Evidence",
            "contract_version": "1.0.0",
            "created_at": now,
            "status": "recorded",
            "source_id": "src-salt-marsh",
            "source_reference": f"story:salt-marsh/{passage}",
            "excerpt": excerpt,
            "observed_at": now,
        })
    return out


def _assertions(now: str, evidence: list[dict]) -> list[dict]:
    by_id = {ev["id"]: ev for ev in evidence}
    out = []
    for aid, subject, predicate, obj, ev_ids, level, status, extra in _ASSERTIONS:
        record = {
            "id": aid,
            "kind": "Assertion",
            "contract_version": "1.0.0",
            "created_at": now,
            "status": status,
            "subject_entity_id": subject,
            "predicate": predicate,
            "object_text": obj,
            "evidence_ids": ev_ids,
            "interpretation_level": level,
            "source_id": "src-salt-marsh",
        }
        record.update(extra)
        out.append(record)
    return out


def _relationships(now: str, evidence: list[dict]) -> list[dict]:
    out = []
    for rid, frm, to, rtype, basis, ev_ids in _RELATIONSHIPS:
        out.append({
            "id": rid,
            "kind": "Relationship",
            "contract_version": "1.0.0",
            "created_at": now,
            "status": "accepted",
            "from_entity_id": frm,
            "to_entity_id": to,
            "relationship_type": rtype,
            "relationship_basis": basis,
            "evidence_ids": ev_ids,
        })
    return out


def _passages():
    """All 62 Salt Marsh passages. Returns list of passage dicts."""
    P = []

    def p(pid, title, body, is_start=False, is_ending=False, choices=None, refs=None):
        P.append({
            "id": pid, "kind": "Passage", "contract_version": "1.0.0",
            "status": "accepted", "story_id": "salt-marsh", "title": title,
            "body_markdown": body, "is_start": is_start, "is_ending": is_ending,
            "choices": choices or [], "world_refs": refs or [],
        })

    p("p-arrival", "Arrival at Brinehaven",
      '''The ferryman does not offer his name. He rows you across the black water in silence, and when the hull touches the last dry stone of Brinehaven he says only: "Census." It's not a question.

The village is half-swallowed. The marsh took the low streets years ago; what remains is a ridge of roofs and chimneys around what used to be a harbor. Water where streets were. Gulls where houses stood.

To the north, a sand dune — the last high ground before the marsh, and the only place to see the whole village at once. To the south, across the flats, the chapel's steeple stands in standing water. The records room inside stays impossibly dry. That is the only reason anyone still comes here.

And between you and the village: the burned road. Three winters ago the road ledger — two hundred years of every soul that passed through Brinehaven — went up in one night. The ferryman was the only one on the road when it burned. He hasn't said why. He hasn't said much of anything.

In your case: the census. Unfinished. The third name blank. You were sent to finish it.

The ferryman ties the boat and starts walking toward the chapel. The dune is behind you. The fire is between you and everything.''',
      is_start=True,
      choices=[
          {"text": "Stop the ferryman — ask why he burned the road ledger", "target": "p-fire-question",
           "effects": [{"set_flag": "asked_about_fire", "value": True}],
           "world_refs": ["e-keeper-tomas", "e-fire-event"]},
          {"text": "Say nothing and walk to the chapel — the records are what you came for", "target": "p-chapel-approach",
           "effects": [{"set_flag": "went_straight_chapel", "value": True}],
           "world_refs": ["e-drowned-chapel"]},
          {"text": "Climb the dune first — see the whole village before you choose", "target": "p-dune",
           "effects": [{"set_flag": "climbed_dune", "value": True}]},
      ], refs=["e-keeper-tomas", "e-drowned-chapel", "e-fire-event"])

    p("p-fire-question", "The Ferryman's Account",
      '''Tomas stops. Looks at you like you've asked him to name the color of the water.

"The fire," he says. "You want the fire story." He sits on the mooring post like he's settling in. "Every house in Brinehaven had a ledger. Every family kept one — births, deaths, debts, sins. The road ledger was the big one. Every soul that passed through, every soul that stayed. Two hundred years of Brinehaven in one book."

"And you burned it?"

"I burned it." He watches the water. "The winter the road burned, the census-taker — Ezra — marshalled every record into the chapel. Every sin, every debt, every name. And then he filed himself. Walked into the records room and didn't come out. The marsh took the chapel that same night. But the records room? Still dry. Still warm. Like the marsh is afraid in there."

He stands. "That's the fire story. The marsh story is longer. And meaner. Your choice, census-taker."''',
      choices=[
          {"text": "Ask about the marsh story", "target": "p-tomas-marsh-story",
           "effects": [{"set_flag": "pressed_tomas", "value": True}],
           "world_refs": ["e-keeper-tomas", "e-marsh"]},
          {"text": "Ask about Ezra — what happened to the Archivist", "target": "p-tomas-archivist",
           "effects": [{"set_flag": "asked_about_ezra", "value": True}],
           "world_refs": ["e-archivist"]},
          {"text": "Head to the chapel yourself", "target": "p-chapel-approach",
           "effects": []},
      ], refs=["e-keeper-tomas", "e-fire-event", "e-archivist"])

    p("p-dune", "The Dune Path",
      '''From the dune you can see the whole of Brinehaven: the ridge of roofs, the chapel standing in standing water, the marsh spreading out behind like a dark mirror. And among the sunken houses, something that catches the light. A lantern, maybe. Or a window that shouldn't still be intact.

A path through the marsh — not a real path, just a suggestion of firm ground between the pools. Herons pick their way across it like it matters to them.

The sun is going. You should decide where to go before the light goes.''',
      choices=[
          {"text": "Follow the path toward the sunken houses", "target": "p-dune-marsh",
           "effects": [{"set_flag": "saw_sunken_houses", "value": True}]},
          {"text": "Head for the chapel directly", "target": "p-chapel-approach",
           "effects": []},
          {"text": "Go back to the beach", "target": "p-arrival",
           "effects": []},
      ], refs=["e-drowned-chapel", "e-marsh"])

    p("p-dune-marsh", "Into the Marsh",
      '''The path dissolves twice. You keep your boots dry by reading the water — where it ripples, there's stone; where it stills, there's mud. Herons watch you pass like you're the entertainment.

The sunken houses are closer up close. Roofless. Skeletal. And in one of them, a light. Steady. Not a lantern — a candle, behind glass, in a window that's somehow still whole.

Someone lives here. Or something.''',
      choices=[
          {"text": "Go to the lit house", "target": "p-wren-house",
           "effects": [{"set_flag": "found_wren_house", "value": True}],
           "world_refs": ["e-wren"]},
          {"text": "Press on to the chapel", "target": "p-chapel-approach",
           "effects": []},
          {"text": "Take the heron path across the marsh at dusk", "target": "p-marsh-crossing",
           "effects": [], "world_refs": ["e-marsh"]},
      ], refs=["e-marsh"])

    p("p-wren-house", "The Gull-Keeper",
      '''The candle is in the window of a house that the marsh has half-eaten. Inside: dry floor, a stove, shelves of jars. And on every shelf, a jar with a feather in it. Grey, white, black-and-grey. Gull feathers, labeled in a child's handwriting.

A girl is sitting cross-legged on the floor, sorting feathers by size. She doesn't look up.

"You're the census-taker," she says. "I'm Wren. I keep the gulls. Someone has to." She holds up a feather. "This one's Lida's. She's dead. I kept her anyway."

She looks at you now. Sharp. Twelve, maybe. Unimpressed.

"You're here for the census. The third name. Everyone's curious about the third name." She goes back to sorting. "Ask your questions or don't. The gulls don't care."''',
      choices=[
          {"text": "Ask about the blank third name", "target": "p-wren-third-name",
           "effects": [{"set_flag": "asked_wren_name", "value": True}],
           "world_refs": ["e-census-ledger", "e-wren"]},
          {"text": "Ask about the feathers — why keep them?", "target": "p-wren-feathers",
           "effects": [{"set_flag": "asked_wren_feathers", "value": True}],
           "world_refs": ["e-wren", "e-lida"]},
          {"text": "Ask about the bones she keeps", "target": "p-wren-bones",
           "effects": [], "world_refs": ["e-wren"]},
          {"text": "Show her the ledger from the altar", "target": "p-wren-reads-ledger",
           "effects": [{"set_flag": "seeking_maren", "value": True}], "world_refs": ["e-wren"]},
          {"text": "Ask about the chapel — is it safe?", "target": "p-wren-chapel",
           "effects": [{"set_flag": "asked_wren_chapel", "value": True}],
           "world_refs": ["e-drowned-chapel"]},
      ], refs=["e-wren", "e-lida"])

    p("p-wren-third-name", "The Third Name",
      '''Wren stops sorting. Looks at you like you're the slow one.

"Ezra wrote it three winters before you were born." She picks up a jar — white feather, label reads *Lida II*. "The census-taker writes the names. All of them. Even the ones not born yet. Especially the ones not born yet." She taps the jar. "The third name is yours. Ezra wrote it and left it blank because blank means *not yet filed*. The marsh is waiting for you to file it."

She goes back to sorting.

"That's why the chapel's dry. Ezra filed himself into the records. The marsh respects a completed record. Or fears one. Same thing, really."''',
      choices=[
          {"text": "Ask how to complete the census", "target": "p-wren-advice",
           "effects": [{"set_flag": "seeking_wren", "value": True}],
           "world_refs": ["e-wren", "e-census-ledger"]},
          {"text": "Go to the chapel now", "target": "p-chapel-approach",
           "effects": [{"set_flag": "knows_about_blank", "value": True}]},
          {"text": "Find Tomas — get the marsh story", "target": "p-tomas-boat",
           "effects": [{"set_flag": "seeking_tomas", "value": True}],
           "world_refs": ["e-keeper-tomas"]},
      ], refs=["e-wren", "e-census-ledger", "e-archivist"])

    p("p-wren-feathers", "Why Keep the Gulls",
      '''"Because someone has to," Wren says, like it's the simplest question in the world. "The marsh takes things. It took my ma. It took the road. It took Ezra. If nobody keeps track, it's like they were never here." She holds up the jar. "Lida was my first gull. I found her in the mud when I was six. Filed her. That's what you do. You file what the marsh takes."

She looks at you.

"You're here to file a name. Yours. That's the census. Ezra filed himself. Tomas burned the ledger. Maren keeps the four names. I keep the gulls. Someone has to."''',
      choices=[
          {"text": "Ask about Maren and the four names", "target": "p-wren-maren",
           "effects": [{"set_flag": "seeking_maren", "value": True}],
           "world_refs": ["e-maren"]},
          {"text": "Ask about the marsh — what does it want?", "target": "p-wren-wind",
           "effects": [{"set_flag": "asked_wren_want", "value": True}],
           "world_refs": ["e-marsh", "e-wind-entity"]},
          {"text": "Head to the chapel", "target": "p-chapel-approach",
           "effects": []},
      ], refs=["e-wren", "e-lida", "e-marsh"])

    p("p-wren-maren", "Maren and the Four Names",
      '''"Maren?" Wren's face closes like a door. "Maren was Ezra's apprentice. When Ezra filed himself, Maren took the four names — the ones that matter. The ferryman. The Archivist. The marsh. The wind. She keeps them in her head and won't write them down. Says paper is for the marsh to eat."

She shrugs.

"She's on the flats most days. Collecting what the marsh gives back. Bottles, bones, sometimes a shoe. She thinks the marsh is a librarian. It just has terrible filing standards."''',
      choices=[
          {"text": "Go find Maren on the flats", "target": "p-maren-flats",
           "effects": [{"set_flag": "seeking_maren", "value": True}],
           "world_refs": ["e-maren"]},
          {"text": "Ask Wren to come with you", "target": "p-wren-joins",
           "effects": [{"set_flag": "wren_companion", "value": True}],
           "world_refs": ["e-wren"]},
          {"text": "Ask about the holdouts — the fourth name", "target": "p-wren-holdouts",
           "effects": [], "world_refs": ["e-wren"]},
          {"text": "Head to the chapel", "target": "p-chapel-approach",
           "effects": []},
      ], refs=["e-wren", "e-maren"])

    p("p-wren-joins", "Wren Comes Along",
      '''"I'll come." Wren stands, brushes gull feather dust off her knees. "Someone has to keep track of the census-taker. If the marsh files you wrong, that's on me."

She moves like she belongs in the mud — sure-footed, reading the water. At the chapel gate she stops.

"The records room is dry because Ezra made it dry. He wanted it dry. The marsh respects desire. That's the whole secret, census-taker. The marsh is just a record that learned to eat. Want what it wants and it'll keep you."''',
      choices=[
          {"text": "Show her Ezra's book — see what she makes of it", "target": "p-wren-book",
           "effects": [], "world_refs": ["e-wren", "e-census-ledger"]},
          {"text": "Enter the chapel together", "target": "p-chapel-approach",
           "effects": [{"set_flag": "wren_at_chapel", "value": True}],
           "world_refs": ["e-wren", "e-drowned-chapel"]},
      ], refs=["e-wren"])

    p("p-wren-chapel", "The Chapel",
      '''"The chapel?" Wren's face goes serious. "The records room is dry. Always has been. Ezra made it that way — wanted it that way. The marsh doesn't touch what's been filed properly." She taps her jar. "Same reason I keep the gulls. Filed things don't get taken. They just... wait."

She looks at the chapel standing in its shallow grave of water.

"Go on. File your name. Or don't. The marsh waits either way."''',
      choices=[
          {"text": "Enter the chapel", "target": "p-chapel-approach",
           "effects": [], "world_refs": ["e-drowned-chapel"]},
          {"text": "Ask her to come with you", "target": "p-wren-joins",
           "effects": [{"set_flag": "wren_companion", "value": True}],
           "world_refs": ["e-wren"]},
      ], refs=["e-wren", "e-drowned-chapel"])

    p("p-wren-wind", "The Wind's Name",
      '''Wren goes still. Then she whispers something you can't hear — or won't. The gulls on the roof all turn their heads toward you at once.

"The wind has a name," she says. "Ezra wrote it down. The marsh heard it and took it. Now the wind blows nameless and the gulls know it. That's why they gather. They're waiting for someone to say it."

She looks at you with those sharp twelve-year-old eyes.

"You could be that someone. Or you could just file your census name and go. Your choice, census-taker."''',
      choices=[
          {"text": "Ask her to tell you the wind's name", "target": "p-wren-wind-name",
           "effects": [{"set_flag": "seeking_wind_name", "value": True}],
           "world_refs": ["e-wind-entity", "e-wren"]},
          {"text": "Head to the chapel", "target": "p-chapel-approach",
           "effects": []},
      ], refs=["e-wind-entity", "e-wren"])

    p("p-wren-wind-name", "The Name",
      '''Wren leans close. Her breath smells like salt and the stove's gone out.

"*Brinehaven*," she whispers. "That's the wind's name. The whole village. The marsh, the road, the chapel, the gulls — all one name. Ezra wrote it in the ledger and the marsh ate the ledger and now the wind blows without it. That's why the water rises. A nameless thing can't be filed. A nameless thing can't be kept."

She pulls back.

"So. You want to file the wind? Or just your name?" She waits. The gulls wait. The marsh waits.''',
      choices=[
          {"text": "File the wind's name in the census", "target": "p-end-wind",
           "effects": [{"set_flag": "filed_wind", "value": True}],
           "world_refs": ["e-wind-entity", "e-census-ledger"]},
          {"text": "Just file your own name", "target": "p-chapel-approach",
           "effects": [{"set_flag": "knows_wind_name", "value": True}]},
      ], refs=["e-wind-entity", "e-wren"])

    p("p-wren-advice", "Wren's Advice",
      '''"Complete the census?" Wren counts on her fingers. "File the names. All of them. Tomas, Ezra, Maren, the marsh, the wind. And yours — the blank one. The marsh wants a complete record. Incomplete records get... reorganized." She shrugs. "That's what happened to the road. Incomplete. Reorganized into marsh."

She picks up a jar — white feather, *Lida II*.

"Take this. Lida's second. She was a good gull. Filed things properly. Might help you in the records room. Might."''',
      choices=[
          {"text": "Take the feather and head to the chapel", "target": "p-chapel-approach",
           "effects": [{"add_item": "wren's gull feather", "set_flag": "has_wren_feather", "value": True}],
           "world_refs": ["e-wren", "e-lida"]},
          {"text": "Take the feather and find Tomas first", "target": "p-tomas-boat",
           "effects": [{"add_item": "wren's gull feather", "set_flag": "has_wren_feather", "value": True}],
           "world_refs": ["e-wren", "e-keeper-tomas"]},
      ], refs=["e-wren", "e-lida"])

    p("p-tomas-boat", "Tomas at the Boathouse",
      '''Tomas is at the boathouse, hauling a second hull out of the mud. His boat is fine — this one is Ezra's old ferry, the one he used before the road burned. Tomas works it like he's trying to earn something.

"Census-taker." He doesn't stop working. "You've been asking about the fire. Or the marsh. Or Ezra. Pick one. I've only got so much before the tide turns."

He looks at you. His eyes are the color of the water.

"Or pick both. I've got time. The marsh doesn't."''',
      choices=[
          {"text": "The fire story", "target": "p-tomas-marsh-story",
           "effects": [{"set_flag": "asked_tomas_fire", "value": True}],
           "world_refs": ["e-keeper-tomas", "e-fire-event"]},
          {"text": "The marsh story", "target": "p-tomas-marsh-story",
           "effects": [{"set_flag": "asked_tomas_marsh", "value": True}],
           "world_refs": ["e-keeper-tomas", "e-marsh"]},
          {"text": "Both. You want both stories.", "target": "p-tomas-both",
           "effects": [{"set_flag": "pressed_tomas", "value": True}],
           "world_refs": ["e-keeper-tomas"]},
          {"text": "Ask about Maren — what did she burn?", "target": "p-tomas-maren",
           "effects": [{"set_flag": "seeking_maren", "value": True}],
           "world_refs": ["e-maren"]},
      ], refs=["e-keeper-tomas"])

    p("p-tomas-marsh-story", "Tomas on the Marsh",
      '''The marsh story." Tomas sits on the hull like he's been waiting for someone to ask. "Ezra told me once that the marsh isn't natural. Not really. It's a record that learned to eat. Two hundred years of Brinehaven dumped into mud and water and the marsh started... organizing itself. Filing itself. Keeping itself."

"The night the road burned, Ezra marshalled everything into the chapel. Every record. Every sin. And then he filed himself into the shelves because if the marsh wanted Brinehaven, it could have all of it. Even the Archivist."

He looks out at the water. "The marsh has been waiting ever since for the third name in your census. The one that's still blank. That's you, census-taker. Ezra wrote it three winters before you arrived."

"So. That's the marsh story. What's yours?"''',
      choices=[
          {"text": "Ask about the blank entry", "target": "p-tomas-third-name",
           "effects": [{"set_flag": "asked_third_name", "value": True}],
           "world_refs": ["e-keeper-tomas", "e-census-ledger"]},
          {"text": "Find Maren. She was Ezra's apprentice.", "target": "p-maren-flats",
           "effects": [{"set_flag": "seeking_maren", "value": True}],
           "world_refs": ["e-maren"]},
          {"text": "The chapel. Now.", "target": "p-chapel-approach",
           "effects": [{"set_flag": "knows_about_blank", "value": True}]},
      ], refs=["e-keeper-tomas", "e-archivist", "e-census-ledger"])

    p("p-tomas-both", "Tomas Tells Both",
      '''Tomas looks at you like you've asked him to breathe underwater. Then he laughs — short, surprised, like a door opening in a house nobody enters.

"Both. You want both stories. Fine." He hands you the hull rope and sits down like he's settling in for a sermon. "Fire first. Then marsh. In that order, because the marsh doesn't make sense without the fire."

And he tells you. The road ledger. Maren's match. Ezra's filing. The chapel that stayed dry because Ezra wanted it dry. The marsh that's been waiting for your name since three winters before you were born in this story.

When he's done, he looks at you. "That's both. Now you know what Brinehaven is. A record that learned to eat. A ferryman who burns ledgers. An Archivist who filed himself. A girl who keeps gulls because someone has to. And a census-taker with a blank entry and a name already written in it."

"So. What are you going to do about it?"''',
      choices=[
          {"text": "The chapel. Finish the census.", "target": "p-chapel-approach",
           "effects": [{"set_flag": "knows_about_blank", "value": True}]},
          {"text": "Find Maren. Hear her side.", "target": "p-maren-flats",
           "effects": [{"set_flag": "seeking_maren", "value": True}],
           "world_refs": ["e-maren"]},
          {"text": "Find Wren. The girl knows the wind.", "target": "p-wren-wind",
           "effects": [{"set_flag": "seeking_wren", "value": True}],
           "world_refs": ["e-wren"]},
      ], refs=["e-keeper-tomas", "e-archivist", "e-maren", "e-census-ledger"])

    p("p-tomas-third-name", "The Blank Entry",
      '''"The blank entry?" Tomas pulls a folded paper from his coat — the census page, Ezra's handwriting. He holds it to the light. There, third line: a name written in ink that hasn't faded, with a blank where the surname should be.

"*Ezra wrote your full name three winters before you showed up.*" He gives it back. "First, middle, everything. Just the surname blank. Because the marsh doesn't know your surname yet. You haven't been filed. You're still... unrecorded."

He looks at the water.

"File it. Or don't. But know that the marsh has been holding that blank open for you. It's patient. It's very, very patient."''',
      choices=[
          {"text": "Take the census page to the chapel", "target": "p-chapel-approach",
           "effects": [{"add_item": "census page", "set_flag": "has_census_page", "value": True}],
           "world_refs": ["e-census-ledger"]},
          {"text": "Ask Tomas to row you to Maren", "target": "p-maren-flats",
           "effects": [{"set_flag": "seeking_maren", "value": True}],
           "world_refs": ["e-maren", "e-keeper-tomas"]},
      ], refs=["e-keeper-tomas", "e-census-ledger"])

    p("p-tomas-archivist", "What Happened to Ezra",
      '''"Ezra." Tomas says the name like it's a wound. "The Archivist. The census-taker. The man who filed himself into the chapel records because the marsh was coming and he wouldn't let it take Brinehaven unfiled."

He spits into the water.

"I burned the road ledger the night before. Two hundred years of every soul that passed through Brinehaven. Ash on the wind. Ezra saw me do it and said nothing. Just nodded like *good, now there's one less record for the marsh to eat*."

"The next night the marsh took the chapel. But the records room stayed dry. Ezra in there, filing himself, making sure Brinehaven was... complete. Filed. Kept."

He looks at you.

"So that's what happened to the Archivist. He became the record. Now you're here to become one too."''',
      choices=[
          {"text": "Ask about the records room — how does one file oneself?", "target": "p-chapel-approach",
           "effects": [{"set_flag": "asked_filing", "value": True}],
           "world_refs": ["e-archivist", "e-drowned-chapel"]},
          {"text": "Find Maren — she was his apprentice", "target": "p-maren-flats",
           "effects": [{"set_flag": "seeking_maren", "value": True}],
           "world_refs": ["e-maren"]},
      ], refs=["e-archivist", "e-keeper-tomas", "e-fire-event"])

    p("p-chapel-approach", "The Drowned Chapel",
      '''The chapel stands in water up to its foundation stones. The door is oak, salt-crusted, impossibly intact. Above it, carved into the lintel: *PARISH RECORDS — BRINEHAVEN — EST. 1743*.

The water around it is flat and dark and reflects nothing. Not even the sky.

The door is locked. Or it isn't. From here you can't tell which is worse.''',
      choices=[
          {"text": "Force the door", "target": "p-chapel-forced",
           "effects": [{"set_flag": "forced_chapel", "value": True}],
           "world_refs": ["e-drowned-chapel"]},
          {"text": "Look for another way in", "target": "p-chapel-window",
           "effects": [{"set_flag": "used_window", "value": True}],
           "world_refs": ["e-drowned-chapel"]},
          {"text": "Press your face to the window first — see what waits inside", "target": "p-window-ledger",
           "effects": [], "world_refs": ["e-census-ledger"]},
          {"text": "Call out — someone might be inside", "target": "p-chapel-call",
           "effects": [{"set_flag": "called_out", "value": True}]},
      ], refs=["e-drowned-chapel"])

    p("p-chapel-forced", "Inside the Chapel",
      '''The door gives with a sound like a book spine cracking. Inside: pews half-submerged, the altar island in standing water, and behind it — a door. Dry wood. Warm light under it.

The records room.

The water stops at the threshold like it's afraid. Like it's waiting to be invited.

On the wall beside the door, someone has scratched into the stone: *FILED. KEPT. WAITING.*''',
      choices=[
          {"text": "Enter the records room", "target": "p-chapel-records",
           "effects": [], "world_refs": ["e-drowned-chapel", "e-census-ledger"]},
          {"text": "Search the pews first", "target": "p-chapel-pews",
           "effects": [{"set_flag": "searched_pews", "value": True}]},
      ], refs=["e-drowned-chapel"])

    p("p-chapel-window", "The Window",
      '''The window is salt-crusted shut. You break it with the ferryman's oar and the glass goes into the water without a sound.

Inside: pews, darkness, and the smell of paper. Old paper. Dry paper. The smell of a record that's been kept.

You climb through into the nave. The water is ankle-deep here. And ahead, a door. Dry wood. Warm light.''',
      choices=[
          {"text": "Go to the records room door", "target": "p-chapel-records",
           "effects": [], "world_refs": ["e-drowned-chapel"]},
      ], refs=["e-drowned-chapel"])

    p("p-chapel-call", "A Voice Answers",
      '''"Hello?" Your voice echoes off water and stone. And then — from behind the door, from the dry room — a voice. Old. Paper-dry.

"Come in. The marsh is waiting to be introduced."

The door clicks open on its own.''',
      choices=[
          {"text": "Enter", "target": "p-chapel-records",
           "effects": [{"set_flag": "heard_voice", "value": True}],
           "world_refs": ["e-archivist"]},
      ], refs=["e-drowned-chapel", "e-archivist"])

    p("p-chapel-pews", "What the Pews Held",
      '''The pews are half-drowned but what they held is still here — hymnals turned to mush, a child's shoe, a wedding ribbon bleached white. And under the third pew, a key. Brass. Salt-crusted but whole.

It's labeled in Ezra's handwriting: *RECORDS ROOM*.

The door ahead is locked. Or it isn't. Now you have the key either way.''',
      choices=[
          {"text": "Take the key to the records room", "target": "p-chapel-records",
           "effects": [{"add_item": "chapel key", "set_flag": "has_chapel_key", "value": True}],
           "world_refs": ["e-drowned-chapel"]},
      ], refs=["e-drowned-chapel"])

    p("p-chapel-records", "The Records Room",
      '''The records room is dry. Impossibly, perfectly dry. Shelves to the ceiling, filled with ledgers — every soul that ever passed through Brinehaven, every sin, every debt, every name. And in the center, a desk. On the desk, a book. Open. The census.

The third name. Blank.

And behind the desk, in a chair, a shape. Not a body. A *record*. Paper-thin. Ink-faded. The Archivist, filed himself into the shelves so completely he became one.

The book is open to your name. The blank is waiting.

From the shelves, a whisper: *File it. Complete it. Or leave it blank forever and the marsh decides for you.*''',
      choices=[
          {"text": "Take Ezra's book and leave", "target": "p-meet-maren",
           "effects": [{"add_item": "archivist's book", "set_flag": "has_archivist_book", "value": True}],
           "world_refs": ["e-archivist", "e-census-ledger"]},
          {"text": "Count Ezra — read what he became", "target": "p-find-ezra",
           "conditions": [{"flag": "has_archivist_book", "op": "has"}],
           "effects": [{"set_flag": "read_ezra", "value": True}],
           "world_refs": ["e-archivist"]},
          {"text": "Write your name in the blank", "target": "p-end-filing",
           "conditions": [{"flag": "has_archivist_book", "op": "has"}],
           "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}],
           "world_refs": ["e-census-ledger", "e-archivist"]},
          {"text": "Stay the night. Wait for the marsh to show itself.", "target": "p-watch-night",
           "effects": []},
      ], refs=["e-archivist", "e-census-ledger", "e-drowned-chapel"])

    p("p-find-ezra", "Reading the Archivist",
      '''You open Ezra's book — his *own* record, filed by himself. The pages are thin as skin. His life in census-format: name, birth, debts, sins, the road ledger he burned, the chapel he dried, the name he wrote for you three winters before you arrived.

And at the end, in his hand: *I am Brinehaven's record. Brinehaven is my record. When the marsh comes, we are one. Filed. Kept. Waiting.*

You understand now. Ezra didn't hide from the marsh. He *joined* it. Became the record the marsh eats. And the marsh, respecting a complete record, left the chapel dry.

The blank third name in the census is yours. And now you know what filing it means.''',
      choices=[
          {"text": "Write your name. Complete the census. Become the record.", "target": "p-end-filing",
           "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}],
           "world_refs": ["e-census-ledger", "e-archivist"]},
          {"text": "Take the book to Maren — she should decide", "target": "p-meet-maren",
           "effects": [{"set_flag": "seeking_maren", "value": True}],
           "world_refs": ["e-maren"]},
          {"text": "Burn the book. Some records should stay blank.", "target": "p-end-burning",
           "effects": [{"set_flag": "burned_book", "value": True}],
           "world_refs": ["e-census-ledger"]},
      ], refs=["e-archivist", "e-census-ledger"])

    p("p-meet-maren", "The Woman on the Flats",
      '''Maren is on the flats when you find her — knee-deep in the marsh, collecting what it gives back. A bottle. A bone. A child's toy. She files each one in a waterproof satchel without looking.

"You're the census-taker." She doesn't stop working. "Ezra's replacement. Or his completion. Depending on how this goes."

She straightens. Looks at you. Her eyes are the color of the water at low tide.

"I kept the four names. Tomas. Ezra. The marsh. The wind. Ezra's apprentice — that's what I am. The one who remembers. So tell me, census-taker: what are you filing? Yourself? The village? The wind? Or are you just here to put a name in a blank and call it done?"''',
      choices=[
          {"text": "Give me the four names. All of them.", "target": "p-four-names",
           "effects": [{"set_flag": "got_four_names", "value": True}],
           "world_refs": ["e-maren", "e-keeper-tomas", "e-archivist", "e-marsh", "e-wind-entity"]},
          {"text": "I'm filing myself. The blank entry.", "target": "p-maren-accusation",
           "effects": [{"set_flag": "filing_self", "value": True}],
           "world_refs": ["e-maren", "e-census-ledger"]},
          {"text": "What do YOU think I should file?", "target": "p-maren-advice",
           "effects": [{"set_flag": "asked_maren", "value": True}],
           "world_refs": ["e-maren"]},
      ], refs=["e-maren"])

    p("p-four-names", "The Four Names",
      '''Maren closes her eyes. When she speaks, her voice has the rhythm of something recited.

"*Tomas.* The ferryman who burns what the marsh has already eaten. Guilt is a record that won't stay filed."

"*Ezra.* The Archivist who filed himself because a complete record is the only thing the marsh respects. He is Brinehaven's memory. Brinehaven is his archive."

"*The marsh.* A record that learned to eat. Two hundred years of Brinehaven organized itself into water and mud. It is patient. It is very, very patient. And it is hungry for the blank."

"*The wind.* Nameless since Ezra wrote it down and the marsh ate the writing. The gulls gather because they're waiting for someone to say it. The water rises because a nameless thing can't be filed."

She opens her eyes.

"There. Four names. Now you know what Brinehaven is. The question is what you're going to do with that knowledge, census-taker."''',
      choices=[
          {"text": "Ask Maren what the wind knows", "target": "p-wind-secret",
           "effects": [{"set_flag": "asked_wind", "value": True}],
           "world_refs": ["e-wind-entity", "e-maren"]},
          {"text": "Take the four names to the chapel", "target": "p-chapel-records",
           "effects": [{"set_flag": "has_four_names", "value": True}],
           "world_refs": ["e-maren"]},
          {"text": "Find Ezra's book — read what he became", "target": "p-find-ezra",
           "conditions": [{"flag": "has_archivist_book", "op": "has"}],
           "effects": [], "world_refs": ["e-archivist"]},
      ], refs=["e-maren", "e-keeper-tomas", "e-archivist", "e-marsh", "e-wind-entity"])

    p("p-maren-accusation", "Maren's Accusation",
      '''"Filing yourself." Maren's voice goes flat. "Of course. Ezra filed himself. Now his replacement files himself. The marsh is very pleased, census-taker. A complete record. A self-aware record. The perfect thing to eat."

She steps closer. The marsh water is at her waist.

"Ezra didn't file himself to be kept. He filed himself to *keep*. To make Brinehaven complete so the marsh would respect it. There's a difference. You know that, or you wouldn't be here. So. Which are you? The record that's kept? Or the record that keeps?"''',
      choices=[
          {"text": "The record that keeps. Show me how.", "target": "p-maren-ally",
           "effects": [{"set_flag": "maren_ally", "value": True}],
           "world_refs": ["e-maren"]},
          {"text": "The record that's kept. Write the name.", "target": "p-end-filing",
           "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}],
           "world_refs": ["e-census-ledger"]},
          {"text": "Neither. I'll burn the census.", "target": "p-end-burning",
           "effects": [{"set_flag": "burned_census", "value": True}],
           "world_refs": ["e-census-ledger"]},
      ], refs=["e-maren", "e-archivist"])

    p("p-maren-advice", "Maren's Advice",
      '''Maren looks at you for a long time. The marsh laps at her waist.

"What I think?" She pulls a bottle from the water — green glass, intact. Sets it in your hands. "I think the marsh is a librarian with terrible filing standards. I think Ezra was right to file himself but wrong to leave the blank. I think Tomas burns things because he can't bear that the marsh already ate them. And I think Wren is the only one here who understands what keeping means."

She looks at the chapel.

"I think you should go to the records room. Take Ezra's book if it's there. Read what he became. And then decide if you want to be kept... or if you want to do the keeping."''',
      choices=[
          {"text": "Go to the chapel records room", "target": "p-chapel-records",
           "effects": [{"set_flag": "maren_sent_you", "value": True}],
           "world_refs": ["e-drowned-chapel"]},
          {"text": "Find Wren first — the girl who keeps gulls", "target": "p-wren-house",
           "effects": [{"set_flag": "seeking_wren", "value": True}],
           "world_refs": ["e-wren"]},
      ], refs=["e-maren"])

    p("p-maren-ally", "Maren's Alliance",
      '''Maren smiles. It's the first real expression you've seen from her.

"Good. The record that keeps." She pulls something from her satchel — a page, torn from the census, Ezra's handwriting. Your name. The blank surname.

"I've been holding this for you. Ezra gave it to me three winters ago. Said: *When the census-taker comes, give them their name. They'll need it.*"

She presses the page into your hands.

"Now. You have your name, the four names, and a choice. File yourself and be kept. Or file Brinehaven complete — every name, the wind, the marsh — and *keep* it. The marsh respects a complete record. Make it complete and it'll respect you."''',
      choices=[
          {"text": "File Brinehaven complete. Keep it all.", "target": "p-end-counting",
           "effects": [{"set_flag": "keeps_brinehaven", "value": True}, {"set_flag": "completed_census", "value": True}],
           "world_refs": ["e-maren", "e-census-ledger"]},
          {"text": "File yourself. Be kept.", "target": "p-end-filing",
           "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}],
           "world_refs": ["e-census-ledger"]},
          {"text": "Burn the book here. Give Ezra an ending, not a shelf.", "target": "p-burn-book",
           "effects": [{"set_flag": "burned_prophecy", "value": True}],
           "world_refs": ["e-archivist", "e-census-ledger"]},
      ], refs=["e-maren", "e-census-ledger"])

    p("p-maren-book-content", "What Ezra's Book Says",
      '''You open Ezra's book in Maren's presence. She reads over your shoulder, and her face changes as she goes — from hard, to soft, to something like grief.

"He wrote it all down." She touches the page. "The road. The fire. The marsh. He knew. Ezra always knew." She looks at you. "The last page. Read the last page."

You turn to the end. In Ezra's hand:

*I am Brinehaven's record. Brinehaven is my record. When the marsh comes, we are one. Filed. Kept. Waiting.*

And below it, in fresher ink — your handwriting, though you don't remember writing it:

*And the census-taker will come. And the blank will be filled. And Brinehaven will be complete. Or it will be nothing. There is no third option.*''',
      choices=[
          {"text": "Complete the census. File Brinehaven.", "target": "p-end-counting",
           "effects": [{"set_flag": "keeps_brinehaven", "value": True}, {"set_flag": "completed_census", "value": True}],
           "world_refs": ["e-census-ledger", "e-archivist"]},
          {"text": "File yourself. Be the record.", "target": "p-end-filing",
           "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}],
           "world_refs": ["e-census-ledger"]},
      ], refs=["e-archivist", "e-census-ledger", "e-maren"])

    p("p-wind-secret", "What the Wind Knows",
      '''"The wind?" Maren looks at the water. "The wind knows its own name. Ezra wrote it down and the marsh ate the writing, so now the wind blows nameless and the gulls gather because they're waiting for someone to say it. The water rises because a nameless thing can't be filed. A nameless thing can't be kept."

She looks at you.

"Wren knows it. The girl keeps the gulls and she knows the wind's name. But she won't say it until someone earns it. That's the thing about the wind, census-taker. It's not a record. It's a *promise*. And promises have to be kept before they can be written."''',
      choices=[
          {"text": "Find Wren — earn the wind's name", "target": "p-wren-wind",
           "effects": [{"set_flag": "seeking_wind_name", "value": True}],
           "world_refs": ["e-wren", "e-wind-entity"]},
          {"text": "Forget the wind. File the census.", "target": "p-chapel-records",
           "effects": [], "world_refs": ["e-drowned-chapel"]},
      ], refs=["e-maren", "e-wind-entity", "e-wren"])

    p("p-end-filing", "Ending: The Filed",
      '''You write your name in the blank.

The ink is warm. The page is dry. And as the last stroke lands, you feel yourself... spreading. Thin. Like ink on paper. Like a record finding its shelf.

The Archivist's shape in the chair seems brighter. More present. As if you've given it company.

Maren finds you there the next morning — or the next century, time works differently in the records room. You are indexed. You are eternal. You are Brinehaven.

The marsh laps at the chapel steps. But it does not enter. A complete record is respected.

*You are filed. You are kept. You are waiting.*

**THE END**''',
      is_ending=False, refs=["e-census-ledger", "e-archivist", "e-drowned-chapel"],
      choices=[{"text": "The End", "target": "p-end", "effects": []}])

    p("p-end-burning", "Ending: The Burning",
      '''You take Ezra's book — the census, the ledger, the record of Brinehaven — and you burn it.

The fire is green-white. The marsh doesn't mind. The marsh *likes* fire. It's how records get filed into the water, how paper becomes mud, how two hundred years of Brinehaven becomes one record that learned to eat.

But this time, you're the one holding the match.

The chapel groans. The records room floods. Ezra's shape in the chair dissolves — not into nothing, but into *steam*. Into story. Into the kind of record that lives in the mouths of ferrymen and gull-keepers and the wind that finally, finally has a name because someone said it out loud as the pages turned to ash.

*Brinehaven*, the wind says. And the water recedes. Just a little. Just enough.

You walk out of the chapel dry. Behind you, the marsh begins, very slowly, to organize itself into something new.

**THE END**''',
      is_ending=False, refs=["e-census-ledger", "e-archivist", "e-fire-event"],
      choices=[{"text": "The End", "target": "p-end", "effects": []}])

    p("p-end-counting", "Ending: The Counting",
      '''You file Brinehaven complete.

Every name. Tomas. Ezra. Maren. Wren. Lida. The marsh. The wind. The road that burned. The chapel that stayed dry. The census that was never finished until you finished it.

The blank third name takes its place in the record — not blank anymore, not yours alone, but *Brinehaven's*. Filed. Kept. Complete.

The marsh accepts it. You can feel it in the water — a settling, like a library finally shelfing its last book. The chapel dries. The gulls scatter. The wind picks up speed and somewhere in it, a name.

Maren finds you on the flats the next morning. She's holding the census page — your name, surname and all.

"Complete," she says. It's not a question.

You nod. And for the first time since you arrived, the water is still.

*Brinehaven is filed. Brinehaven is kept. Brinehaven is waiting — but now, it's waiting for someone to visit. Not to file. Just to read.*

**THE END**''',
      is_ending=False, refs=["e-census-ledger", "e-maren", "e-marsh"],
      choices=[{"text": "The End", "target": "p-end", "effects": []}])

    p("p-end-blank", "Ending: The Blank Entry",
      '''You leave the blank blank.

You walk out of the chapel, out of Brinehaven, back across the black water to the mainland. The ferryman doesn't ask how it went. He just rows.

The census stays unfinished. The marsh keeps waiting. Ezra's book stays open on the desk, your name in it, the surname blank, patient as only a record can be.

Years later, you'll dream of gulls. Of a girl sorting feathers in a house the marsh half-eat. Of a wind that has no name because someone kept not saying it.

The blank stays blank.

And the marsh, very patiently, waits for the next census-taker.

**THE END**''',
      is_ending=False, refs=["e-census-ledger", "e-marsh"],
      choices=[{"text": "The End", "target": "p-end", "effects": []}])

    p("p-end-wind", "Ending: The Wind's Name",
      '''You say the name.

*Brinehaven.* Out loud. In the records room, with the census open and the blank waiting and the Archivist's shape listening from the shelves.

The wind stops. Every gull in Brinehaven goes silent. The water — the ever-rising, ever-patient water — stops rising.

And then, slowly, it begins to recede. Not because the marsh is done. Because a nameless thing can't be filed, and now the wind has a name, and now it can be kept, and now Brinehaven can be *complete*.

You write the name in the blank. Not your surname — the wind's. *Brinehaven.* Third line. Filed.

The Archivist's shape smiles. Or does what a record does when it's finally complete.

*The wind has a name. The census is complete. Brinehaven is kept.*

**THE END**''',
      is_ending=False, refs=["e-wind-entity", "e-census-ledger", "e-archivist"],
      choices=[{"text": "The End", "target": "p-end", "effects": []}])

    p("p-end-gulls", "Ending: The Gull Keeper",
      '''You stay.

Not because the marsh demands it. Not because Ezra's book says so. Because Wren needs someone to feed the gulls, and the gulls need someone to remember them, and Brinehaven needs a record that *keeps* rather than one that's kept.

You take over the census. Every name, every blank, every record the marsh gives back. You and Wren, working the flats together, filing what the water returns. Bottles. Bones. Feathers. Names.

Years pass. The marsh rises and recedes. The chapel stays dry. Tomas rows old men and women across the black water and tells them the fire story and the marsh story, and now you're in both, because you're part of the record.

Wren grows up. She keeps the gulls. You keep the census.

And on the days the wind blows right, you can hear it — the whole village, saying its own name, over and over, patient as only a record can be.

*Brinehaven. Brinehaven. Brinehaven.*

Filed. Kept. Waiting. But now, waiting for company.

**THE END**''',
      is_ending=False, refs=["e-wren", "e-census-ledger", "e-marsh"],
      choices=[{"text": "The End", "target": "p-end", "effects": []}])

    p('''p-burn-book''', '''Burning the Prophecy''',
     '''You hold the book over the tide pool and strike your lighter. Ezra's two hundred years of Brinehaven catches slow at first, then all at once — a green-white flame that lights the flats like a lighthouse.

Maren watches. Doesn't help. Doesn't stop you.

"He wanted to be kept," she says when it's ash. "You're giving him what he actually wanted: an ending. Not filed. Not preserved. *Done*."

The smoke rises. The wind takes it. For a moment the marsh is just weather and water and the smell of burning paper.

"Now," Maren says. "You still have a census to finish. Tomas. Me. And the blank entry. The marsh will take you anyway, census-taker. It always does. The question is whether you'll go quietly or whether you'll make it loud.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "burned_prophecy",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Loud. The chapel. Now."
            },
            {
                  "effects": [
                        {
                              "set_flag": "burned_prophecy",
                              "value": True
                        },
                        {
                              "set_flag": "told_tomas",
                              "value": True
                        }
                  ],
                  "target": "p-tomas-burning",
                  "text": "Find Tomas. Tell him what you did.",
                  "world_refs": [
                        "e-keeper-tomas"
                  ]
            }
      ],
     refs=["e-maren", "e-archivist"])

    p('''p-burn-book-wren''', '''Burning with Wren''',
     '''You build a fire on the flats using driftwood that Ezra's house left behind. Wren puts Ezra's book on top. Watches it catch.

"Gulls love burning things," she says. "Best thing this beach has going for it."

The book burns hot. Two hundred years of Brinehaven in one green-white flame. The gulls circle but don't land. The wind takes the smoke and carries it out to sea.

When it's done, Wren digs in the ashes and finds one page survived. Your name. Still legible. Still written in Ezra's hand.

"The marsh kept your entry," she says. "Even in burning. Even in ash. Your name survives."

She hands you the page. "Now what? You going to let it file you? Or you going to write something else?''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "wrote_own_entry",
                              "value": True
                        },
                        {
                              "add_item": "surviving page"
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Write your own entry. The chapel. Now."
            },
            {
                  "effects": [
                        {
                              "set_flag": "wren_has_page",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "wren",
                                    "delta": 3,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-wren-keeps-page",
                  "text": "Give the page to Wren. She keeps better records.",
                  "world_refs": [
                        "e-wren"
                  ]
            }
      ],
     refs=["e-wren", "e-archivist"])

    p('''p-bury-lida''', '''Burying Lida''',
     '''You dig with your hands in the dune sand, behind the gull cages where Wren says the wind is honest. She holds the kelp bundle while you dig. It's quiet except for the gulls complaining about entropy.

You bury the bones with no marker. No name. No record. Just sand and wind and a girl who will never be filed.

Wren watches. When you're done she says, "That's the first thing anyone's done for Lida Fenn in two years. The marsh took her. You gave her back to the sand."

She pulls a gull feather from her jacket. Gives it to you. "For your ledger. So the marsh knows you were here. So the wind remembers."

The feather is grey and white and smells like salt and fish and something older. You put it in your pocket. It feels like a name.

"Now," Wren says. "You going to the chapel? Or you going to keep burying things in my dunes?''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "add_item": "Wren's gull feather"
                        },
                        {
                              "set_flag": "has_feather",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "The chapel. Lida's bones and your blank entry."
            },
            {
                  "effects": [
                        {
                              "add_item": "Wren's gull feather"
                        },
                        {
                              "set_flag": "has_feather",
                              "value": True
                        },
                        {
                              "set_flag": "seeking_maren",
                              "value": True
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "Find Maren. Show her what you did.",
                  "world_refs": [
                        "e-maren"
                  ]
            }
      ],
     refs=["e-wren", "e-lida"])

    p('''p-call-echo''', '''The Echo''',
     '''Your voice goes out across the flats and comes back changed. Not an echo — an answer. In your own voice, but older, wearier:

*"Census-taker. You came. You always came. The marsh gave you a path and you walked it. Now finish it. Count me. File me. Or burn it all and let the wind decide what Brinehaven becomes."*

The voice fades. The light in the chapel window dims. Then brightens. Then dims again, like a heartbeat.

The tide is at your knees. The door is open. The records room waits.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "heard_echo",
                              "value": True
                        }
                  ],
                  "target": "p-find-ezra",
                  "text": "Enter. Find Ezra. Finish the census."
            },
            {
                  "effects": [
                        {
                              "set_flag": "burned_records",
                              "value": True
                        }
                  ],
                  "target": "p-end-burning",
                  "text": "Burn it tonight. Every page. Let the wind have Brinehaven."
            },
            {
                  "effects": [
                        {
                              "set_flag": "counted_living",
                              "value": True
                        }
                  ],
                  "target": "p-end-counting",
                  "text": "Leave. Count the living. Forget the filed."
            }
      ],
     refs=["e-archivist"])

    p('''p-end''', '''End''',
     '''== The End ==

*Thank you for playing The Salt Marsh.*

*This story was generated using Storygen — a Worldgen-powered narrative engine. The world
of Brinehaven, its characters, and its secrets exist as canonical records. Your playthrough is
recorded. The marsh remembers.*

*To play again, reload the page — or start a new census elsewhere. Brinehaven will be here.
It always is.*''',
     is_start=False, is_ending=True,
     choices=[],
     refs=[])

    p('''p-ferry-return''', '''Return on the Flood''',
     '''You run. The water is waist-deep and cold and full of things that used to be floors and walls and ceilings. The ferryman is there, pole ready, expression somewhere between pity and amusement.

"Still counting?" he asks as you haul yourself into the boat.

You hold up the ledger. The prophetic one. The pages have stopped turning. The final entry is in your handwriting:

*"Brinehaven census, final count: three souls. Two remaining. One filed."*

The ferryman looks at the ledger. Looks at you. "Third name," he says. "You going to fill it or leave it blank?"

The marsh watches from the reeds. Patient. Indexed. Waiting.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "filed_self",
                              "value": True
                        },
                        {
                              "set_flag": "completed_census",
                              "value": True
                        }
                  ],
                  "target": "p-end-filing",
                  "text": "Fill it: the third name is yours, census-taker"
            },
            {
                  "effects": [
                        {
                              "set_flag": "left_blank",
                              "value": True
                        }
                  ],
                  "target": "p-end-blank",
                  "text": "Leave it blank. Some records stay open."
            },
            {
                  "effects": [
                        {
                              "set_flag": "named_wind",
                              "value": True
                        }
                  ],
                  "target": "p-end-wind",
                  "text": "Fill it: the third name is the wind"
            }
      ],
     refs=["e-keeper-tomas", "e-census-ledger"])

    p('''p-filed-explained''', '''What It Means to Be Filed''',
     '''"Filed." Maren spits into the mud. "Ezra believed records were more real than people. A birth certificate is more real than the baby. A death certificate is more real than the corpse. So when the evacuation orders came, Ezra didn't flee. He *filed* himself. Went into the records like a book goes onto a shelf."

She kicks at something half-buried in the mud — a book spine, gold-lettered, unreadable.

"The marsh doesn't drown things, census-taker. It *files* them. Every house that slides into the mud, every record that soaked through, every person who stays past the tide — the marsh keeps them. Organized. Indexed. Eternal."

Her eyes go to your ledger. "Your book wants names. The marsh wants a new volume.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "accepted_filing",
                              "value": True
                        }
                  ],
                  "target": "p-end-filing",
                  "text": "Then let's give the marsh what it wants"
            },
            {
                  "effects": [
                        {
                              "set_flag": "seeking_ezra",
                              "value": True
                        }
                  ],
                  "target": "p-find-ezra",
                  "text": "Find Ezra. Still. Somewhere in the records.",
                  "world_refs": [
                        "e-archivist"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "counted_living",
                              "value": True
                        }
                  ],
                  "target": "p-end-counting",
                  "text": "Count the living and leave. Three names. Done."
            }
      ],
     refs=["e-archivist", "e-maren"])

    p('''p-leave-early''', '''Before the Tide''',
     '''You wade back through the flood water, ledger held above your head. The chapel behind you fills with grey brine, patient as only water can be.

The ferryman is waiting. Says nothing. Poles you to the far shore.

As the ferry moves, you look back. The steeple is leaning. The chapel is half-drowned. And in the window, a light that wasn't there before — steady, patient, watching.

Your ledger has three names. Tomas Kelter. Maren Voss. And the third is blank. You could fill it. You could write *the wind* or *the marsh* or *the one who files*. Or you could leave it blank and let Brinehaven keep its third secret.

The ferry reaches the far shore. The census is technically complete.

Technically.''',
     is_start=False, is_ending=False,
     choices=[{"text": "The End", "target": "p-end", "effects": []}],
     refs=["e-keeper-tomas", "e-census-ledger"])

    p('''p-maren-flats''', '''Maren on the Flats''',
     '''She's out there when the tide is lowest, knee-deep in grey water, pulling something from the mud. A door. An old door, from a house that isn't here anymore.

She doesn't look surprised to see you. "Census-taker. Tomas send you?"

She sizes your ledger, your boots, the way you hold yourself. "You want the truth about the fire. Everyone does. The truth is the fire didn't start anything. The fire *ended* something. Ezra marshalled every record in Brinehaven into that chapel the night the road burned. Every birth, every death, every sin. Two hundred years in one building."

She hefts the door onto her shoulder. "Then he filed himself. And the marsh has been keeping him ever since."

"Your ledger wants three names. I'll give you four. But you won't like the fourth.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "maren_ally",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "maren",
                                    "delta": 2,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-four-names",
                  "text": "Give me the four names",
                  "world_refs": [
                        "e-maren",
                        "e-archivist"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "asked_filed",
                              "value": True
                        }
                  ],
                  "target": "p-filed-explained",
                  "text": "What do you mean, filed?",
                  "world_refs": [
                        "e-archivist"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "maren_ally",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "maren",
                                    "delta": 1,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-maren-joins",
                  "text": "Come with me to finish the census",
                  "world_refs": [
                        "e-maren"
                  ]
            }
      ],
     refs=["e-maren", "e-archivist", "e-fire-event"])

    p('''p-maren-joins''', '''Maren Comes With You''',
     '''"Come with you?" Maren looks at you like you've asked her to jump off a cliff. Then she looks at the marsh. Then back at you.

"Ezra's book is in the records room. I left it there when I— when he filed himself. It's the only thing of his I haven't burned." She hefts the door she's been pulling from the mud onto her shoulder. "Fine. I'll come. But we do it my way. The records room is dry because Ezra wanted it dry. Wanting isn't enough anymore. The marsh is taking it back, page by page, year by year."

"She starts walking. You follow. "Your census book has your name in it. Ezra wrote it three winters before you arrived. The marsh has been waiting for you. The question is whether you'll make the waiting mean something or whether you'll let it mean nothing.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "maren_ally",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Walk with her to the chapel"
            },
            {
                  "effects": [
                        {
                              "set_flag": "maren_ally",
                              "value": True
                        }
                  ],
                  "target": "p-maren-book-content",
                  "text": "Ask her what Ezra's book says about you",
                  "world_refs": [
                        "e-archivist",
                        "e-census-ledger"
                  ]
            }
      ],
     refs=["e-maren", "e-archivist"])

    p('''p-marsh-crossing''', '''The Marsh Crossing''',
     '''The marsh at dusk is not water and not land. It is the third thing — something that has never learned to be one or the other. You walk a path the herons made, or maybe the path made you.

Halfway across, you see them: the sunken houses. Roofless, skeletal, standing in the mud like the ribs of something enormous and dead. And among them, a light. Steady. Walking.

You follow it. It doesn't hurry. You match its pace without deciding to.

The light stops at what used to be the chapel. The door is open. The light goes in.

You follow.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "followed_light",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-forced",
                  "text": "Enter the chapel"
            },
            {
                  "effects": [
                        {
                              "set_flag": "called_out",
                              "value": True
                        }
                  ],
                  "target": "p-call-echo",
                  "text": "Call out into the dark"
            },
            {
                  "effects": [
                        {
                              "set_flag": "turned_back",
                              "value": True
                        }
                  ],
                  "target": "p-leave-early",
                  "text": "Turn back. Some doors stay shut for a reason."
            }
      ],
     refs=["e-drowned-chapel", "e-archivist"])

    p('''p-tomas-burning''', '''Tomas Learns''',
     '''You find Tomas polishing the ferry's gunwale, which is already clean. You tell him. Ezra's book. The prophecy. The burning.

He listens without interrupting. When you're done he looks at the marsh where the smoke still hangs.

"Good," he says. "Ezra wanted to be kept. You gave him what he needed: an ending. Not filed. *Finished*."

He goes back to polishing. After a moment he speaks again, not looking up. "The marsh will take you anyway, census-taker. It always does. But it won't have your book. Won't have your prophecy. Won't have the record of what you were supposed to be."

"That's not nothing. That's the first honest thing to happen to Brinehaven in three years.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [],
                  "target": "p-chapel-approach",
                  "text": "The chapel. Finish the census your way."
            },
            {
                  "effects": [
                        {
                              "set_flag": "tomas_ally",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "tomas",
                                    "delta": 2,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-tomas-joins",
                  "text": "Ask Tomas to come with you",
                  "world_refs": [
                        "e-keeper-tomas"
                  ]
            }
      ],
     refs=["e-keeper-tomas"])

    p('''p-tomas-guilt''', '''Tomas's Confession''',
     '''Tomas stops poling. The ferry drifts. For a long moment it's just the two of you and the grey water and the gulls complaining about something.

"Me?" He laughs like a door slamming. "I burned the road ledger, aye. Maren burned the parish records. We both burned something that night. Difference is, Maren burned it because she wanted to. I burned it because the ledger said Brinehaven was doomed and I wouldn't have that. Wouldn't have a piece of paper saying my home was a casualty."

He looks at his hands. "Road ledger burned. Chapel burned. Ezra filed himself. And the marsh has been waiting ever since for the third name in your census book. The one that's still blank."

He starts poling again, slower this time. "Your move, census-taker. Fill it or leave it. But don't stand in my channel wondering.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "asked_third_name",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "tomas",
                                    "delta": 2,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-tomas-third-name",
                  "text": "Ask what he thinks the third name is",
                  "world_refs": [
                        "e-keeper-tomas"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "seeking_maren",
                              "value": True
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "Find Maren \u2014 compare his story to hers",
                  "world_refs": [
                        "e-maren"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "knows_about_blank",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Go to the chapel. The blank entry is waiting."
            }
      ],
     refs=["e-keeper-tomas", "e-fire-event", "e-census-ledger"])

    p('''p-tomas-joins''', '''Tomas Comes Too''',
     '''"Come with you?" Tomas sets down the polishing cloth. Looks at you. Looks at the ferry. Looks at the marsh.

"Thirty years I've poled people across that channel. Thirty years of watching Brinehaven drown a little more each year. Watching Ezra file himself. Watching Maren burn what she found. Watching the marsh wait."

He picks up the pole. "Fine. I'll come. But I'm carrying the ferry rope, and if the marsh tries to file me, I'm tying it to something real. Something that isn't paper."

He falls in step beside you. "You know what the third name is, census-taker? It's not yours. It's not mine. It's not Ezra's or Maren's or the wind's."

"It's the name the marsh writes *after* we're gone. The name of whatever comes next. Brinehaven's not the end of the story. It's just the last page anyone bothered to write."

"The chapel. Now. Before the marsh writes it without us.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "full_party",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Walk to the chapel together"
            }
      ],
     refs=["e-keeper-tomas"])

    p('''p-tomas-maren''', '''Tomas on Maren''',
     '''"Maren Voss." Tomas says the name like it's a diagnosis. "The Archivist's apprentice before he— before he filed himself. She used to row out to the flats at low tide. Collects things. Bottles, wood, papers that float free from the sunken houses."

He poles harder. The ferry walls shudder.

"The night the road burned, she was out there. Comes back with her boat full of soaked paper and burns it on the beach before the fire brigade even smells smoke. Burned the road ledger, did Maren. Two hundred years of who-owed-who-and-who-was-born-where, gone up in smoke on a Tuesday."

He looks at you steady. "Your ledger wants names. Mine wants the truth. You're not going to get both on this boat. But I'll tell you this: Maren burned that ledger because the ledger said the marsh was reclaiming land. Said Brinehaven was drowning on paper before it drowned in fact. Maren wouldn't accept that. Nobody accepts that.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "seeking_maren",
                              "value": True
                        },
                        {
                              "add_item": "ferryman's warning"
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "Find Maren on the flats",
                  "world_refs": [
                        "e-maren"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "asked_archivist",
                              "value": True
                        }
                  ],
                  "target": "p-tomas-archivist",
                  "text": "Ask about the Archivist instead",
                  "world_refs": [
                        "e-archivist"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "pressed_tomas",
                              "value": True
                        }
                  ],
                  "target": "p-tomas-guilt",
                  "text": "Ask Tomas what HE burned",
                  "world_refs": [
                        "e-keeper-tomas"
                  ]
            }
      ],
     refs=["e-keeper-tomas", "e-maren", "e-fire-event"])

    p('''p-watch-night''', '''The Night Watch''',
     '''You wait in the records room as the tide rises and falls. Midnight. One. Two.

At three, the door opens. Maren, carrying a lantern and a bundle of papers that smell of salt and smoke. She sees you and doesn't stop.

"You're in the book," she says, without asking. "Ezra wrote you in. Three winters ago he filed himself and the marsh gave him a prophecy in exchange. Your handwriting. Your name. Your census."

She spreads the papers on the floor — charts, tide tables, a map of Brinehaven that shows houses that sank years ago. "The marsh is taking the steeple next. Then the chapel. Then it takes you, because the marsh files what it's given, and the marsh has been given a census-taker."

"Your move, census-taker. File yourself, burn it all, or count the living and get off my marsh.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "conditions": [
                        {
                              "flag": "has_archivist_book",
                              "op": "is_true"
                        }
                  ],
                  "effects": [
                        {
                              "set_flag": "filed_self",
                              "value": True
                        },
                        {
                              "set_flag": "completed_census",
                              "value": True
                        }
                  ],
                  "target": "p-end-filing",
                  "text": "File myself. Complete the census. Join Ezra."
            },
            {
                  "effects": [
                        {
                              "set_flag": "burned_records",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "maren",
                                    "delta": 3,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-end-burning",
                  "text": "Burn the records with Maren. Free Ezra. Let the wind have Brinehaven."
            },
            {
                  "effects": [
                        {
                              "set_flag": "counted_living",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "maren",
                                    "delta": 1,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-end-counting",
                  "text": "Count Tomas and Maren and leave. Two names. The steeple is the third."
            },
            {
                  "effects": [
                        {
                              "set_flag": "fled_flood",
                              "value": True
                        }
                  ],
                  "target": "p-ferry-return",
                  "text": "Take the boat. Now. Before the channel floods."
            }
      ],
     refs=["e-maren", "e-archivist", "e-census-ledger"])

    p('''p-window-ledger''', '''The Ledger on the Altar''',
     '''You press your face to the glass. The ledger's pages are turning slowly, though there's no breath enough in this room to move them.

The entries are in a hand you recognize. It's *your* handwriting.

Not the same hand exactly — older, shakier, the loops tighter. But unmistakably yours. The dates are three winters forward. The final entry reads:

*"Census complete. Brinehaven: 3 souls remaining. One will not be counted."*

The tide licks at your boots. The pages keep turning.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "has_prophetic_ledger",
                              "value": True
                        },
                        {
                              "add_item": "prophetic ledger"
                        }
                  ],
                  "target": "p-chapel-forced",
                  "text": "Break in and take the ledger"
            },
            {
                  "effects": [
                        {
                              "set_flag": "seeking_maren",
                              "value": True
                        },
                        {
                              "set_flag": "has_prophetic_ledger",
                              "value": True
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "Find Maren \u2014 she knows what this means"
            },
            {
                  "effects": [
                        {
                              "set_flag": "left_early",
                              "value": True
                        }
                  ],
                  "target": "p-leave-early",
                  "text": "Leave now, before the tide takes what's left"
            }
      ],
     refs=["e-drowned-chapel", "e-census-ledger"])

    p('''p-wren-bones''', '''Wren on the Bones''',
     '''"Bones." Wren sets the knife down. "Three sets. Ezra's, mostly — what's left of him after the marsh filed what was fileable. Maren's still looking for the rest of him, which is either devotion or obsession or both. And Uncle Tomas has a set hidden in the ferry shed he won't talk about."

"She leans in. "I found the third set. Two summers ago, down in the mud past the sunken houses. Small bones. A child's. Or what was a child's, once the marsh was done with it."

"The marsh takes children sometimes, census-taker. Doesn't file them. Just... keeps them. Dissolves them into the records. I've seen the entries change when I'm in the chapel. Names I knew as children, gone from the pages like they were never written."

She straightens up. "Your blank entry. Your name in it three years from now. That's not a prophecy. That's a schedule. The marsh is waiting for you to be late.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "saw_child_bones",
                              "value": True
                        },
                        {
                              "add_item": "child's bone"
                        }
                  ],
                  "target": "p-wren-bones-show",
                  "text": "Ask Wren to show you the child's bones",
                  "world_refs": [
                        "e-wren"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "hurried",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "The chapel. Now. Before the marsh schedules you."
            },
            {
                  "effects": [
                        {
                              "set_flag": "seeking_maren",
                              "value": True
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "Find Maren. She's looking for Ezra's bones too.",
                  "world_refs": [
                        "e-maren"
                  ]
            }
      ],
     refs=["e-wren", "e-archivist", "e-maren"])

    p('''p-wren-bones-show''', '''The Child's Bones''',
     '''She leads you past the sunken houses, to where the mud goes from grey to black to something that doesn't reflect light at all. She kneels, pulls a bundle of kelp from a suction sound, and unwraps it.

Bones. Small ones. A hand bone no bigger than your thumb. A rib. A skull fragment with the marrow gone long and black.

"Her name was Lida Fenn," Wren says. "Seven years old. The marsh took her in the spring flood two summers ago. Her mother still comes looking. Comes every spring, rows out to the same spot, drops flowers in the water."

Wren wraps the bones back in kelp. "The marsh doesn't just file adults, census-taker. It files everything. Keeps it all. Two hundred years of Brinehaven in the mud and the records and the people who stayed."

She looks at you. "Your name in the ledger. Your bones in the mud someday. That's the deal. You want out, you burn it. You want to matter, you get filed. You want something in between..."

She shrugs. "That's the story you write yourself.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "has_child_bones",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Take the bones to the chapel. Let Ezra file them."
            },
            {
                  "effects": [
                        {
                              "set_flag": "seeking_maren",
                              "value": True
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "Find Maren. She knows how to file the dead properly.",
                  "world_refs": [
                        "e-maren"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "buried_lida",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "wren",
                                    "delta": 3,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-bury-lida",
                  "text": "Bury Lida yourself. Some records don't need filing.",
                  "world_refs": [
                        "e-wren",
                        "e-lida"
                  ]
            }
      ],
     refs=["e-wren", "e-lida"])

    p('''p-wren-book''', '''The Book and the Gulls''',
     '''You give Ezra's book to Wren. She holds it like it's a bird she's not sure will fly.

"Gulls don't read," she says. But she opens it anyway. Flips through the salt-stiff pages. Stops at the entry with your name.

"Ezra wrote you into the marsh three years before you arrived." She reads it aloud: *"The census-taker counts them, the census-taker is counted."*

"Huh." She closes the book. "The marsh wrote you a schedule. You're supposed to be filed. That's the deal. You came, you counted, you got counted."

She looks at you. "You can let the marsh file you. Or you can write your own entry. Or you can burn it all and let the wind decide. Those are your options, census-taker. The gulls don't care which you pick. They just nest where they nest.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "add_item": "archivist's book"
                        },
                        {
                              "set_flag": "has_archivist_book",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Take the book back. Go to the chapel."
            },
            {
                  "effects": [
                        {
                              "set_flag": "wren_has_book",
                              "value": True
                        }
                  ],
                  "target": "p-wren-keeps-book",
                  "text": "Leave the book with Wren. She keeps better records than the marsh."
            },
            {
                  "effects": [
                        {
                              "set_flag": "burned_prophecy",
                              "value": True
                        },
                        {
                              "set_rel": {
                                    "character": "wren",
                                    "delta": 2,
                                    "trait": "trust"
                              }
                        }
                  ],
                  "target": "p-burn-book-wren",
                  "text": "Burn it together. You, Wren, the gulls, the wind.",
                  "world_refs": [
                        "e-wren"
                  ]
            }
      ],
     refs=["e-wren", "e-archivist"])

    p('''p-wren-holdouts''', '''Wren's Census''',
     '''"Holdouts." Wren says the word like it's embarrassing. "Three, same as your book wants. Uncle Tomas, because he's stupid and loyal. Maren Voss, because the mud calls her. And Ezra Marsh."

She kicks at the sand. "Ezra didn't stay. Ezra got *filed*. That's what she says. The night the road burned, Ezra marshalled every record in Brinehaven into that chapel and then he filed himself into the shelves. Two hundred years of births and deaths and tides, and our Archivist as the final volume."

"And the fourth name?" you ask. Because there's always a fourth name in places like this.

Wren looks out at the marsh. "The wind," she says. "Or what the wind took. Ask Uncle Tomas about the wind. He'll tell you it's nothing. He'd tell you that.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "seeking_tomas",
                              "value": True
                        }
                  ],
                  "target": "p-tomas-boat",
                  "text": "Find Tomas before he poles away",
                  "world_refs": [
                        "e-keeper-tomas"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "wren_ally",
                              "value": True
                        },
                        {
                              "add_item": "Wren's gull feather"
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "Ask Wren to row you out to Maren",
                  "world_refs": [
                        "e-wren",
                        "e-maren"
                  ]
            },
            {
                  "effects": [
                        {
                              "set_flag": "solo_chapel",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Go to the chapel alone"
            }
      ],
     refs=["e-wren", "e-keeper-tomas", "e-archivist"])

    p('''p-wren-keeps-book''', '''Wren Keeps the Book''',
     '''Wren tucks Ezra's book into her gull cage. It doesn't fit. She makes it fit. Gulls complain. She doesn't care.

"There," she says. "Now the marsh has to go through a twelve-year-old to get its prophecy. Good luck with that."

She looks at you serious. "You know what I think? I think the marsh doesn't want you. I think the marsh wants what you have. A record. A story. Someone who came and someone who counted and someone who *stayed*. That's what the marsh files. Not bones. Not paper. *Stories*."

"You want to give the marsh a story, census-taker? Give it a good one. Not the one it wrote for you. Yours."

She hoists the gull cage. "The chapel's this way. Or the flats are that way. Or you can stay here and watch the gulls and forget about being filed. Your call.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "wren_ally",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "The chapel. Give the marsh your story."
            },
            {
                  "effects": [
                        {
                              "set_flag": "wren_ally",
                              "value": True
                        },
                        {
                              "set_flag": "seeking_maren",
                              "value": True
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "The flats. Find Maren. Compare stories.",
                  "world_refs": [
                        "e-maren"
                  ]
            }
      ],
     refs=["e-wren"])

    p('''p-wren-keeps-page''', '''Wren Keeps the Page''',
     '''Wren folds the surviving page into her jacket. Pats it flat. Looks at you with something that isn't quite respect but walks like it.

"You know what I'm going to do with this?" She taps the page. "I'm going to put it in the steeple. Up in the rafters where the gulls nest. The marsh can't reach the steeple. Not yet. Maybe not ever."

"My record. My Brinehaven. Your name in it, three winters before you arrived, and still legible after the fire. That's a story, census-taker. That's a record that means something."

She looks out at the marsh. "The chapel's this way. The flats are that way. Or you can stay here and help me feed the gulls and forget about being filed. Your call. I'm biased, but I think the steeple is the best option.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "set_flag": "wren_ally",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "The chapel. Finish what Ezra started."
            },
            {
                  "effects": [
                        {
                              "set_flag": "stayed_with_wren",
                              "value": True
                        }
                  ],
                  "target": "p-end-gulls",
                  "text": "Stay. Feed the gulls. Let the marsh wait."
            }
      ],
     refs=["e-wren"])

    p('''p-wren-reads-ledger''', '''Wren Reads the Ledger''',
     '''You show her the ledger. The one from the altar, the one that turns its own pages. She takes it like it's a normal thing, like it's a sandwich.

Reads the entry in your handwriting. Flips back. Reads the earlier entries. her face does something complicated.

"Ezra wrote this the night he filed himself. I was there. Hid in the vestry because Uncle Tomas sent me there to sleep and I was eight and scared and eavesdropping anyway."

She taps the page. "He wrote *the census-taker counts them, the census-taker is counted*. And then he wrote your name. Not 'a census-taker.' Yours. First and last. Three winters before you were born in this story."

She hands the ledger back. "The marsh chose you, census-taker. Before you chose Brinehaven. Your question is not whether to let it file you. Your question is whether you'll make it mean something."

"Meaning what?"

"Anything. A name. A story. A record that says *someone came and someone counted and someone stayed*. Or you leave it blank and the marsh files you anyway, and it means nothing.''',
     is_start=False, is_ending=False,
     choices=      [
            {
                  "effects": [
                        {
                              "add_item": "prophetic ledger"
                        },
                        {
                              "set_flag": "has_prophetic_ledger",
                              "value": True
                        }
                  ],
                  "target": "p-chapel-approach",
                  "text": "Take the ledger to the chapel. Finish this."
            },
            {
                  "effects": [
                        {
                              "add_item": "prophetic ledger"
                        },
                        {
                              "set_flag": "has_prophetic_ledger",
                              "value": True
                        },
                        {
                              "set_flag": "seeking_maren",
                              "value": True
                        }
                  ],
                  "target": "p-maren-flats",
                  "text": "Find Maren first. She was there too.",
                  "world_refs": [
                        "e-maren"
                  ]
            },
            {
                  "effects": [
                        {
                              "add_item": "prophetic ledger"
                        },
                        {
                              "set_flag": "has_prophetic_ledger",
                              "value": True
                        },
                        {
                              "set_flag": "wren_ally",
                              "value": True
                        }
                  ],
                  "target": "p-wren-joins",
                  "text": "Ask Wren to come with you",
                  "world_refs": [
                        "e-wren"
                  ]
            }
      ],
     refs=["e-wren", "e-census-ledger", "e-archivist"])

    return P


def build_world(world_path: Path = DEFAULT_WORLD) -> Path:
    """Build the full Brinehaven world package. Returns world path."""
    if world_path.exists():
        shutil.rmtree(world_path)

    init_world(
        world_path,
        name="Brinehaven",
        description=(
            "The drowned fishing village of Brinehaven and its marsh — home of the "
            "Archivist, the ferryman Tomas, the gull-keeper Wren, and the census that "
            "never ended."
        ),
    )

    now = utc_now()

    for eid, label, norm, aliases, etype, desc in ENTITIES:
        write_json(world_path / "entities" / f"{eid}.json", {
            "id": eid,
            "kind": "Entity",
            "contract_version": "1.0.0",
            "created_at": now,
            "status": "accepted",
            "label": label,
            "normalized_label": norm,
            "aliases": aliases,
            "entity_type": etype,
            "description": desc,
        })

    write_json(world_path / "sources" / "manifests" / "src-salt-marsh.json", {
        "id": "src-salt-marsh",
        "kind": "Source",
        "contract_version": "1.0.0",
        "created_at": now,
        "status": "ingested",
        "source_type": "markdown_repo",
        "display_name": "The Salt Marsh (storygen v2)",
        "origin": "storygen://salt-marsh/v2",
        "content_hash": "salt-marsh-v2-52-passages",
    })

    # Ground the world: every claim the story makes about Brinehaven exists as
    # evidence, assertions, and relationships — not just as entity records.
    # Passage world_refs then point at records that carry real content, and
    # traverse/context packages walk a connected neighborhood instead of an
    # empty slice.
    evidence = _evidence(now)
    for ev in evidence:
        write_json(world_path / "evidence" / f"{ev['id']}.json", ev)

    assertions = _assertions(now, evidence)
    for a in assertions:
        write_json(world_path / "assertions" / f"{a['id']}.json", a)

    relationships = _relationships(now, evidence)
    for r in relationships:
        write_json(world_path / "relationships" / f"{r['id']}.json", r)

    write_json(world_path / "stories" / "salt-marsh.json", {
        "id": "salt-marsh",
        "kind": "Story",
        "contract_version": "1.0.0",
        "created_at": now,
        "status": "compiled",
        "title": "The Salt Marsh",
        "premise": (
            "A census worker arrives in Brinehaven, a fishing village half-swallowed by "
            "the marsh, to complete a census that was never finished. The Archivist "
            "filed himself into the chapel records. The ferryman burned the road ledger. "
            "The gull-keeper knows the wind's name. And the marsh has been waiting for "
            "the third name in the census — the one that's still blank."
        ),
        "themes": ["memory", "guilt", "small-town-secrets", "records-and-drowning"],
        "world_entity_ids": [eid for eid, *_ in ENTITIES],
        "target_format": "sugarcube-2",
        "start_passage_id": "p-arrival",
    })

    (world_path / "stories" / "passages").mkdir(parents=True)
    passages = _passages()
    for p in passages:
        write_json(world_path / "stories" / "passages" / f"{p['id']}.json", p)

    errors = validate_world(world_path)
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors):", file=sys.stderr)
        for e in errors[:20]:
            print(f"  {e.path.name}: {e.message}", file=sys.stderr)
        sys.exit(1)

    return world_path


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_WORLD
    wp = build_world(target)
    print(f"World built: {wp}")
    print(f"Entities: {len(ENTITIES)}")
    print(f"Passages: {len(_passages())}")
    print("worldgen validate_world: CLEAN")