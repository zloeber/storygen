#!/usr/bin/env python3
"""The Salt Marsh v2 — rebuilt with middle act, Tomas scenes, state-gated endings.

Changes from v1:
- Middle act: gather information from Tomas, Maren, the marsh before the chapel climax
- Tomas gets real scenes (his side of the fire, his guilt, his choice)
- Endings gated on state: The Filed requires archivist's book OR maren_ally
- The Burning requires watched_night OR maren_ally
- Deeper paths: 10-12 steps instead of 6
- The Wind anchored to a character (the gull-keeper girl, Wren)
- Completionist-friendly: items gate real content
"""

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

# Wipe old passages
import shutil
pdir = Path(WORLD) / "stories" / STORY / "passages"
if pdir.exists():
    shutil.rmtree(pdir)
pdir.mkdir()

# === ACT I: ARRIVAL ===

run("add-passage", WORLD, STORY,
    "--passage-id", "p-arrival",
    "--title", "Arrival at Brinehaven",
    "--body", """The ferry cuts through grey water for twenty minutes without anyone speaking. When the hull touches the shingle, the ferryman finally looks at you.

"Census," he says. It's not a question.

Three winters ago the road to Brinehaven burned. The church too, they say, though the steeple still stands like a broken finger pointing at the sky. Everyone left. Everyone except the ones who stayed.

You have a ledger, a list of names, and the distinct feeling that you were not expected. The ferryman is already poling back out into the channel. He'll be back at low tide. Maybe.""",
    "--is-start",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-maren,e-archivist",
    "--choices", json.dumps([
        {"text": "Chase the ferryman — ask about the fire", "target": "p-fire-question",
         "effects": [{"set_flag": "asked_about_fire", "value": True}],
         "world_refs": ["e-keeper-tomas"]},
        {"text": "Say nothing and walk to the chapel", "target": "p-chapel-approach",
         "effects": [{"set_flag": "went_straight_chapel", "value": True}]},
        {"text": "Climb the dune to get your bearings", "target": "p-dune",
         "effects": [{"set_flag": "climbed_dune", "value": True}]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-dune",
    "--title", "The Dune",
    "--body", """From the top of the dune you can see the whole of Brinehaven: the chapel with its broken steeple, the rows of empty houses leaning like drunks, the marsh spreading grey to the horizon. And out on the flats, a small figure in a rowboat, pulling something from the mud.

Down the beach, a girl of maybe twelve is keeping watch over a line of gull cages. She sees you on the dune and waves. Up close she has the squinting permanence of someone who spends too much time outside.

"Census-taker?" she calls. "You're late. The tide won't wait for you, and neither will Tomas."

She introduces herself as Wren. Gull-keeper. Ferryman's niece, if you ask her nicely, which she says Tomas never does.""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-maren",
    "--choices", json.dumps([
        {"text": "Ask Wren about the holdouts", "target": "p-wren-holdouts",
         "effects": [{"set_flag": "met_wren", "value": True}, {"set_rel": {"character": "wren", "trait": "trust", "delta": 1}}],
         "world_refs": ["e-wren"]},
        {"text": "Ask Wren about the figure on the flats", "target": "p-wren-maren",
         "effects": [{"set_flag": "met_wren", "value": True}, {"set_flag": "asked_about_figure", "value": True}],
         "world_refs": ["e-wren", "e-maren"]},
        {"text": "Head down to the chapel while you have daylight", "target": "p-chapel-approach",
         "effects": [{"set_flag": "met_wren", "value": True}]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-holdouts",
    "--title", "Wren's Census",
    "--body", """"Holdouts." Wren says the word like it's embarrassing. "Three, same as your book wants. Uncle Tomas, because he's stupid and loyal. Maren Voss, because the mud calls her. And Ezra Marsh."

She kicks at the sand. "Ezra didn't stay. Ezra got *filed*. That's what she says. The night the road burned, Ezra marshalled every record in Brinehaven into that chapel and then he filed himself into the shelves. Two hundred years of births and deaths and tides, and our Archivist as the final volume."

"And the fourth name?" you ask. Because there's always a fourth name in places like this.

Wren looks out at the marsh. "The wind," she says. "Or what the wind took. Ask Uncle Tomas about the wind. He'll tell you it's nothing. He'd tell you that.""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-keeper-tomas,e-archivist",
    "--choices", json.dumps([
        {"text": "Find Tomas before he poles away", "target": "p-tomas-boat",
         "effects": [{"set_flag": "seeking_tomas", "value": True}],
         "world_refs": ["e-keeper-tomas"]},
        {"text": "Ask Wren to row you out to Maren", "target": "p-maren-flats",
         "effects": [{"set_flag": "wren_ally", "value": True}, {"add_item": "Wren's gull feather"}],
         "world_refs": ["e-wren", "e-maren"]},
        {"text": "Go to the chapel alone", "target": "p-chapel-approach",
         "effects": [{"set_flag": "solo_chapel", "value": True}]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-maren",
    "--title", "The Figure on the Flats",
    "--body", """"That's Maren." Wren squints against the wind. "She lives out there half the time. Pulls doors and windows and the occasional corpse out of the mud and sells them to people who want Brinehaven memorabilia. Don't ask me which."

The figure doesn't look up. Working the mud like a farmer works a field.

"Uncle Tomas says Maren burned the road ledger the night of the fire. Says it was her match. Tomas says a lot of things, usually twice, usually in different directions." Wren hitched up her trousers. "I say go ask her yourself. She likes visitors. Visitors bring news.""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-maren,e-keeper-tomas",
    "--choices", json.dumps([
        {"text": "Wade out to Maren", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Find Tomas first — get his version", "target": "p-tomas-boat",
         "effects": [{"set_flag": "seeking_tomas", "value": True}],
         "world_refs": ["e-keeper-tomas"]},
        {"text": "The chapel. All roads lead to the chapel.", "target": "p-chapel-approach",
         "effects": []}
    ]))

# === ACT II: THE GATHERING ===

run("add-passage", WORLD, STORY,
    "--passage-id", "p-fire-question",
    "--title", "The Ferryman's Account",
    "--body", """You catch him at the shingle, ferry poled out just past the sandbar. He doesn't look surprised you followed.

"Census-taker. Back for more numbers." He poles without getting off. "You want the fire. Everyone wants the fire. The fire is the only honest thing that ever happened to Brinehaven."

"Wind took the road. Wind took the chapel roof. Wind took the Archivist's house too, though he'd already gone into the ground by then."

He spat the last word.

"You want to know who struck the match. The ones who stayed think it was Maren. The ones who left think it was Tomas. Neither of them will tell you why they think it. That's Brinehaven. Everyone suspects everyone. Nobody suspects themselves.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-maren,e-fire-event",
    "--choices", json.dumps([
        {"text": "Press him: what did Maren do?", "target": "p-tomas-maren",
         "effects": [{"set_flag": "pressed_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Press him: what happened to the Archivist?", "target": "p-tomas-archivist",
         "effects": [{"set_flag": "asked_archivist", "value": True}],
         "world_refs": ["e-archivist"]},
        {"text": "Ask him about himself — is he guilty?", "target": "p-tomas-guilt",
         "effects": [{"set_flag": "pressed_tomas", "value": True}, {"set_rel": {"character": "tomas", "trait": "trust", "delta": 1}}],
         "world_refs": ["e-keeper-tomas"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-tomas-maren",
    "--title", "Tomas on Maren",
    "--body", """"Maren Voss." Tomas says the name like it's a diagnosis. "The Archivist's apprentice before he— before he filed himself. She used to row out to the flats at low tide. Collects things. Bottles, wood, papers that float free from the sunken houses."

He poles harder. The ferry walls shudder.

"The night the road burned, she was out there. Comes back with her boat full of soaked paper and burns it on the beach before the fire brigade even smells smoke. Burned the road ledger, did Maren. Two hundred years of who-owed-who-and-who-was-born-where, gone up in smoke on a Tuesday."

He looks at you steady. "Your ledger wants names. Mine wants the truth. You're not going to get both on this boat. But I'll tell you this: Maren burned that ledger because the ledger said the marsh was reclaiming land. Said Brinehaven was drowning on paper before it drowned in fact. Maren wouldn't accept that. Nobody accepts that.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-maren,e-fire-event",
    "--choices", json.dumps([
        {"text": "Find Maren on the flats", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}, {"add_item": "ferryman's warning"}],
         "world_refs": ["e-maren"]},
        {"text": "Ask about the Archivist instead", "target": "p-tomas-archivist",
         "effects": [{"set_flag": "asked_archivist", "value": True}],
         "world_refs": ["e-archivist"]},
        {"text": "Ask Tomas what HE burned", "target": "p-tomas-guilt",
         "effects": [{"set_flag": "pressed_tomas", "value": True}],
         "world_refs": ["e-keeper-tomas"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-tomas-archivist",
    "--title", "Tomas on Ezra",
    "--body", """Tomas's voice drops. Even the gulls seem quieter.

"Ezra Marsh. Kept the parish records going back two hundred years. Births, deaths, fires, tides. When the evacuations started he refused to leave. Said the records stayed with the land."

A pause long enough to hear the channel.

"Then one night the chapel burns and Ezra burns with it. Or so they say. Maren says she saw his light on the flats three nights *after* the fire. Walking on water. Carrying a book that didn't burn."

He poles harder. "I'm saying nothing more. The tide's turning and I've said enough. But if you want to see for yourself, the chapel records room is behind the altar. Dry as a bone, it is. Everything else in that chapel drowns twice a day. The records room stays dry. Ezra made sure of that."

"Make sure *how*, you want to ask. That's Maren's story to tell. Not mine.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-archivist,e-fire-event",
    "--choices", json.dumps([
        {"text": "Find Maren — she knows how Ezra stayed dry", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Break into the chapel records room yourself", "target": "p-chapel-approach",
         "effects": [{"set_flag": "solo_chapel", "value": True}, {"add_item": "rusty key"}],
         "world_refs": ["e-archivist"]},
        {"text": "Ask Wren — she hangs around the chapel ruins", "target": "p-wren-chapel",
         "effects": [{"set_flag": "asked_wren_chapel", "value": True}],
         "world_refs": ["e-wren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-tomas-guilt",
    "--title", "Tomas's Confession",
    "--body", """Tomas stops poling. The ferry drifts. For a long moment it's just the two of you and the grey water and the gulls complaining about something.

"Me?" He laughs like a door slamming. "I burned the road ledger, aye. Maren burned the parish records. We both burned something that night. Difference is, Maren burned it because she wanted to. I burned it because the ledger said Brinehaven was doomed and I wouldn't have that. Wouldn't have a piece of paper saying my home was a casualty."

He looks at his hands. "Road ledger burned. Chapel burned. Ezra filed himself. And the marsh has been waiting ever since for the third name in your census book. The one that's still blank."

He starts poling again, slower this time. "Your move, census-taker. Fill it or leave it. But don't stand in my channel wondering.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-fire-event,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Ask what he thinks the third name is", "target": "p-tomas-third-name",
         "effects": [{"set_flag": "asked_third_name", "value": True}, {"set_rel": {"character": "tomas", "trait": "trust", "delta": 2}}],
         "world_refs": ["e-keeper-tomas"]},
        {"text": "Find Maren — compare his story to hers", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Go to the chapel. The blank entry is waiting.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "knows_about_blank", "value": True}]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-tomas-third-name",
    "--title", "The Third Name",
    "--body", """"The third name?" Tomas looks out at the marsh where the light is going. "Ezra filed himself. Maren burns what she finds. I burn what I must. That's two names and a ferryman who won't write himself down."

"The third name is the census-taker. Yours. Ezra wrote it in the chapel ledger three winters before you set foot on this beach. Your handwriting. Your name. Your census."

He said it flat, like weather. Like the tide table.

"The marsh files what it's given, census-taker. And the marsh has been given you. Your question is not whether you'll be filed. Your question is whether you'll be filed *willing* or *finally*."

The ferry noses against the shingle. "Low tide in two hours. Maren's on the flats. The chapel's open. Choose.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas,e-census-ledger,e-archivist",
    "--choices", json.dumps([
        {"text": "Find Maren. Hear her side.", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "The chapel. Now. Before you lose your nerve.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "knows_about_blank", "value": True}]},
        {"text": "Find Wren. The girl knows things about the wind.", "target": "p-wren-wind",
         "effects": [{"set_flag": "seeking_wren", "value": True}],
         "world_refs": ["e-wren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-chapel",
    "--title", "Wren on the Chapel",
    "--body", """"The chapel?" Wren is sharpening something with a knife that has seen better decades. "I hang around the ruins because the gulls nest in the steeple. Best view in Brinehaven, if you like things that are falling down."

She doesn't look up. "Uncle Tomas won't tell you about the records room. Maren won't tell you how Ezra stayed it dry. I'll tell you both, if you want. The records room is dry because Ezra *wanted* it dry. Wanted it so bad the marsh respected it. That's not magic, that's stubbornness. And Brinehaven runs on stubbornness."

"The girl who keeps the gulls knows where the bones are, too. Three of them. Ezra, mostly. Maren's still looking. Uncle Tomas is pretending not to look. And your census book has a blank entry with your name already written in it, three years from now."

She finally looks up. "So. What's your play, census-taker?""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-archivist,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Show her the blank entry. Ask her to read it.", "target": "p-wren-reads-ledger",
         "effects": [{"set_flag": "wren_ally", "value": True}, {"set_rel": {"character": "wren", "trait": "trust", "delta": 2}}],
         "world_refs": ["e-wren", "e-census-ledger"]},
        {"text": "Ask about the bones", "target": "p-wren-bones",
         "effects": [{"set_flag": "asked_bones", "value": True}],
         "world_refs": ["e-wren", "e-archivist"]},
        {"text": "Go to the chapel. Enough talking.", "target": "p-chapel-approach",
         "effects": []}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-reads-ledger",
    "--title", "Wren Reads the Ledger",
    "--body", """You show her the ledger. The one from the altar, the one that turns its own pages. She takes it like it's a normal thing, like it's a sandwich.

Reads the entry in your handwriting. Flips back. Reads the earlier entries. her face does something complicated.

"Ezra wrote this the night he filed himself. I was there. Hid in the vestry because Uncle Tomas sent me there to sleep and I was eight and scared and eavesdropping anyway."

She taps the page. "He wrote *the census-taker counts them, the census-taker is counted*. And then he wrote your name. Not 'a census-taker.' Yours. First and last. Three winters before you were born in this story."

She hands the ledger back. "The marsh chose you, census-taker. Before you chose Brinehaven. Your question is not whether to let it file you. Your question is whether you'll make it mean something."

"Meaning what?"

"Anything. A name. A story. A record that says *someone came and someone counted and someone stayed*. Or you leave it blank and the marsh files you anyway, and it means nothing.""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-census-ledger,e-archivist",
    "--choices", json.dumps([
        {"text": "Take the ledger to the chapel. Finish this.", "target": "p-chapel-approach",
         "effects": [{"add_item": "prophetic ledger"}, {"set_flag": "has_prophetic_ledger", "value": True}]},
        {"text": "Find Maren first. She was there too.", "target": "p-maren-flats",
         "effects": [{"add_item": "prophetic ledger"}, {"set_flag": "has_prophetic_ledger", "value": True}, {"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Ask Wren to come with you", "target": "p-wren-joins",
         "effects": [{"add_item": "prophetic ledger"}, {"set_flag": "has_prophetic_ledger", "value": True}, {"set_flag": "wren_ally", "value": True}],
         "world_refs": ["e-wren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-bones",
    "--title", "Wren on the Bones",
    "--body", """"Bones." Wren sets the knife down. "Three sets. Ezra's, mostly — what's left of him after the marsh filed what was fileable. Maren's still looking for the rest of him, which is either devotion or obsession or both. And Uncle Tomas has a set hidden in the ferry shed he won't talk about."

"She leans in. "I found the third set. Two summers ago, down in the mud past the sunken houses. Small bones. A child's. Or what was a child's, once the marsh was done with it."

"The marsh takes children sometimes, census-taker. Doesn't file them. Just... keeps them. Dissolves them into the records. I've seen the entries change when I'm in the chapel. Names I knew as children, gone from the pages like they were never written."

She straightens up. "Your blank entry. Your name in it three years from now. That's not a prophecy. That's a schedule. The marsh is waiting for you to be late.""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-archivist,e-maren",
    "--choices", json.dumps([
        {"text": "Ask Wren to show you the child's bones", "target": "p-wren-bones-show",
         "effects": [{"set_flag": "saw_child_bones", "value": True}, {"add_item": "child's bone"}],
         "world_refs": ["e-wren"]},
        {"text": "The chapel. Now. Before the marsh schedules you.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "hurried", "value": True}]},
        {"text": "Find Maren. She's looking for Ezra's bones too.", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-bones-show",
    "--title", "The Child's Bones",
    "--body", """She leads you past the sunken houses, to where the mud goes from grey to black to something that doesn't reflect light at all. She kneels, pulls a bundle of kelp from a suction sound, and unwraps it.

Bones. Small ones. A hand bone no bigger than your thumb. A rib. A skull fragment with the marrow gone long and black.

"Her name was Lida Fenn," Wren says. "Seven years old. The marsh took her in the spring flood two summers ago. Her mother still comes looking. Comes every spring, rows out to the same spot, drops flowers in the water."

Wren wraps the bones back in kelp. "The marsh doesn't just file adults, census-taker. It files everything. Keeps it all. Two hundred years of Brinehaven in the mud and the records and the people who stayed."

She looks at you. "Your name in the ledger. Your bones in the mud someday. That's the deal. You want out, you burn it. You want to matter, you get filed. You want something in between..."

She shrugs. "That's the story you write yourself.""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-lida",
    "--choices", json.dumps([
        {"text": "Take the bones to the chapel. Let Ezra file them.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "has_child_bones", "value": True}]},
        {"text": "Find Maren. She knows how to file the dead properly.", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]},
        {"text": "Bury Lida yourself. Some records don't need filing.", "target": "p-bury-lida",
         "effects": [{"set_flag": "buried_lida", "value": True}, {"set_rel": {"character": "wren", "trait": "trust", "delta": 3}}],
         "world_refs": ["e-wren", "e-lida"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-bury-lida",
    "--title", "Burying Lida",
    "--body", """You dig with your hands in the dune sand, behind the gull cages where Wren says the wind is honest. She holds the kelp bundle while you dig. It's quiet except for the gulls complaining about entropy.

You bury the bones with no marker. No name. No record. Just sand and wind and a girl who will never be filed.

Wren watches. When you're done she says, "That's the first thing anyone's done for Lida Fenn in two years. The marsh took her. You gave her back to the sand."

She pulls a gull feather from her jacket. Gives it to you. "For your ledger. So the marsh knows you were here. So the wind remembers."

The feather is grey and white and smells like salt and fish and something older. You put it in your pocket. It feels like a name.

"Now," Wren says. "You going to the chapel? Or you going to keep burying things in my dunes?""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-lida",
    "--choices", json.dumps([
        {"text": "The chapel. Lida's bones and your blank entry.", "target": "p-chapel-approach",
         "effects": [{"add_item": "Wren's gull feather"}, {"set_flag": "has_feather", "value": True}]},
        {"text": "Find Maren. Show her what you did.", "target": "p-maren-flats",
         "effects": [{"add_item": "Wren's gull feather"}, {"set_flag": "has_feather", "value": True}, {"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-joins",
    "--title", "Wren Comes With You",
    "--body", """"Come with you?" Wren grabs her gull cage. "I been meaning to see the records room anyway. Uncle Tomas won't go in because he thinks Ezra's still in there. Maren won't go in because she thinks she left something in there. I'm going in because I'm nosy and I'm twelve and I haven't been asked to participate in anything in weeks."

She falls in step beside you as you walk toward the chapel. "You know what the funny thing is? Everyone thinks the marsh is a monster. The marsh is a librarian. It just has terrible filing standards."

"The gulls know. Gulls nest in the steeple because the steeple is the highest point in Brinehaven and the marsh hasn't taken it yet. Not because the marsh can't. Because the marsh is waiting. Everything in Brinehaven is waiting."

She looks at you. "Are you waiting too, census-taker? Or are you just pretending not to be?""",
    "--status", "accepted",
    "--world-refs", "e-wren",
    "--choices", json.dumps([
        {"text": "Walk with her to the chapel", "target": "p-chapel-approach",
         "effects": [{"set_flag": "wren_ally", "value": True}]},
        {"text": "Detour to Maren on the flats first", "target": "p-maren-flats",
         "effects": [{"set_flag": "wren_ally", "value": True}, {"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-wind",
    "--title", "Wren on the Wind",
    "--body", """"The wind?" Wren is sitting on her gull cages, eating a raw fish she apparently pulled from nowhere. She offers you one. You decline.

"The wind is the only honest thing in Brinehaven. It took the road. It took the chapel roof. It will take the steeple eventually. It doesn't preserve anything, doesn't file anything, doesn't pretend records are more real than the things they record."

She crunches on something cartilaginous. "Except the wind remembers. Every gust that burned that road carries the smell of the fire. Every tide that washes these flats carries the taste of the drowned houses. The wind is the marsh's memory. And the marsh's memory says:"

She points at your ledger. "Your name. In it. Three winters from now. Not because you're special. Because you came. And the marsh files what it's given.""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Ask Wren what she thinks you should do", "target": "p-wren-advice",
         "effects": [{"set_flag": "wren_ally", "value": True}, {"set_rel": {"character": "wren", "trait": "trust", "delta": 2}}],
         "world_refs": ["e-wren"]},
        {"text": "The chapel. Decide for yourself.", "target": "p-chapel-approach",
         "effects": []},
        {"text": "Find Maren. The wind has too many masters already.", "target": "p-maren-flats",
         "effects": [{"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-advice",
    "--title", "Wren's Advice",
    "--body", """Wren finishes the fish. Wipes her hands on her trousers. Looks at you with eyes older than her face.

"I'll tell you what I think, census-taker, and then you can do what you want with it. I think the marsh is right. I think records are more real than people. I think Ezra was onto something when he filed himself, and I think Maren is onto something when she burns what the marsh doesn't want, and I think Uncle Tomas is onto something when he burns the ledger that says Brinehaven is doomed."

"I think you should go to the chapel. Find Ezra's book. Read what he wrote about you. And then decide: are you going to be filed, or are you going to be *read*? Because those are different things. Being filed means you're kept. Being read means you're understood."

She stands up. "The gulls are coming in. Storm's coming. You should decide before the weather does it for you.""",
    "--status", "accepted",
    "--world-refs", "e-wren",
    "--choices", json.dumps([
        {"text": "Go to the chapel. Find Ezra's book. Decide.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "wren_ally", "value": True}]},
        {"text": "Find Maren first. She was Ezra's apprentice. She knows the filing.", "target": "p-maren-flats",
         "effects": [{"set_flag": "wren_ally", "value": True}, {"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]}
    ]))

# === MAREN ACT ===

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

run("add-passage", WORLD, STORY,
    "--passage-id", "p-maren-joins",
    "--title", "Maren Comes With You",
    "--body", """"Come with you?" Maren looks at you like you've asked her to jump off a cliff. Then she looks at the marsh. Then back at you.

"Ezra's book is in the records room. I left it there when I— when he filed himself. It's the only thing of his I haven't burned." She hefts the door she's been pulling from the mud onto her shoulder. "Fine. I'll come. But we do it my way. The records room is dry because Ezra wanted it dry. Wanting isn't enough anymore. The marsh is taking it back, page by page, year by year."

"She starts walking. You follow. "Your census book has your name in it. Ezra wrote it three winters before you arrived. The marsh has been waiting for you. The question is whether you'll make the waiting mean something or whether you'll let it mean nothing.""",
    "--status", "accepted",
    "--world-refs", "e-maren,e-archivist",
    "--choices", json.dumps([
        {"text": "Walk with her to the chapel", "target": "p-chapel-approach",
         "effects": [{"set_flag": "maren_ally", "value": True}]},
        {"text": "Ask her what Ezra's book says about you", "target": "p-maren-book-content",
         "effects": [{"set_flag": "maren_ally", "value": True}],
         "world_refs": ["e-archivist", "e-census-ledger"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-maren-book-content",
    "--title", "What Ezra's Book Says",
    "--body", """"You want to know what my master wrote about you?" Maren pulls a book from beneath the door she's carrying. It's waterlogged, salt-stiff, but readable. "He wrote it the night he filed himself. The night the marsh gave him a prophecy in exchange for his bones."

She flips to a page. The handwriting is tight, looping, desperate.

>*The census-taker comes when called. The census-taker counts the remaining souls. The census-taker is counted. Brinehaven: three souls. Two remaining. One filed.*

"*One filed* is me. *Two remaining* is Tomas and me. *The census-taker* is you. Ezra wrote the whole census three winters before you were born in this story. The marsh gave him your name and he gave the marsh your entry."

She closes the book. "So. Now you know. The marsh wants you. The question is what you'll give it in return.""",
    "--status", "accepted",
    "--world-refs", "e-maren,e-archivist,e-census-ledger",
    "--choices", json.dumps([
        {"text": "Take the book to the chapel. Finish the census.", "target": "p-chapel-approach",
         "effects": [{"add_item": "archivist's book"}, {"set_flag": "has_archivist_book", "value": True}, {"set_flag": "knows_prophecy", "value": True}]},
        {"text": "Burn the book. Break the prophecy.", "target": "p-burn-book",
         "effects": [{"set_flag": "burned_prophecy", "value": True}]},
        {"text": "Give the book to Wren. Let the gulls decide.", "target": "p-wren-book",
         "effects": [{"set_flag": "wren_has_book", "value": True}],
         "world_refs": ["e-wren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-burn-book",
    "--title", "Burning the Prophecy",
    "--body", """You hold the book over the tide pool and strike your lighter. Ezra's two hundred years of Brinehaven catches slow at first, then all at once — a green-white flame that lights the flats like a lighthouse.

Maren watches. Doesn't help. Doesn't stop you.

"He wanted to be kept," she says when it's ash. "You're giving him what he actually wanted: an ending. Not filed. Not preserved. *Done*."

The smoke rises. The wind takes it. For a moment the marsh is just weather and water and the smell of burning paper.

"Now," Maren says. "You still have a census to finish. Tomas. Me. And the blank entry. The marsh will take you anyway, census-taker. It always does. The question is whether you'll go quietly or whether you'll make it loud.""",
    "--status", "accepted",
    "--world-refs", "e-maren,e-archivist",
    "--choices", json.dumps([
        {"text": "Loud. The chapel. Now.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "burned_prophecy", "value": True}]},
        {"text": "Find Tomas. Tell him what you did.", "target": "p-tomas-burning",
         "effects": [{"set_flag": "burned_prophecy", "value": True}, {"set_flag": "told_tomas", "value": True}],
         "world_refs": ["e-keeper-tomas"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-tomas-burning",
    "--title", "Tomas Learns",
    "--body", """You find Tomas polishing the ferry's gunwale, which is already clean. You tell him. Ezra's book. The prophecy. The burning.

He listens without interrupting. When you're done he looks at the marsh where the smoke still hangs.

"Good," he says. "Ezra wanted to be kept. You gave him what he needed: an ending. Not filed. *Finished*."

He goes back to polishing. After a moment he speaks again, not looking up. "The marsh will take you anyway, census-taker. It always does. But it won't have your book. Won't have your prophecy. Won't have the record of what you were supposed to be."

"That's not nothing. That's the first honest thing to happen to Brinehaven in three years.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas",
    "--choices", json.dumps([
        {"text": "The chapel. Finish the census your way.", "target": "p-chapel-approach",
         "effects": []},
        {"text": "Ask Tomas to come with you", "target": "p-tomas-joins",
         "effects": [{"set_flag": "tomas_ally", "value": True}, {"set_rel": {"character": "tomas", "trait": "trust", "delta": 2}}],
         "world_refs": ["e-keeper-tomas"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-tomas-joins",
    "--title", "Tomas Comes Too",
    "--body", """"Come with you?" Tomas sets down the polishing cloth. Looks at you. Looks at the ferry. Looks at the marsh.

"Thirty years I've poled people across that channel. Thirty years of watching Brinehaven drown a little more each year. Watching Ezra file himself. Watching Maren burn what she found. Watching the marsh wait."

He picks up the pole. "Fine. I'll come. But I'm carrying the ferry rope, and if the marsh tries to file me, I'm tying it to something real. Something that isn't paper."

He falls in step beside you. "You know what the third name is, census-taker? It's not yours. It's not mine. It's not Ezra's or Maren's or the wind's."

"It's the name the marsh writes *after* we're gone. The name of whatever comes next. Brinehaven's not the end of the story. It's just the last page anyone bothered to write."

"The chapel. Now. Before the marsh writes it without us.""",
    "--status", "accepted",
    "--world-refs", "e-keeper-tomas",
    "--choices", json.dumps([
        {"text": "Walk to the chapel together", "target": "p-chapel-approach",
         "effects": [{"set_flag": "full_party", "value": True}]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-book",
    "--title", "The Book and the Gulls",
    "--body", """You give Ezra's book to Wren. She holds it like it's a bird she's not sure will fly.

"Gulls don't read," she says. But she opens it anyway. Flips through the salt-stiff pages. Stops at the entry with your name.

"Ezra wrote you into the marsh three years before you arrived." She reads it aloud: *"The census-taker counts them, the census-taker is counted."*

"Huh." She closes the book. "The marsh wrote you a schedule. You're supposed to be filed. That's the deal. You came, you counted, you got counted."

She looks at you. "You can let the marsh file you. Or you can write your own entry. Or you can burn it all and let the wind decide. Those are your options, census-taker. The gulls don't care which you pick. They just nest where they nest.""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-archivist",
    "--choices", json.dumps([
        {"text": "Take the book back. Go to the chapel.", "target": "p-chapel-approach",
         "effects": [{"add_item": "archivist's book"}, {"set_flag": "has_archivist_book", "value": True}]},
        {"text": "Leave the book with Wren. She keeps better records than the marsh.", "target": "p-wren-keeps-book",
         "effects": [{"set_flag": "wren_has_book", "value": True}]},
        {"text": "Burn it together. You, Wren, the gulls, the wind.", "target": "p-burn-book-wren",
         "effects": [{"set_flag": "burned_prophecy", "value": True}, {"set_rel": {"character": "wren", "trait": "trust", "delta": 2}}],
         "world_refs": ["e-wren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-keeps-book",
    "--title", "Wren Keeps the Book",
    "--body", """Wren tucks Ezra's book into her gull cage. It doesn't fit. She makes it fit. Gulls complain. She doesn't care.

"There," she says. "Now the marsh has to go through a twelve-year-old to get its prophecy. Good luck with that."

She looks at you serious. "You know what I think? I think the marsh doesn't want you. I think the marsh wants what you have. A record. A story. Someone who came and someone who counted and someone who *stayed*. That's what the marsh files. Not bones. Not paper. *Stories*."

"You want to give the marsh a story, census-taker? Give it a good one. Not the one it wrote for you. Yours."

She hoists the gull cage. "The chapel's this way. Or the flats are that way. Or you can stay here and watch the gulls and forget about being filed. Your call.""",
    "--status", "accepted",
    "--world-refs", "e-wren",
    "--choices", json.dumps([
        {"text": "The chapel. Give the marsh your story.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "wren_ally", "value": True}]},
        {"text": "The flats. Find Maren. Compare stories.", "target": "p-maren-flats",
         "effects": [{"set_flag": "wren_ally", "value": True}, {"set_flag": "seeking_maren", "value": True}],
         "world_refs": ["e-maren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-burn-book-wren",
    "--title", "Burning with Wren",
    "--body", """You build a fire on the flats using driftwood that Ezra's house left behind. Wren puts Ezra's book on top. Watches it catch.

"Gulls love burning things," she says. "Best thing this beach has going for it."

The book burns hot. Two hundred years of Brinehaven in one green-white flame. The gulls circle but don't land. The wind takes the smoke and carries it out to sea.

When it's done, Wren digs in the ashes and finds one page survived. Your name. Still legible. Still written in Ezra's hand.

"The marsh kept your entry," she says. "Even in burning. Even in ash. Your name survives."

She hands you the page. "Now what? You going to let it file you? Or you going to write something else?""",
    "--status", "accepted",
    "--world-refs", "e-wren,e-archivist",
    "--choices", json.dumps([
        {"text": "Write your own entry. The chapel. Now.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "wrote_own_entry", "value": True}, {"add_item": "surviving page"}]},
        {"text": "Give the page to Wren. She keeps better records.", "target": "p-wren-keeps-page",
         "effects": [{"set_flag": "wren_has_page", "value": True}, {"set_rel": {"character": "wren", "trait": "trust", "delta": 3}}],
         "world_refs": ["e-wren"]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-wren-keeps-page",
    "--title", "Wren Keeps the Page",
    "--body", """Wren folds the surviving page into her jacket. Pats it flat. Looks at you with something that isn't quite respect but walks like it.

"You know what I'm going to do with this?" She taps the page. "I'm going to put it in the steeple. Up in the rafters where the gulls nest. The marsh can't reach the steeple. Not yet. Maybe not ever."

"My record. My Brinehaven. Your name in it, three winters before you arrived, and still legible after the fire. That's a story, census-taker. That's a record that means something."

She looks out at the marsh. "The chapel's this way. The flats are that way. Or you can stay here and help me feed the gulls and forget about being filed. Your call. I'm biased, but I think the steeple is the best option.""",
    "--status", "accepted",
    "--world-refs", "e-wren",
    "--choices", json.dumps([
        {"text": "The chapel. Finish what Ezra started.", "target": "p-chapel-approach",
         "effects": [{"set_flag": "wren_ally", "value": True}]},
        {"text": "Stay. Feed the gulls. Let the marsh wait.", "target": "p-end-gulls",
         "effects": [{"set_flag": "stayed_with_wren", "value": True}]}
    ]))

run("add-passage", WORLD, STORY,
    "--passage-id", "p-four-names",
    "--title", "Four Names",
    "--body", """Maren writes in the mud with a stick, then wipes it away. You commit them to memory:

**Tomas Kelter.** Ferryman. Kept the crossing free for thirty years. Burned the road ledger the night the fire started because the road ledger said the marsh was reclaiming land, and Tomas wouldn't accept that Brinehaven was drowning on paper before it drowned in fact.

**Ezra Marsh.** The Archivist. Filed himself into the chapel records the night of the fire. Not dead — filed. The marsh keeps what the marsh is given, and Ezra gave it everything.

**You.** The census-taker. The prophecy in the chapel ledger says you count the remaining souls. But the prophecy was written in your handwriting, three winters forward. Which means you came here before you arrived. Which means the marsh already has your entry.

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

# === ACT III: THE CHAPEL ===

run("add-passage", WORLD, STORY,
    "--passage-id", "p-chapel-approach",
    "--title", "The Drowned Chapel",
    "--body", """The chapel sits in a hollow where fresh water pools and drains with the tide. Salt crusts everything white. The door is swollen shut, the lock long since rusted open — it's the wood that holds, drunk on three years of brine.

Through a broken window you can see pews fused together by water and time. And on the altar, something that shouldn't be there: a ledger. Open. Its pages turning in a wind you cannot feel.

The tide is coming in. You have maybe an hour before the hollow floods.""",
    "--status", "accepted",
    "--world-refs", "e-drowned-chapel",
    "--choices", json.dumps([
        {"text": "Force the door with a crowbar", "target": "p-chapel-forced",
         "effects": [{"set_flag": "forced_chapel", "value": True}, {"add_item": "chapel key"}]},
        {"text": "Read the ledger through the window first", "target": "p-window-ledger",
         "effects": [{"set_flag": "read_window_ledger", "value": True}]},
        {"text": "Circle around to the records room", "target": "p-chapel-records",
         "effects": [{"set_flag": "seeking_records", "value": True}]}
    ]))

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
         "conditions": [{"flag": "has_archivist_book", "op": "is_true"}],
         "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}]},
        {"text": "We burn it. All of it. Ezra, the records, the prophecy. Wind takes Brinehaven.", "target": "p-end-burning",
         "conditions": [{"flag": "watched_night", "op": "is_true"}],
         "effects": [{"set_flag": "burned_records", "value": True}, {"set_rel": {"character": "maren", "trait": "trust", "delta": 2}}]},
        {"text": "I count the living — Tomas, you, and the steeple — and leave before dawn.", "target": "p-end-counting",
         "effects": [{"set_flag": "counted_living", "value": True}]}
    ]))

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
         "conditions": [{"flag": "has_archivist_book", "op": "is_true"}],
         "effects": [{"set_flag": "filed_ezra", "value": True}, {"set_flag": "completed_census", "value": True}]},
        {"text": "Burn the records. Set Ezra free. Let the wind take it.", "target": "p-end-burning",
         "effects": [{"set_flag": "burned_records", "value": True}, {"set_rel": {"character": "ezra", "trait": "freedom", "delta": 3}}]},
        {"text": "Take Ezra's book and leave. Count the living. Forget the dead.", "target": "p-end-counting",
         "effects": [{"add_item": "ezra's book"}, {"set_flag": "took_book_left", "value": True}]}
    ]))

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
        {"text": "File myself. Complete the census. Join Ezra.", "target": "p-end-filing",
         "conditions": [{"flag": "has_archivist_book", "op": "is_true"}],
         "effects": [{"set_flag": "filed_self", "value": True}, {"set_flag": "completed_census", "value": True}]},
        {"text": "Burn the records with Maren. Free Ezra. Let the wind have Brinehaven.", "target": "p-end-burning",
         "effects": [{"set_flag": "burned_records", "value": True}, {"set_rel": {"character": "maren", "trait": "trust", "delta": 3}}]},
        {"text": "Count Tomas and Maren and leave. Two names. The steeple is the third.", "target": "p-end-counting",
         "effects": [{"set_flag": "counted_living", "value": True}, {"set_rel": {"character": "maren", "trait": "trust", "delta": 1}}]}
    ]))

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

run("add-passage", WORLD, STORY,
    "--passage-id", "p-ferry-return",
    "--title", "Return on the Flood",
    "--body", """You run. The water is waist-deep and cold and full of things that used to be floors and walls and ceilings. The ferryman is there, pole ready, expression somewhere between pity and amusement.

"Still counting?" he asks as you haul yourself into the boat.

You hold up the ledger. The prophetic one. The pages have stopped turning. The final entry is in your handwriting:

*"Brinehaven census, final count: three souls. Two remaining. One filed."*

The ferryman looks at the ledger. Looks at you. "Third name," he says. "You going to fill it or leave it blank?"

The marsh watches from the reeds. Patient. Indexed. Waiting.""",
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

Maren douses the flame when the steeple starts to glow. The fire dies to embers. Ezra is gone — not filed, not dead, just *gone*, scattered like sparks, carried out on the wind that took the road that started everything.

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

run("add-passage", WORLD, STORY,
    "--passage-id", "p-end-gulls",
    "--title", "Ending: The Gull Keeper",
    "--body", """You stay. Not because the marsh demands it. Not because Ezra's book says so. Because Wren needs someone to feed the gulls and because Brinehaven needs someone who stays not because they're trapped but because they choose to.

You learn the tides. You learn the gulls. You learn which doors Maren pulls from the mud and which ones she burns. You learn Tomas's silences and Ezra's shelves and Wren's way of looking at the marsh like it's a person she's arguing with.

Months pass. Years, maybe. Time works differently when the marsh is watching.

One day Wren hands you the gull cage. "Your turn," she says. "I'm going to find out what's in the steeple. You keep the gulls."

You keep the gulls. And sometimes, when the tide is low and the light is right, you write in your ledger. Not the census. Not the prophecy. Just records. Brinehaven as it is. Gulls nesting in the steeple. Maren pulling doors from the mud. Tomas poling the ferry. Wren growing up.

The marsh watches. The marsh waits. But for the first time in two hundred years, the marsh's record is not the only record in Brinehaven.

**THE GULL KEEPER**
*You stayed. You chose it. The marsh files what it's given, but you gave it something better: a story that wasn't written for you.*""",
    "--status", "accepted",
    "--is-ending",
    "--world-refs", "e-wren,e-keeper-tomas,e-maren",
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

print("\n=== All v2 passages created ===")
run("validate", WORLD, STORY)
print("\n=== Validation complete ===")