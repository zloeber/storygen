# The Salt Marsh v2 — Agent Playtest Report (Runs 2 & 3)

## Run 2: Thoughtful Explorer (10 steps)

**Path:** Arrival → Ferryman's Account → Tomas's Confession → Maren on the Flats → Maren Comes With You → What Ezra's Book Says → The Book and the Gulls → Burning with Wren → Wren Keeps the Page → **Ending: The Gull Keeper**

**State at end:**
- Flags: asked_about_fire, pressed_tomas, seeking_maren, maren_ally, wren_has_book, burned_prophecy, wren_has_page, stayed_with_wren
- Relationships: tomas trust=1, maren trust=1, **wren trust=5**
- Items: none (burned the book, gave the page to Wren)

### Narrative quality: A-

**What works:**
- **The Gull Keeper ending is the best thing in v2.** "You stay. Not because the marsh demands it. Not because Ezra's book says so. Because Wren needs someone to feed the gulls." That's a real ending — earned, warm, optional. The marsh files what it's given, but the census-taker gave it something better: a story that wasn't written for him.
- **Wren is a great addition.** She's the audience surrogate — twelve, sharp, unimpressed by mythology. "The marsh is a librarian. It just has terrible filing standards." She grounds the supernatural in kid logic.
- **Tomas's confession scene lands.** "I burned it because the ledger said Brinehaven was doomed and I wouldn't accept that." His guilt is active, not passive. He's not a name anymore.
- **The burning-with-Wren scene is cinematic.** Green-white flame, gulls circling, one page survives. The surviving page with your name is a perfect prop — tangible, carryable, meaningful.
- **Relationship tracking works.** Wren trust=5 by the end feels earned. You did things for her (buried Lida, burned the book together, gave her the page). The mechanic maps to narrative.

**What doesn't:**
- **10 steps is still short for 52 passages.** The thoughtful explorer hits the ending in 10 clicks. A player who wants to see everything needs 20+. The graph is wider but still converges.
- **The marsh crossing is still orphaned in practice.** The agent never hits it because the dune→marsh path is optional and the agent prefers direct routes. It needs to be on a main path.
- **Items evaporate.** You burn the book, give away the page, end with zero inventory. Items should persist or have lasting narrative effect. The surviving page is great but it's given away immediately.
- **Maren's trust caps at 1.** You never get her to trust=2+ on this path. The `maren_ally` flag gates the Filed ending but the trust mechanic is decorative on this route.

## Run 3: Archivist's Path (6 steps)

**Path:** Arrival → Chapel (force door) → Inside Chapel → Records Room → Meet Maren → **Ending: The Filed**

**State at end:**
- Flags: went_straight_chapel, forced_chapel, seeking_records, has_archivist_book, filed_self, completed_census
- Items: chapel key, archivist's book
- Relationships: none

### Narrative quality: B

**What works:**
- **The gated choice fires correctly.** "I file myself" requires `has_archivist_book`. The agent had it from the records room. The gate feels like a reward for exploration.
- **The Filed ending is still strong.** "You are indexed. You are eternal. You are Brinehaven." The body-spreads-thin-into-records imagery is the best prose in the story.
- **Six steps is tight and punchy.** For a speedrun, this is a complete arc: arrive, breach, discover, choose, become. No wasted clicks.

**What doesn't:**
- **Zero relationships.** The archivist path never talks to Tomas or builds trust with Wren. Maren appears but only as a plot device ("You found his book"). TheFiled ending mentions her ("Maren watches") but she's furniture.
- **The records room is the whole act.** Force door → records room → book → Maren → file. That's a corridor, not a story. The middle act (Tomas scenes, Wren scenes, Maren on the flats) is completely skipped.
- **No item persistence.** Chapel key and archivist's book are picked up and never used again. The key doesn't open anything. The book is just a gate key.
- **The Filed ending should hurt more.** You become a record. That's body horror. The prose acknowledges it ("spread thin — like ink on paper") but it's one metaphor. A full paragraph of becoming-indexed would land harder.

## Comparative Assessment

| Metric | v1 | v2 Run 2 (Explorer) | v2 Run 3 (Archivist) |
|--------|----|--------------------|---------------------|
| Steps | 6 | 10 | 6 |
| Passages | 26 | 52 | 52 |
| Endings | 5 | 7 | 7 |
| Coverage | 23% | 19% | 11% |
| Relationships built | 0 | 3 (wren=5) | 0 |
| Items collected | 2 | 0 (burned/given) | 2 |
| Unique ending | No | **Yes (Gull Keeper)** | No |
| Middle act | No | **Yes** | No |

### Verdict: B+ → A-

v2 is a significant improvement. The middle act exists. Tomas is a character. Wren is a great addition. The Gull Keeper ending is earned and warm. The gated choices fire correctly. The relationship mechanic maps to narrative.

Remaining gaps:
1. **Coverage is still low.** 52 passages but agents hit 10-19%. Need more convergent paths or shorter shortcuts.
2. **Items are ephemeral.** Pick up, use once, discard. Need persistent items or lasting effects.
3. **The marsh crossing is still effectively orphaned.** Put it on a main path.
4. **The Filed ending needs more body horror.** One paragraph of becoming-indexed, not one metaphor.
5. **Completionist strategy is still broken.** 5 steps, hits dead ends. Fix the scoring.

### What v3 should do:
- Add a "long game" path: 15-20 steps, visits 30+ passages, builds all relationships, collects all items
- Make the marsh crossing a required waypoint, not optional
- Give items lasting narrative effect (the feather appears in endings, the bones get filed, the page gets read)
- Write the body-horror paragraph for The Filed
- Fix the completionist strategy to actually complete