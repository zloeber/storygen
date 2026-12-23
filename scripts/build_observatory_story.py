#!/usr/bin/env python3
"""Build The Last Observatory story — full passage set with branching.

Mirrors build_salt_marsh_v2.py: writes passages directly into a worldgen world
package (flat layout: stories/<story-id>.json + stories/passages/), then
compiles to Twee/HTML via storygen.

The story is the human interface to the G5 world. State flags mirror the
participant knowledge overlays: the player arrives knowing the public graph
(staff, places, the flood) and must discover the secret islands through
exploration — exactly like the free agent in the worldgen overlay.

Run: uv run python scripts/build_observatory_story.py [world-path]
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

# Resolve the worldgen source tree: env override, else the sibling checkout
# convention (<parent of storygen repo>/zachs-assistant/.metagit/worldgen/worldgen/src),
# else an installed worldgen package.
def _resolve_worldgen_src() -> Path | None:
    env = os.environ.get("WORLDGEN_SRC")
    if env:
        return Path(env)
    sibling = Path(__file__).resolve().parent.parent.parent / "zachs-assistant" / ".metagit" / "worldgen" / "worldgen" / "src"
    if sibling.is_dir():
        return sibling
    return None


_worldgen_src = _resolve_worldgen_src()
if _worldgen_src is not None and str(_worldgen_src) not in sys.path:
    sys.path.insert(0, str(_worldgen_src))

from worldgen.utils import write_json  # noqa: E402

STORY_ID = "last-observatory"
STORY_TITLE = "The Last Observatory"

PREMISE = (
    "You arrive at a mountaintop observatory the week after the valley flooded. "
    "The staff stayed. The director vanished. The mast still transmits. "
    "Four secrets are buried in the dome, the array, the tunnel, and the foundation."
)

# --- Passages ---------------------------------------------------------------
# Each: (id, title, body, is_start, is_ending, choices, world_refs, tags)
# choices: list of {text, target, effects?, world_refs?}

P = []


def p(pid, title, body, is_start=False, is_ending=False, choices=None, refs=None, tags=None):
    P.append({
        "id": pid, "kind": "Passage", "contract_version": "1.0.0",
        "status": "accepted", "story_id": STORY_ID, "title": title,
        "body_markdown": body, "is_start": is_start, "is_ending": is_ending,
        "choices": choices or [], "world_refs": refs or [], "tags": tags or [],
    })


# === ACT I: ARRIVAL ===

p("p-arrival", "Arrival at the Observatory",
  '''The road ends at a gate with no lock. Above it, the dome — a concrete eye that never closes, aimed at a sky the valley no longer has.

The flood took the village three weeks ago. It did not take the observatory. Whoever lives here kept the generators fed and the dome turning while the water rose around them.

Two people remain. A man in a maintenance coat, and a woman with a paper logbook like she's the last person who still writes things down.

The director is missing. Nobody will say when she vanished.''',
  is_start=True,
  choices=[
      {"text": "Talk to the man in the maintenance coat", "target": "p-ward",
       "effects": [{"set_flag": "met_ward", "value": True}], "world_refs": ["e-ward"]},
      {"text": "Talk to the woman with the logbook", "target": "p-petrova",
       "effects": [{"set_flag": "met_petrova", "value": True}], "world_refs": ["e-petrova"]},
      {"text": "Walk up to the dome first", "target": "p-crossroads",
       "effects": [{"set_flag": "went_dome_first", "value": True}], "world_refs": ["e-observatory"]},
  ],
  refs=["e-observatory", "e-ward", "e-petrova", "e-night-director"])

p("p-ward", "Ward",
  '''"Visitor." He doesn't stop coiling cable. "Power died the night of the flood. Dishes desynced. That's all it was. All it could be."

He says it like a mantra. Like if he says it enough times the dishes will believe it too.

His eyes keep drifting to the array field on the slope above. Three dishes are still tracking something. He doesn't look at which.''',
  choices=[
      {"text": "Ask what the dishes are tracking now", "target": "p-ward-tracking",
       "effects": [{"set_flag": "asked_tracking", "value": True}]},
      {"text": "Ask about the director", "target": "p-ward-director",
       "effects": [{"set_flag": "asked_director", "value": True}]},
      {"text": "Leave him to his cable", "target": "p-crossroads",
       "effects": [{"set_flag": "ward_done", "value": True}]},
  ],
  refs=["e-ward", "e-array-field"])

p("p-ward-tracking", "What the Dishes Track",
  '''"Whatever they were pointing at before the power died. They never lost lock. That's the part nobody believes."

He cuts the cable with a snap.

"Thirty-one hours before the flood, the director re-aimed seven dishes. Wrote the order on a whiteboard in the control room. I erased it. She wrote it again. I erased it again. By the third time I stopped erasing."

He looks at you. "She knew the water was coming. Everybody knew. She was the only one who did something about it."''',
  choices=[
      {"text": "Ask what she was doing — what the dishes were for", "target": "p-ward-purpose",
       "effects": [{"set_flag": "knows_aim", "value": True}]},
      {"text": "Ask where the whiteboard order went", "target": "p-ward-order",
       "effects": [{"set_flag": "knows_order", "value": True}]},
  ],
  refs=["e-array-field", "e-night-director", "e-the-signal"])

p("p-ward-purpose", "The Purpose",
  '''"She said the array would answer. Point it at what the mast was already talking to, and it would answer back. She believed something was out there listening."

He spits. "Forty years of pointing dishes at empty sky. One night she pointed them at something that answered, and everyone wants it to be a power outage."

The dome creaks above you. It is still turning. Toward the same patch of sky it has turned toward every night since the flood.''',
  choices=[
      {"text": "Go to the mast", "target": "p-mast",
       "effects": [{"set_flag": "knows_signal", "value": True}], "world_refs": ["e-radio-mast"]},
      {"text": "Go to the array field", "target": "p-array",
       "effects": [{"set_flag": "knows_aim", "value": True}], "world_refs": ["e-array-field"]},
  ],
  refs=["e-the-signal", "e-radio-mast", "e-array-field"])

p("p-ward-order", "The Order",
  '''"Petrova has a copy. She keeps everything — paper log, carbon copies, the director's grocery lists. She says paper doesn't desync."

He jerks his chin toward the keeper's quarters. "Her room's the second door. The one with the lock on the inside that nobody can explain."''',
  choices=[
      {"text": "Go see Petrova", "target": "p-petrova",
       "effects": [{"set_flag": "met_petrova", "value": True}], "world_refs": ["e-petrova"]},
      {"text": "Go to the array field", "target": "p-array",
       "effects": [{"set_flag": "knows_aim", "value": True}], "world_refs": ["e-array-field"]},
  ],
  refs=["e-petrova", "e-keepers-quarters"])

p("p-ward-director", "Ward on the Director",
  '''"Missing. That's the word everybody uses. She walked down to the valley the night of the flood and the water took the road back. Either she drowned or she decided never to come back. From where I stand, it's the same outcome."

He coils another loop of cable. Tight. Perfect.

"She stayed up here the whole night. Kept the dome turning. Said the water was not the point."''',
  choices=[
      {"text": "Ask what the point was", "target": "p-ward-purpose",
       "effects": [{"set_flag": "knows_aim", "value": True}]},
      {"text": "Leave him to his cable", "target": "p-crossroads",
       "effects": [{"set_flag": "ward_done", "value": True}]},
  ],
  refs=["e-night-director"])

p("p-petrova", "Petrova",
  '''She writes as you approach, not looking up. "You're the fourth visitor this month. The road's open again, so people remember the mountain exists."

The logbook is thick with entries. Dates, times, signal counts. And one entry, underlined twice:

*November 12: Director re-aimed dishes 7, 12, 19, 23, 31, 33, 37, 41. Hold until answered.*

"Three days before the water," she says. "Nobody aims a dead array at an empty sky."

Her room is the second door down the quarters' hall. The one with the lock on the inside that nobody can explain.''',
  choices=[
      {"text": "Ask what the array was aimed at", "target": "p-petrova-aim",
       "effects": [{"set_flag": "knows_aim", "value": True}]},
      {"text": "Ask about the director", "target": "p-petrova-director",
       "effects": [{"set_flag": "asked_director", "value": True}]},
      {"text": "Ask about the lock on her door", "target": "p-petrova-lock",
       "effects": [{"set_flag": "knows_lock", "value": True}]},
  ],
  refs=["e-petrova", "e-array-field", "e-night-director"])

p("p-petrova-aim", "The Aim",
  '''"At the source. The mast has been transmitting since October — unlicensed, unlogged, every night. Forty-one pulses, repeat. The director heard it and pointed the array at whatever the mast was talking to."

She taps the logbook. "Ward says power loss. Power loss doesn't re-aim seven dishes. Power loss doesn't make the dishes hold lock on something that isn't there anymore."

She looks at the dome. "Something is out there. It answered. And the director stayed to listen."''',
  choices=[
      {"text": "Go to the mast", "target": "p-mast",
       "effects": [{"set_flag": "knows_signal", "value": True}], "world_refs": ["e-radio-mast"]},
      {"text": "Go to the array field", "target": "p-array",
       "effects": [{"set_flag": "knows_aim", "value": True}], "world_refs": ["e-array-field"]},
  ],
  refs=["e-the-signal", "e-radio-mast"])

p("p-petrova-director", "The Director",
  '''"Ilse Marchetti. Forty years at this mountain. She built the array herself — well, she directed the build. Elias Voss poured the foundation. She was the one who understood what the dishes were for."

She writes something in the logbook. "She knew the flood was coming. The whole valley knew. She was the only one who treated it as a deadline instead of a disaster."

"Days ahead. She stayed. The rest of us went down to the village to wait it out. She said she had work to finish."''',
  choices=[
      {"text": "Ask what work", "target": "p-petrova-aim",
       "effects": [{"set_flag": "knows_aim", "value": True}]},
      {"text": "Ask about Elias Voss", "target": "p-petrova-voss",
       "effects": [{"set_flag": "knows_voss", "value": True}], "world_refs": ["e-first-keeper"]},
  ],
  refs=["e-night-director", "e-first-keeper"])

p("p-petrova-voss", "Elias Voss",
  '''"The first keeper. Built the observatory in 1986 — poured the foundation, wound the dome mechanism, and then died in the winter. Forty years ago."

She lowers her voice. "The foundation plaque says the dome turns because he wound it. That's poetry. The concrete is the fact. Voss is under that slab. The whole observatory is built over him."

"She said it was appropriate. The mountain keeper gets kept by the mountain."''',
  choices=[
      {"text": "Go inspect the foundation", "target": "p-foundation",
       "effects": [{"set_flag": "knows_voss", "value": True}], "world_refs": ["e-dome-foundation"]},
      {"text": "Go to the array field", "target": "p-array",
       "effects": [{"set_flag": "knows_aim", "value": True}], "world_refs": ["e-array-field"]},
  ],
  refs=["e-first-keeper", "e-dome-foundation"])

p("p-petrova-lock", "The Lock",
  '''"Halloran put it there. The surveyor. He was down here the week before the flood — theodolite, cache sites, the whole surveyor's kit."

She almost smiles. "Tom Halloran. Descended from the Voss line. He says the family kept things under concrete because concrete holds a load better. He built a cache under the dome apron and moved the data core into it before the water came."

"The data core. Thirty years of sky. It's still down there. Dry as a bone."''',
  choices=[
      {"text": "Ask about the tunnel cache", "target": "p-tunnel",
       "effects": [{"set_flag": "knows_cache", "value": True}], "world_refs": ["e-flood-tunnel", "e-tunnel-cache"]},
      {"text": "Go to the array field", "target": "p-array",
       "effects": [{"set_flag": "knows_aim", "value": True}], "world_refs": ["e-array-field"]},
  ],
  refs=["e-halloran", "e-data-core", "e-tunnel-cache"])

p("p-crossroads", "The Crossroads",
  '''The yard between the dome and the quarters. From here you can see everything: the array field climbing the north slope, the mast throwing its shadow across the apron, the tunnel mouth black at the base of the cliff, and the dome turning above it all.

The flood took the road. The observatory kept operating. The staff kept not talking about it.

What you do next is yours.''',
  choices=[
      {"text": "Climb to the array field", "target": "p-array", "world_refs": ["e-array-field"]},
      {"text": "Go to the radio mast", "target": "p-mast", "world_refs": ["e-radio-mast"]},
      {"text": "Enter the flood tunnel", "target": "p-tunnel", "world_refs": ["e-flood-tunnel"]},
      {"text": "Inspect the dome foundation", "target": "p-foundation", "world_refs": ["e-dome-foundation"]},
      {"text": "Search the keeper's quarters", "target": "p-quarters", "world_refs": ["e-keepers-quarters"]},
  ])

# === ACT II: EXPLORATION ===

p("p-array", "The Array Field",
  '''Forty-one dishes across the north slope, most of them dead. Seven are not.

They hold lock on a patch of sky above the eastern ridge. They have held lock every night since the flood, through power failures, through the water rising, through whatever the director did in her last night here.

Up close, the seven aligned dishes hum. Not electricity. Something else. A vibration in the concrete, in your teeth, in the space behind your eyes.

Ward's desync story dies here. Power loss doesn't make dishes hold lock.''',
  choices=[
      {"text": "Trace the hum — where is the array pointing?", "target": "p-array-trace",
       "effects": [{"set_flag": "traced_array", "value": True}]},
      {"text": "Go to the mast to compare", "target": "p-mast", "world_refs": ["e-radio-mast"]},
  ],
  refs=["e-array-field", "e-the-signal"])

p("p-array-trace", "The Trace",
  '''You walk the alignment line. The seven dishes point at a point in the sky that has no star, no satellite, no aircraft. It is a point that was not there in any catalogue before October.

The mast stands at the head of that line. The array is not pointing at the sky.

It is pointing at the mast's conversation.''',
  choices=[
      {"text": "Go to the mast", "target": "p-mast",
       "effects": [{"set_flag": "knows_signal", "value": True}], "world_refs": ["e-radio-mast"]},
      {"text": "Go back down and think", "target": "p-crossroads"},
  ],
  refs=["e-the-signal", "e-radio-mast"])

p("p-mast", "The Radio Mast",
  '''The transmitter hut is warm. It should not be — the grid is dead, the generators run the dome, not the mast.

The log inside is handwritten. Every night since the flood: timestamp, frequency, pulse count. Forty-one pulses. Repeat. Forty-one pulses. Repeat.

The frequency was dropped from the licensing register in October. Nobody has been listening since. Nobody has been answering.

Except the mast keeps talking. And the array keeps holding lock on whatever it's talking to.''',
  choices=[
      {"text": "Read the last entries", "target": "p-mast-entries",
       "effects": [{"set_flag": "read_mast_log", "value": True}]},
      {"text": "Take the log back to Petrova", "target": "p-petrova-log",
       "effects": [{"set_flag": "knows_signal", "value": True}], "world_refs": ["e-petrova"]},
  ],
  refs=["e-radio-mast", "e-the-signal"])

p("p-mast-entries", "The Last Entries",
  '''The final entries are in the director's hand. You recognize it from the whiteboard order Ward described — the same urgent slant.

*November 14, 03:12: Power loss. Dishes hold lock anyway. It is not us.*

*November 15, 02:40: It answered. Forty-one pulses, then a forty-second. It is counting.*

*November 16, 02:40: It is counting us. I am staying to listen. If you are reading this, the water came and the mountain kept us. Tell them it was worth it.*

The last entry is dated the night of the flood. The night she vanished.''',
  choices=[
      {"text": "Take the log to Petrova", "target": "p-petrova-log",
       "effects": [{"set_flag": "knows_signal", "value": True}], "world_refs": ["e-petrova"]},
      {"text": "Go to the tunnel — the cache Halloran built", "target": "p-tunnel",
       "effects": [{"set_flag": "knows_cache", "value": True}], "world_refs": ["e-flood-tunnel"]},
  ],
  refs=["e-night-director", "e-the-signal"])

p("p-petrova-log", "Petrova Reads the Log",
  '''She reads it standing, without moving her face. Then she writes one line in the logbook and closes it.

*November 17: It is counting us. I believe her.*

"She stayed because it answered. She knew the water was coming and she stayed to finish the conversation." She looks at you. "You've heard it now. Forty-one pulses, then a forty-second. It's counting people who listen."

"What are you going to do about it?"

The question hangs. The dome turns above you.''',
  choices=[
      {"text": "Ask her to teach you to listen", "target": "p-listen",
       "effects": [{"set_flag": "learns_listening", "value": True}]},
      {"text": "Ask about the foundation — Voss is under it", "target": "p-foundation",
       "world_refs": ["e-first-keeper", "e-dome-foundation"],
       "effects": [{"set_flag": "knows_voss", "value": True}]},
      {"text": "Ask about the data core instead", "target": "p-tunnel",
       "world_refs": ["e-flood-tunnel", "e-data-core"],
       "effects": [{"set_flag": "knows_cache", "value": True}]},
  ],
  refs=["e-petrova", "e-the-signal"])

p("p-listen", "Listening",
  '''She puts her hand flat on the transmitter hut's wall. "The mountain hums. Voss wound the dome to hear it. Ilse pointed the array to answer it. You can hear it too — put your hand on anything concrete and wait."

You do. The hum is real. It is not electricity and it is not tectonics. It is patient, and it is counting.

Forty-one. Pause. Forty-one. Pause.

Petrova watches you hear it. "Now you're one of the ones who stays," she says. "Or one of the ones who tells."''',
  choices=[
      {"text": "You are one of the ones who stays", "target": "p-ending-stay",
       "effects": [{"set_flag": "chose_stay", "value": True}]},
      {"text": "You are one of the ones who tells", "target": "p-ending-tell",
       "effects": [{"set_flag": "chose_tell", "value": True}]},
  ],
  refs=["e-first-keeper", "e-the-signal"])

p("p-tunnel", "The Flood Tunnel",
  '''The drainage adit runs from the valley floor to beneath the dome. It ran dry in October. It ran black in November.

The walls carry drag scratches at cart height, running inward. Two days of them, dated by silt lines. Somebody moved something heavy through here before the water came.

At the far end, under the dome apron: a survey cache. Concrete slab, steel door, Halloran's cache. Inside, dry as a bone: the data core. Thirty years of sky.

The observatory's archive. Moved off the mountain before the flood. By the surveyor. For the family that built the mountain.

If you have the brass key — number 41 — the maintenance hatch beside the cache leads to the windlass assembly. The mechanism that turns because Voss wound it.''',
  choices=[
      {"text": "Open the core and read the sky", "target": "p-core-read",
       "world_refs": ["e-data-core"],
       "effects": [{"set_flag": "read_core", "value": True}]},
      {"text": "Wind the dome mechanism with the brass key", "target": "p-windlass",
       "conditions": [{"flag": "has_key"}],
       "effects": [{"set_flag": "wound_mechanism", "value": True}]},
      {"text": "Leave it. Go to the mast.", "target": "p-mast", "world_refs": ["e-radio-mast"]},
  ],
  refs=["e-flood-tunnel", "e-tunnel-cache", "e-data-core", "e-halloran"])

p("p-core-read", "Thirty Years of Sky",
  '''The core boots from its own battery. The sky it holds is not the sky outside — it is the sky *before*. Forty years of observations, and in the last three years, something that was not in any catalogue.

A point of interference. Growing. The director's final observations, dated up to the night of the flood:

*It is not interference. It is a voice. It has been speaking since October. The array hears it. The mast answers it. I am staying to translate.*

The last file is a recording. Forty-one pulses. Then a forty-second.

It is counting.''',
  choices=[
      {"text": "Take the recording to Petrova", "target": "p-petrova-log",
       "world_refs": ["e-petrova", "e-the-signal"],
       "effects": [{"set_flag": "knows_signal", "value": True}]},
      {"text": "Go to the foundation — Voss is under it", "target": "p-foundation",
       "world_refs": ["e-first-keeper", "e-dome-foundation"],
       "effects": [{"set_flag": "knows_voss", "value": True}]},
  ],
  refs=["e-data-core", "e-the-signal"])

p("p-foundation", "The Dome Foundation",
  '''The slab is 1986 concrete, poured over a grave. The plaque is half-buried:

*ELIAS VOSS, FIRST KEEPER, 1911-1986. THE DOME TURNS BECAUSE HE WOUND IT.*

The dome mechanism is real — a windlass assembly older than the people who maintain it. It turns because something winds it. Nobody has wound it in forty years. It turns anyway.

Voss is under here. The observatory is built over him. The mountain keeper gets kept by the mountain.

The hum is strongest here. Through the concrete, through your bones. It is counting.''',
  choices=[
      {"text": "Add your name to the plaque's shadow — stay", "target": "p-ending-stay",
       "effects": [{"set_flag": "chose_stay", "value": True}]},
      {"text": "Go tell the valley what's up here", "target": "p-ending-tell",
       "effects": [{"set_flag": "chose_tell", "value": True}]},
  ],
  refs=["e-first-keeper", "e-dome-foundation", "e-observatory"])

p("p-quarters", "The Keeper's Quarters",
  '''Four rooms. Three beds made. One door bolted from the inside — Petrova's, the lock Halloran installed.

The director's room is the fourth. It is not bolted. It is *sealed* — tape around the door frame, her logbook on the desk, open to the last page.

*The water is not the point. The conversation is the point. I am staying to finish it.*

Under the logbook: a key. Small, brass, stamped with a number. 41.''',
  choices=[
      {"text": "Take the key", "target": "p-key",
       "effects": [{"set_flag": "has_key", "value": True}]},
      {"text": "Leave the room sealed", "target": "p-crossroads"},
  ],
  refs=["e-night-director", "e-keepers-quarters", "e-petrova"])

p("p-key", "The Key",
  '''Number 41. Forty-one pulses. Forty-one dishes. The number runs through everything on this mountain like a wire.

The key fits nothing in the quarters. It fits the maintenance hatch under the dome — the one that leads to the windlass assembly. The mechanism that turns because Voss wound it.

Nobody has wound it in forty years. It turns anyway.

Maybe it needs winding. Maybe that's the point.''',
  choices=[
      {"text": "Wind the mechanism", "target": "p-windlass",
       "effects": [{"set_flag": "wound_mechanism", "value": True}]},
      {"text": "Save it for later", "target": "p-crossroads"},
  ],
  refs=["e-first-keeper", "e-observatory"])

p("p-windlass", "The Windlass",
  '''The mechanism is a brass heart inside the dome's base. You wind it. It resists, then accepts. The dome turns a degree faster — or you feel like it does.

The hum changes. Forty-one pulses. Pause. Forty-one. Pause.

Then, for the first time since the flood: a forty-second pulse. A response to your winding.

The conversation continues. You are part of it now.''',
  choices=[
      {"text": "Stay and listen", "target": "p-ending-stay",
       "effects": [{"set_flag": "chose_stay", "value": True}]},
      {"text": "Go down and tell them", "target": "p-ending-tell",
       "effects": [{"set_flag": "chose_tell", "value": True}]},
  ],
  refs=["e-first-keeper", "e-the-signal", "e-observatory"])

# === ACT III: ENDINGS ===

p("p-ending-stay", "Ending: The One Who Stays",
  '''You stay.

The valley rebuilds below. The road gets repaired. Visitors come — the fourth this month, the ninth next month. You are the one who lets them up the mountain and says: the dome turns, the mast talks, the array listens.

Ward keeps the cables. Petrova keeps the log. You keep the conversation.

At night, when the counting starts, you put your hand on the concrete and listen. Forty-one. Pause. Forty-one.

It is counting the ones who stay.

**THE END — You are one of the ones who stays.**''',
  is_ending=True,
  refs=["e-observatory", "e-the-signal"],
  tags=["ending"])

p("p-ending-tell", "Ending: The One Who Tells",
  '''You go down.

The valley needs to know what's on the mountain: that the flood was not the end, that the director stayed to finish a conversation, that something is counting.

They don't believe you at first. Then Petrova's logbook goes public, and the recording from the data core, and the seven dishes that hold lock on a point that was not there in any catalogue.

The world comes up the mountain. The observatory becomes a place people pilgrimage to. Ward hates it. Petrova tolerates it. The dome keeps turning.

And every night, when the counting starts, you hear it from the valley floor. Forty-one. Pause. Forty-one.

It is counting the ones who tell.

**THE END — You are one of the ones who tells.**''',
  is_ending=True,
  refs=["e-observatory", "e-the-signal", "e-petrova"],
  tags=["ending"])


def build_story(world_path: Path) -> Path:
    """Write the story + all passages into a worldgen world package (flat layout)."""
    story_dir = world_path / "stories"
    story_dir.mkdir(parents=True, exist_ok=True)
    passages_dir = story_dir / "passages"
    if passages_dir.exists():
        shutil.rmtree(passages_dir)
    passages_dir.mkdir()

    write_json(story_dir / f"{STORY_ID}.json", {
        "id": STORY_ID, "kind": "Story", "contract_version": "1.0.0",
        "created_at": "2026-12-20T00:00:00Z", "status": "accepted",
        "title": STORY_TITLE, "premise": PREMISE,
        "themes": ["asymmetric knowledge", "investigation", "buried things", "listening"],
        "world_entity_ids": [
            "e-observatory", "e-array-field", "e-flood-tunnel", "e-radio-mast",
            "e-keepers-quarters", "e-night-director", "e-ward", "e-petrova",
            "e-halloran", "e-the-flood", "e-data-core", "e-tunnel-cache",
            "e-first-keeper", "e-dome-foundation", "e-the-signal",
        ],
        "start_passage_id": "p-arrival",
        "target_format": "sugarcube-2",
    })

    for passage in P:
        write_json(passages_dir / f"{passage['id']}.json", passage)

    return story_dir / f"{STORY_ID}.json"


def compile_story(world_path: Path, tweego: str = "tweego") -> Path:
    """Compile to Twee/HTML via storygen."""
    storygen_src = Path(os.environ.get("STORYGEN_SRC") or Path(__file__).resolve().parent.parent / "src")
    if str(storygen_src) not in sys.path:
        sys.path.insert(0, str(storygen_src))
    from storygen.compile import compile_html

    return compile_html(world_path, STORY_ID, tweego_path=tweego)


if __name__ == "__main__":
    world = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/observatory-world")
    if not (world / "world.json").exists():
        print(f"World not found at {world}; run build_observatory_world.py first.", file=sys.stderr)
        sys.exit(1)
    story_path = build_story(world)
    print(f"Story written: {story_path} ({len(P)} passages)")
    html = compile_story(world)
    print(f"Compiled: {html}")