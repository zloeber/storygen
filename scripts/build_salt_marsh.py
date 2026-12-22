#!/usr/bin/env python3
"""Build The Salt Marsh story — full passage set with branching."""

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

# === PASSAGES ===

# Start
run("add-passage", WORLD, STORY,
    "--passage-id", "p-arrival",
    "--title", "Arrival at Brinehaven",
    "--body", """The ferry cuts through grey water for twenty minutes without anyone speaking. When the hull touches the shingle, the ferryman finally looks at you.

" Census," he says. It's not a question.

Three winters ago the road to Brinehaven burned. The church too, they say, though the steeple still stands like a broken finger pointing at the sky. Everyone left. Everyone except the ones who stayed.

You have a ledger, a list of names, and the distinct feeling that you were not expected.""",
    "--is-start",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-maren,e-archivist",
    "--choices", json.dumps([
        {"text": "Ask the ferryman about the fire", "target": "p-fire-question",
         "effects": [{"set_flag": "asked_about_fire", "value": True}],
         "world_refs": ["e-keeper-tomas"]},
        {"text": "Say nothing and walk to the chapel", "target": "p-chapel-approach",
         "effects": [{"set_flag": "went_straight_chapel", "value": True}]},
        {"text": "Ask where the other holdouts live", "target": "p-holdouts",
         "effects": [{"set_flag": "asked_holdouts", "value": True}]}
    ]))

# The fire question
run("add-passage", WORLD, STORY,
    "--passage-id", "p-fire-question",
    "--title", "The Ferryman's Account",
    "--body", """He poles the ferry away from the shore without getting off.

"Wind took the road. Wind took the chapel. Wind took the Archivist's house too, though he'd already gone into the ground by then."

He spat the last word.

"You want to know who struck the match. Everyone wants to know who struck the match. The ones who stayed think it was Maren. The ones who left think it was Tomas. Neither of them will tell you why they think it."

The ferry noses against the shingle again. "Get off my boat.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-maren,e-fire-event",
    "--choices", json.dumps([
        {"text": "Press him: what did Maren do?", "target": "p-maren-accusation",
         "effects": [{"set_flag": "pressed_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Press him: what happened to the Archivist?", "target": "p-archivist-secret",
         "effects": [{"set_flag": "asked_archivist", "value": True}],
         "world_refs": ["e-archivist"]},
        {"text": "Let it go and head inland", "target": "p-marsh-crossing",
         "effects": [{"set_flag": "let_fire_go", "value": True}]}
    ]))

# Maren accusation
run("add-passage", WORLD, STORY,
    "--passage-id", "p-maren-accusation",
    "--title", "What Maren Did",
    "--body", """Maren Voss. She was the Archivist's apprentice before he died — before he *died*, the ferryman corrects himself, though no one saw a body.

"She used to row out to the flats at low tide. Collects things. Bottles, wood, papers that float free from the sunken houses. The night the road burned, she was out there. Comes back with her boat full of soaked paper and burns it on the beach before the fire brigade even smells smoke."

He finally meets your eyes.

"Your ledger wants names. Mine wants the truth. You're not going to get both on this boat.""",
    "--status", "accepted",
    "--world-refs", "e-maren,e-fire-event",
    "--choices", json.dumps([
        {"text": "Find Maren on the flats", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}, {"add_item": "ferryman's warning"}],
         "world_refs": ["e-maren"]},
        {"text": "Ask about the Archivist instead", "target": "p-archivist-secret",
         "effects": [{"set_flag": "asked_archivist", "value": True}],
         "world_refs": ["e-archivist"]},
        {"text": "Head to the chapel — the burned road leads there anyway", "target": "p-chapel-approach",
         "effects": [{"set_flag": "has_ferryman_lead", "value": True}]}
    ]))

# Archivist secret
run("add-passage", WORLD, STORY,
    "--passage-id", "p-archivist-secret",
    "--title", "The Archivist Who Didn't Die",
    "--body", """The ferryman's voice drops. Even the gulls seem quieter.

"Ezra Marsh. He kept the parish records going back two hundred years. Births, deaths, fires, tides. When the evacuations started he refused to leave. Said the records stayed with the land."

A pause.

"Then one night the chapel burns and Ezra burns with it. Or so they say. Maren says she saw his light on the flats three nights *after* the fire. Walking on water. Carrying a book that didn't burn."

He poles harder. "I'm saying nothing more. The tide's turning and I've said enough.""",
    "--status", "accepted",
    "--world-refs", "e-archivist,e-fire-event",
    "--choices", json.dumps([
        {"text": "Look for Maren's light on the flats", "target": "p-maren-flats",
         "effects": [{"set_flag": "saw_archivist_light", "value": True}],
         "world_refs": ["e-maren", "e-archivist"]},
        {"text": "Break into the chapel records room", "target": "p-chapel-records",
         "effects": [{"set_flag": "seeking_records", "value": True}, {"add_item": "rusty key"}],
         "world_refs": ["e-archivist"]},
        {"text": "Cross the marsh alone at dusk", "target": "p-marsh-crossing",
         "effects": [{"set_flag": "went_marsh_alone", "value": True}]}
    ]))

# Chapel approach
run("add-passage", WORLD, STORY,
    "--passage-id", "p-chapel-approach",
    "--title", "The Drowned Chapel",
    "--body", """The chapel sits in a hollow where fresh water pools and drains with the tide. Salt crusts everything white. The door is swollen shut, the lock long since rusted open — it's the wood that holds, drunk on three years of brine.

Through a broken window you can see pews fused together by water and time. And on the altar, something that shouldn't be there: a ledger. Open. Its pages turning in a wind you cannot feel.

The tide is coming in. You have maybe an hour before the hollow floods.""",
    "--status", "accepted",
    "--world-refs", "e-drowned-chapel",
    "--choices", json.dumps([
        {"text": "Force the door with the ferryman's pole", "target": "p-chapel-forced",
         "effects": [{"set_flag": "forced_chapel", "value": True}, {"add_item": "chapel key"}]},
        {"text": "Read the ledger through the window first", "target": "p-window-ledger",
         "effects": [{"set_flag": "read_window_ledger", "value": True}]},
        {"text": "Circle around to the records room", "target": "p-chapel-records",
         "effects": [{"set_flag": "seeking_records", "value": True}]}
    ]))

# Window ledger
run("add-passage", WORLD, STORY,
    "--passage-id", "p-window-ledger",
    "--title", "The Ledger on the Altar",
    "--body", """You press your face to the glass. The ledger's pages are turning slowly, though there's no breath enough in this room to move them.

The entries are in a hand you recognize. It's *your* handwriting.

Not the same hand exactly — older, shakier, the loops tighter. But unmistakably yours. The dates are three winters forward. The final entry reads:

*"Census complete. Brinehaven: 3 souls remaining. One will not be counted."*

The tide licks at your boots. The pages keep turning.""",
    "--status", "accepted",
    "--world-refs", "e-drowned-chapel,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Break in and take the ledger", "target": "p-chapel-forced",
         "effects": [{"set_flag": "has_prophetic_ledger", "value": True}, {"add_item": "prophetic ledger"}]},
        {"text": "Find Maren — she knows what this means", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}, {"set_flag": "has_prophetic_ledger", "value": True}]},
        {"text": "Leave now, before the tide takes what's left", "target": "p-leave-early",
         "effects": [{"set_flag": "left_early", "value": True}]}
    ]))

# Chapel forced open
run("add-passage", WORLD, STORY,
    "--passage-id", "p-chapel-forced",
    "--title", "Inside the Drowned Chapel",
    "--body", """The door gives with a sound like a ribcage cracking. Inside, the air is cold and moving though there are no windows open. The pews are furred with salt. The ledger on the altar is exactly where the ferryman said it would be — like he'd been here, like he'd placed it.

The pages have stopped turning. The entry under your finger reads:

*"The Archivist does not die. The Archivist is filed."*

Below it, in different ink: *"Three souls remain. The census-taker counts them. The census-taker is counted."*

The water is at your ankles now. Rising.""",
    "--status", "accepted",
    "--world-refs", "e-drowned-chapel,e-archivist,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Take the ledger and run for the ferry", "target": "p-ferry-return",
         "effects": [{"add_item": "prophetic ledger"}, {"set_flag": "has_prophetic_ledger", "value": True}]},
        {"text": "Search the records room behind the altar", "target": "p-chapel-records",
         "effects": [{"set_flag": "seeking_records", "value": True}]},
        {"text": "Wait. Watch. See who else comes.", "target": "p-watch-night",
         "effects": [{"set_flag": "watched_night", "value": True}]}
    ]))

# Chapel records
run("add-passage", WORLD, STORY,
    "--passage-id", "p-chapel-records",
    "--title", "The Records Room",
    "--body", """Behind the altar, a door you almost missed — salt-crusted, swollen, but not shut. Not yet.

The records room is dry. Impossibly dry, in a chapel this deep in the tidal zone. Shelves to the ceiling, and every volume is accounted for: births, deaths, fires, tides. Two hundred years of Brinehaven in perfect order.

Except one shelf. One gap. And on the floor below it, a single book lying open, its pages covered in a hand that hovers between your own and something older.

The entry is dated tomorrow.

*"Brinehaven census, final: the one who counts is counted. The one who files is filed. The marsh keeps what the marsh is given."*

From the front of the chapel, the sound of oars.""",
    "--status", "accepted",
    "--world-refs", "e-archivist,e-census-ledger,e-drowned-chapel",
    "--choices", json.dumps([
        {"text": "Take the book and meet whoever's arriving", "target": "p-meet-maren",
         "effects": [{"add_item": "archivist's book"}, {"set_flag": "has_archivist_book", "value": True}]},
        {"text": "Hide. See who comes in the dark.", "target": "p-watch-night",
         "effects": [{"set_flag": "watched_night", "value": True}]},
        {"text": "Fill in the blank entry yourself — finish the census", "target": "p-end-filing",
         "conditions": [{"flag": "has_archivist_book", "op": "is_true"}],
         "effects": [{"set_flag": "completed_census", "value": True}]}
    ]))

# Maren on the flats
run("add-passage", WORLD, STORY,
    "--passage-id", "p-maren-flats",
    "--title", "Maren on the Flats",
    "--body", """She's out there when the tide is lowest, knee-deep in grey water, pulling something from the mud. A door. An old door, from a house that isn't here anymore.

She doesn't look surprised to see you. "Census-taker. Tomas send you?"

She sizes your ledger, your boots, the way you hold yourself. "You want the truth about the fire. Everyone does. The truth is the fire didn't start anything. The fire *ended* something. Ezra marshalled every record in Brinehaven into that chapel the night the road burned. Every birth, every death, every sin. Two hundred years in one building."

She hefts the door onto her shoulder. "Then he filed himself. And the marsh has been keeping him ever since."

"Your ledger wants three names. I'll give you four. But you won't like the fourth.""",
    "--status", "accepted",
    "--world-refs", "e-maren,e-archivist,e-fire-event",
    "--choices", json.dumps([
        {"text": "Give me the four names", "target": "p-four-names",
         "effects": [{"set_flag": "maren_ally", "value": True}, {"set_rel": {"character": "maren", "trait": "trust", "delta": 2}}],
         "world_refs": ["e-maren", "e-archivist"]},
        {"text": "What do you mean, filed?", "target": "p-filed-explained",
         "effects": [{"set_flag": "asked_filed", "value": True}],
         "world_refs": ["e-archivist"]},
        {"text": "Come with me to finish the census", "target": "p-maren-joins",
         "effects": [{"set_flag": "maren_ally", "value": True}, {"set_rel": {"character": "maren", "trait": "trust", "delta": 1}}],
         "world_refs": ["e-maren"]}
    ]))

# Four names
run("add-passage", WORLD, STORY,
    "--passage-id", "p-four-names",
    "--title", "Four Names",
    "--body", """Maren writes in the mud with a stick, then wipes it away. You commit them to memory:

**Tomas Kelter.** Ferryman. Kept the crossing free for thirty years. Burned the road ledger the night the fire started because the road ledger said the marsh was reclaiming land, and Tomas wouldn't accept that Brinehaven was drowning on paper before it drowned in fact.

**Ezra Marsh.** The Archivist. Filed himself into the chapel records the night of the fire. Not dead — filed. The marsh keeps what the marsh is given, and Ezra gave it everything.

**You.** The census-taker. The prophecy in the chapel ledger says you count the remaining souls. But the prophecy was written in your handwriting, three years from now. Which means you came here before you arrived. Which means the marsh already has your entry.

**The fourth name.** Maren won't say it. Points instead to the chapel steeple, broken against the sky. "Ask the wind," she says. "The wind did the rest.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-archivist,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Go to the chapel and confront the fourth name", "target": "p-chapel-approach",
         "effects": [{"set_flag": "knows_fourth_name", "value": True}]},
        {"text": "Ask Maren what the wind knows", "target": "p-wind-secret",
         "effects": [{"set_flag": "asked_wind", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Complete the census now — count yourself first", "target": "p-end-filing",
         "conditions": [{"flag": "maren_ally", "op": "is_true"}],
         "effects": [{"set_flag": "completed_census", "value": True}]}
    ]))

# Filed explained
run("add-passage", WORLD, STORY,
    "--passage-id", "p-filed-explained",
    "--title", "What It Means to Be Filed",
    "--body", """"Filed." Maren spits into the mud. "Ezra believed records were more real than people. A birth certificate is more real than the baby. A death certificate is more real than the corpse. So when the evacuation orders came, Ezra didn't flee. He *filed* himself. Went into the records like a book goes onto a shelf."

She kicks at something half-buried in the mud — a book spine, gold-lettered, unreadable.

"The marsh doesn't drown things, census-taker. It *files* them. Every house that slides into the mud, every record that soaked through, every person who stays past the tide — the marsh keeps them. Organized. Indexed. Eternal."

Her eyes go to your ledger. "Your book wants names. The marsh wants a new volume.""",
    "--status", "accepted",
    "--world-refs", "e-archivist,e-maren",
    "--choices", json.dumps([
        {"text": "Then let's give the marsh what it wants", "target": "p-end-filing",
         "effects": [{"set_flag": "accepted_filing", "value": True}]},
        {"text": "Find Ezra. Still. Somewhere in the records.", "target": "p-find-ezra",
         "effects": [{"set_flag": "seeking_ezra", "value": True}],
         "world_refs": ["e-archivist"]},
        {"text": "Count the living and leave. Three names. Done.", "target": "p-end-counting",
         "effects": [{"set_flag": "counted_living", "value": True}]}
    ]))

# Wind secret
run("add-passage", WORLD, STORY,
    "--passage-id", "p-wind-secret",
    "--title", "What the Wind Knows",
    "--body", """Maren looks at the steeple for a long time.

"The fourth name is the wind because the wind is the only honest thing in Brinehaven. It took the road. It took the chapel roof. It will take the steeple eventually. It doesn't preserve anything, doesn't file anything, doesn't pretend records are more real than the things they record."

She looks at you. "Except the wind remembers. Every gust that burned that road carries the smell of the fire. Every tide that washes these flats carries the taste of the drowned houses. The wind is the marsh's memory. And the marsh's memory says:"

She writes one word in the mud. You read it. You will never forget it.

*Your name.*

"Not because you're special," Maren says. "Because you came. And the marsh files what it's given.""",
    "--status", "accepted",
    "--world-refs", "e-maren,e-wind-entity",
    "--choices", json.dumps([
        {"text": "Accept it. Complete the census and be filed.", "target": "p-end-filing",
         "effects": [{"set_flag": "accepted_filing", "value": True}]},
        {"text": "Refuse. Count the three and row away.", "target": "p-end-counting",
         "effects": [{"set_flag": "refused_filing", "value": True}]},
        {"text": "Find Ezra first. Make him unfile himself.", "target": "p-find-ezra",
         "effects": [{"set_flag": "seeking_ezra", "value": True}],
         "world_refs": ["e-archivist"]}
    ]))

# Find Ezra
run("add-passage", WORLD, STORY,
    "--passage-id", "p-find-ezra",
    "--title", "Finding Ezra",
    "--body", """The records room at low tide. Maren knows the way — she've been coming here for three years, pulling doors and windows and the occasional personal belonging from the mud.

The gap on the shelf is exactly the size of a man curled around a book.

Ezra Marsh is not dead. Ezra Marsh is not alive. Ezra Marsh is *filed* — pressed between the pages of the chapel's final volume, his consciousness spread thin across two hundred years of records like flowers in a herbarium. His mouth is open. His eyes are open. His hand is on a page that is still being written.

He sees you. He always saw you. The entry in your handwriting, three winters forward — that was him. Writing himself forward. Writing you in.

" Census-taker," he says, in a voice like paper tearing. "Finish what you started. Count me. File me. Or burn it all and let the wind have its say. But decide. The tide is waiting.""",
    "--status", "accepted",
    "--world-refs", "e-archivist,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Count Ezra. Complete the census. Be filed.", "target": "p-end-filing",
         "effects": [{"set_flag": "filed_ezra", "value": True}, {"set_flag": "completed_census", "value": True}]},
        {"text": "Burn the records. Set Ezra free. Let the wind take it.", "target": "p-end-burning",
         "effects": [{"set_flag": "burned_records", "value": True}, {"set_rel": {"character": "ezra", "trait": "freedom", "delta": 3}}]},
        {"text": "Take Ezra's book and leave. Count the living. Forget the dead.", "target": "p-end-counting",
         "effects": [{"add_item": "ezra's book"}, {"set_flag": "took_book_left", "value": True}]}
    ]))

# Marsh crossing
run("add-passage", WORLD, STORY,
    "--passage-id", "p-marsh-crossing",
    "--title", "The Marsh Crossing",
    "--body", """The marsh at dusk is not water and not land. It is the third thing — something that has never learned to be one or the other. You walk a path the herons made, or maybe the path made you.

Halfway across, you see them: the sunken houses. Roofless, skeletal, standing in the mud like the ribs of something enormous and dead. And among them, a light. Steady. Walking.

You follow it. It doesn't hurry. You match its pace without deciding to.

The light stops at what used to be the chapel. The door is open. The light goes in.

You follow.""",
    "--status", "accepted",
    "--world-refs", "e-drowned-chapel,e-archivist",
    "--choices", json.dumps([
        {"text": "Enter the chapel", "target": "p-chapel-forced",
         "effects": [{"set_flag": "followed_light", "value": True}]},
        {"text": "Call out into the dark", "target": "p-call-echo",
         "effects": [{"set_flag": "called_out", "value": True}]},
        {"text": "Turn back. Some doors stay shut for a reason.", "target": "p-leave-early",
         "effects": [{"set_flag": "turned_back", "value": True}]}
    ]))

# Watch night
run("add-passage", WORLD, STORY,
    "--passage-id", "p-watch-night",
    "--title", "The Night Watch",
    "--body", """You wait in the records room as the tide rises and falls. Midnight. One. Two.

At three, the door opens. Maren, carrying a lantern and a bundle of papers that smell of salt and smoke. She sees you and doesn't stop.

"You're in the book," she says, without asking. "Ezra wrote you in. Three winters ago he filed himself and the marsh gave him a prophecy in exchange. Your handwriting. Your name. Your census."

She spreads the papers on the floor — charts, tide tables, a map of Brinehaven that shows houses that sank years ago. "The marsh is taking the steeple next. Then the chapel. Then it takes you, because the marsh files what it's given, and the marsh has been given a census-taker."

"Your move, census-taker. File yourself, burn it all, or count the living and get off my marsh.""",
    "--status", "accepted",
    "--world-refs", "e-maren,e-archivist,e-census-ledger",
    "--choices", json.dumps([
        {"text": "File yourself. Complete the census. Join Ezra.", "target": "p-end-filing",
         "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}]},
        {"text": "Burn the records with Maren. Free Ezra. Let the wind have Brinehaven.", "target": "p-end-burning",
         "effects": [{"set_flag": "burned_records", "value": True}, {"set_rel": {"character": "maren", "trait": "trust", "delta": 3}}]},
        {"text": "Count Tomas and Maren and leave. Two names. The steeple is the third.", "target": "p-end-counting",
         "effects": [{"set_flag": "counted_living", "value": True}, {"set_rel": {"character": "maren", "trait": "trust", "delta": 1}}]}
    ]))

# Meet Maren (from records room)
run("add-passage", WORLD, STORY,
    "--passage-id", "p-meet-maren",
    "--title", "Maren in the Dark",
    "--body", """She enters with a lantern held low, a bundle of soaked papers under one arm. Sees you sitting among Ezra's shelves. Doesn't flinch.

"You found his book," she says. "Most people don't. Most people never find the part where Ezra filed himself."

She sets the papers down. Charts. Tide tables. A map showing Brinehaven as it was and as it's becoming.

"The steeple falls tomorrow night. Then the chapel. Then the marsh takes what's left, including you — because Ezra wrote you into the records three years before you arrived. Your census. Your name. Your entry."

She looks at you steady. "So. What's your move, census-taker?""",
    "--status", "accepted",
    "--world-refs", "e-maren,e-archivist",
    "--choices", json.dumps([
        {"text": "I file myself. Complete the census. The marsh gets its volume.", "target": "p-end-filing",
         "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}]},
        {"text": "We burn it. All of it. Ezra, the records, the prophecy. Wind takes Brinehaven.", "target": "p-end-burning",
         "effects": [{"set_flag": "burned_records", "value": True}, {"set_rel": {"character": "maren", "trait": "trust", "delta": 2}}]},
        {"text": "I count the living — Tomas, you, and the steeple — and leave before dawn.", "target": "p-end-counting",
         "effects": [{"set_flag": "counted_living", "value": True}]}
    ]))

# Leave early
run("add-passage", WORLD, STORY,
    "--passage-id", "p-leave-early",
    "--title", "Before the Tide",
    "--body", """You wade back through the flood water, ledger held above your head. The chapel behind you fills with grey brine, patient as only water can be.

The ferryman is waiting. Says nothing. Poles you to the far shore.

As the ferry moves, you look back. The steeple is leaning. The chapel is half-drowned. And in the window, a light that wasn't there before — steady, patient, watching.

Your ledger has three names. Tomas Kelter. Maren Voss. And the third is blank. You could fill it. You could write *the wind* or *the marsh* or *the one who files*. Or you could leave it blank and let Brinehaven keep its third secret.

The ferry reaches the far shore. The census is technically complete.

Technically.""",
    "--status", "accepted",
    "--is-ending",
    "--world-refs", "e-keeper-tomas,e-census-ledger",
    "--choices", json.dumps([
        {"text": "The End", "target": "p-end", "effects": []}
    ]))

# Ferry return
run("add-passage", WORLD, STORY,
    "--passage-id", "p-ferry-return",
    "--title", "Return on the Flood",
    "--body", """You run. The water is waist-deep and cold and full of things that used to be floors and walls and ceilings. The ferryman is there, pole ready, expression somewhere between pity and amusement.

"Still counting?" he asks as you haul yourself into the boat.

You hold up the ledger. The prophetic one. The pages have stopped turning. The final entry is in your handwriting:

*"Brinehaven census, final count: three souls. Two remaining. One filed."*

The ferryman looks at the ledger. Looks at you. "Third name," he says. "You going to fill it or leave it blank?"

The marsh watches from the reeds. Patient.Indexed. Waiting.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Fill it: the third name is yours, census-taker", "target": "p-end-filing",
         "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}]},
        {"text": "Leave it blank. Some records stay open.", "target": "p-end-blank",
         "effects": [{"set_flag": "left_blank", "value": True}]},
        {"text": "Fill it: the third name is the wind", "target": "p-end-wind",
         "effects": [{"set_flag": "named_wind", "value": True}]}
    ]))

# Call echo
run("add-passage", WORLD, STORY,
    "--passage-id", "p-call-echo",
    "--title", "The Echo",
    "--body", """Your voice goes out across the flats and comes back changed. Not an echo — an answer. In your own voice, but older, wearier:

*"Census-taker. You came. You always came. The marsh gave you a path and you walked it. Now finish it. Count me. File me. Or burn it all and let the wind decide what Brinehaven becomes."*

The voice fades. The light in the chapel window dims. Then brightens. Then dims again, like a heartbeat.

The tide is at your knees. The door is open. The records room waits.""",
    "--status", "accepted",
    "--world-refs", "e-archivist",
    "--choices", json.dumps([
        {"text": "Enter. Find Ezra. Finish the census.", "target": "p-find-ezra",
         "effects": [{"set_flag": "heard_echo", "value": True}]},
        {"text": "Burn it tonight. Every page. Let the wind have Brinehaven.", "target": "p-end-burning",
         "effects": [{"set_flag": "burned_records", "value": True}]},
        {"text": "Leave. Count the living. Forget the filed.", "target": "p-end-counting",
         "effects": [{"set_flag": "counted_living", "value": True}]}
    ]))

# Holdouts
run("add-passage", WORLD, STORY,
    "--passage-id", "p-holdouts",
    "--title", "The Holdouts",
    "--body", """"Holdouts?" The ferryman actually laughs, which on this boat seems like a rare event. "Three, same as your ledger wants. Tomas Kelter, me — I'm the ferryman, I stay. Maren Voss, she stays because the mud calls her. And Ezra Marsh."

He pauses.

"Ezra Marsh stayed so long he became part of the staying. The chapel records say he filed himself the night of the fire. Maren says she saw his light on the flats after. The marsh says nothing — the marsh just keeps."

He poles toward the shore. "Your ledger wants three names. Brinehaven has three souls. Whether the third one is alive is a question the marsh answers in its own time.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-maren,e-archivist",
    "--choices", json.dumps([
        {"text": "Ask about the fire", "target": "p-fire-question",
         "effects": [{"set_flag": "asked_about_fire", "value": True}]},
        {"text": "Find Maren on the flats", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Go to the chapel", "target": "p-chapel-approach",
         "effects": [{"set_flag": "went_straight_chapel", "value": True}]}
    ]))

# === ENDINGS ===

run("add-passage", WORLD, STORY,
    "--passage-id", "p-end-filing",
    "--title", "Ending: The Filed",
    "--body", """You write your name in the ledger. Ezra's book opens to a blank page and waits. Maren watches. The marsh waits. Tomas waits from his boat, because Tomas always waits.

You write: *"Brinehaven census, final. Three souls remaining: Tomas Kelter, ferryman. Maren Voss, keeper of the flats. And the census-taker, who came when called and was counted."*

Ezra's book accepts the entry. The pages turn. The shelves sigh. And somewhere between the records and the marsh, between the filed and the filed-into, you feel yourself spread thin — like ink on paper, like salt in water, like a voice caught in a gust that will carry your words for two hundred years.

The marsh keeps what the marsh is given.

And the marsh has been given a new volume.

**THE FILED**
*You are indexed. You are eternal. You are Brinehaven.*""",
    "--status", "accepted",
    "--is-ending",
    "--world-refs", "e-archivist,e-census-ledger,e-maren,e-keeper-tomas",
    "--choices", json.dumps([{"text": "The End", "target": "p-end", "effects": []}]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-end-burning",
    "--title", "Ending: The Burning",
    "--body", """The records burn hot — two hundred years of births and deaths and tides and sins, all going up in one green-white flame that lights the chapel from inside like a cathedral of fire. Ezra screams or laughs or both, his voice tearing like paper, his form unspooling from the shelves like smoke from a book.

Maren douses the flame with marsh water when the steeple starts to glow. The fire dies to embers. Ezra is gone — not filed, not dead, just *gone*, scattered like sparks, carried out on the wind that took the road that started everything.

The steeple falls at dawn. The chapel follows by noon. By evening the marsh has what it wants: space for a new volume, a new house, a new entry in the endless ledger of what the marsh keeps.

But not Ezra. Ezra went out sideways. Out the window, out the door, out on the wind that remembers everything and preserves nothing.

You stand in the ashes with your ledger. Three names. None of them Ezra.

**THE BURNING**
*The wind took Brinehaven. The marsh got a blank page. And Ezra Marsh went out like he lived: unfiled, unkept, and free.*""",
    "--status", "accepted",
    "--is-ending",
    "--world-refs", "e-archivist,e-maren,e-fire-event",
    "--choices", json.dumps([{"text": "The End", "target": "p-end", "effects": []}]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-end-counting",
    "--title", "Ending: The Counting",
    "--body", """You count them. Tomas Kelter, ferryman, sixty-three, still rowing. Maren Voss, keeper of the flats, age unknown, still pulling doors from the mud. And the third — the third you leave blank, because the third is the steeple, and the steeple is leaning, and by morning the marsh will have its third name without you writing it.

You row away with two names and a blank space. The ferryman doesn't ask about the third. Maren doesn't either. The marsh watches you go with the patience of something that has all the time in the world and knows it will get what it's owed.

Your ledger says: *Brinehaven census. Two counted. One pending.*

Pending. Not missing. Not forgotten. Pending.

Because you'll be back. Everyone who comes to Brinehaven comes back. The marsh files what it's given, and the marsh has been given a census-taker who left the book open.

**THE COUNTING**
*Two names and a blank space. The marsh waits. The census-taker returns. The cycle continues.*""",
    "--status", "accepted",
    "--is-ending",
    "--world-refs", "e-keeper-tomas,e-maren,e-census-ledger",
    "--choices", json.dumps([{"text": "The End", "target": "p-end", "effects": []}]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-end-blank",
    "--title", "Ending: The Blank Entry",
    "--body", """You leave the third name blank. The ferryman takes the ledger, looks at it, looks at you, and nods once — the smallest acknowledgement, the kind given between people who understand that some records are more honest left open.

The ferry crosses. The marsh shrinks in the rearview. The steeple is still standing, still leaning, still pointing at a sky that doesn't answer.

Your census says: *Brinehaven. Three souls. Two named. One unnamed.*

The unnamed one is the most honest entry in the book. Because the truth is, some people don't get filed. Some people don't get counted. Some people just *are* — standing in the mud, watching the tide, waiting for the next census-taker to arrive and wonder about the blank space.

The blank space wonders back.

**THE BLANK ENTRY**
*Some records stay open. Some names stay unnamed. The marsh keeps its secrets, and the census-taker keeps the question.*""",
    "--status", "accepted",
    "--is-ending",
    "--world-refs", "e-census-ledger",
    "--choices", json.dumps([{"text": "The End", "target": "p-end", "effects": []}]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-end-wind",
    "--title", "Ending: The Wind's Name",
    "--body", """You write it in the ledger: *the wind*. Not a person. Not a soul. The wind. The only honest thing in Brinehaven, the only thing that took without preserving, burned without archiving, and remembered without filing.

The ferryman reads it. Reads it again. Looks out at the marsh where the light is still burning in the chapel window.

"Wind took the road," he says. "Wind took the chapel. Wind takes the steeple eventually. Wind takes everything eventually."

He hands the ledger back. "Your census is complete. Three names: Tomas Kelter, Maren Voss, and the wind. The marsh gets its volume. The wind gets its due. And Brinehaven gets what it always gets — time."

You row away as the sun sets. The steeple is still standing. The chapel is still burning its slow green fire. The wind is still blowing, carrying the smell of smoke and salt and two hundred years of records that will never be filed because the wind already took them.

**THE WIND'S NAME**
*The wind remembers. The wind takes. The wind is the only honest record in Brinehaven.*""",
    "--status", "accepted",
    "--is-ending",
    "--world-refs", "e-wind-entity,e-fire-event",
    "--choices", json.dumps([{"text": "The End", "target": "p-end", "effects": []}]))

# Terminal passage
run("add-passage", WORLD, STORY,
    "--passage-id", "p-end",
    "--title", "End",
    "--body", """== The End ==

*Thank you for playing The Salt Marsh.*

*This story was generated using Storygen — a Worldgen-powered narrative engine. The world of Brinehaven, its characters, and its secrets exist as canonical records. Your playthrough is recorded. The marsh remembers.*""",
    "--status", "accepted",
    "--choices", json.dumps([
        {"text": "Play again", "target": "p-arrival", "effects": []}
    ]))

print("\n=== All passages created ===")
run("validate", WORLD, STORY)
print("\n=== Validation passed ===")