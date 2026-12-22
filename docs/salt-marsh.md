# The Salt Marsh

A 52-passage branching interactive fiction set in **Brinehaven**, a fishing village half-swallowed by the marsh.

## The premise

You are a census worker. You arrive to complete a census that was never finished — the third name in the ledger is still blank. The village is drowning, literally: the marsh took the low streets years ago and the chapel now stands in standing water, its records room impossibly dry.

The people you meet:

- **Tomas** — the ferryman. Burned the road ledger years ago and carries the guilt of it. Offers you two stories: the fire, and the marsh.
- **Maren** — the Archivist's apprentice. Works the flats, keeps the four names. Bitter about the filing.
- **Wren** — twelve years old, keeps the gulls because someone has to. Sharp, unimpressed by mythology. She knows the wind's name.
- **The Archivist (Ezra)** — gone. Filed himself into the chapel records the winter the road burned. Or so the story goes.

## What's in it

- **7 endings**, state-gated: The Filed, The Burning, The Counting, The Blank Entry, The Wind's Name, The Gull Keeper
- **Relationship tracking** — Tomas, Maren, and Wren each have trust scores that gate content
- **Inventory** — the chapel key, the Archivist's book, the prophetic ledger, Wren's gull feather
- **Conditional branches** — the Records Room choice only appears if you carry the Archivist's book; The Filed ending requires it or Maren's alliance

## Play it

**[▶ Launch The Salt Marsh](salt-marsh/story.html)**

Standalone HTML — works offline, no install. Your progress lives in the browser (SugarCube saves).

## How it was built

The story exists as a real Worldgen world package:

- 10 entities (Tomas, Ezra, Maren, Wren, Lida, the Census Ledger, the Drowned Chapel, the Marsh, the Road Fire, the Wind's Name)
- 52 Passage records with branching choices, conditions, effects, and `world_refs`
- A Story record with `world_entity_ids` wired to the cast
- Validated clean by `worldgen validate_world` (referential integrity enforced)
- Agent-playtested across three runs with documented verdicts (see [Playtest Reports](playtest-report-salt-marsh-v2.md))

The build is reproducible: `scripts/build_salt_marsh_world.py` in the repo regenerates the entire world package from scratch.

## Agent playtest results

| Run | Personality | Steps | Ending | Notable |
|-----|------------|-------|--------|---------|
| v1 | suspicious | 6 | The Filed | Too short, no middle act |
| v2 | thoughtful explorer | 10 | The Gull Keeper | Wren trust=5, burned the prophecy |
| v2 | archivist | 6 | The Filed | Gated choice fires correctly |

Full analysis in the [v2 playtest report](playtest-report-salt-marsh-v2.md).