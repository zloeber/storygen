# The Salt Marsh — Agent Playtest Report

## Run: Suspicious personality, seed 7

**Path:** Arrival → Chapel (force door) → Inside Chapel → Records Room → Meet Maren → **Ending: The Filed**

**Steps:** 6 | **Coverage:** 23% of passages, 1/6 endings | **Items:** chapel key, archivist's book

### What worked

- **The opening lands.** "Census," he says. It's not a question. Strong voice, immediate atmosphere. The ferryman is a good anchor character — gruff, evasive, knows more than he says.
- **The chapel is the best location.** Salt-crusted, impossibly dry records room, the ledger on the altar turning pages in a wind you can't feel. Good sensory grounding. The ribcage-cracking door is a great detail.
- **The central metaphor holds.** Filing vs. burning vs. counting — three ways to deal with memory, all coherent with the marsh setting. Ezra as the man who filed himself is a strong concept.
- **Maren is the best character.** She's got range: dangerous, knowledgeable, vulnerable. "The mud calls her" is good character work. Her trust mechanic (set_rel) gives the relationship weight.
- **The conditional choice in the Records Room works.** "Fill in the blank entry yourself" requiring `has_archivist_book` is a real payoff for exploration. The player feels smart for having the book.
- **Multiple endings with different emotional registers.** The Filed is melancholic/accepting. The Burning is violent/liberating. The Counting is ambiguous/ongoing. The Blank Entry is wistful. The Wind's Name is elemental. Good variety.

### What didn't work

- **6 steps is too short for 26 passages.** The suspicious path hits the filing ending in 6 clicks. A player who wants to explore gets rewarded with a short story. The branching is wide but shallow — most paths converge quickly.
- **The completionist got 23% coverage and zero items.** It's supposed to explore everything but it barely picks up anything. The strategy needs work — it's not aggressive enough about visiting unvisited passages, and the scoring doesn't prioritize items.
- **No real consequence for the ferryman path.** If you ask about the fire first, you get the ferryman's account, then you're funneled to Maren or the Archivist. But if you go straight to the chapel, you skip all that context and the chapel passages don't reference what you learned. The worlds feel siloed.
- **The "End" passage is a dead end with a "Play again" link that loops to the start.** That's fine mechanically but narratively it's a rug-pull — you've reached an ending, the story says "The End," then it hands you a reset button. SugarCube's built-in restart would be cleaner.
- **Tomas is underused.** He's the ferryman, he's in the opening, he's referenced in endings — but he never gets a scene. He's a name, not a character. Maren and Ezra carry the story alone.
- **The wind is abstract.** "The wind" as an ending is poetic but it's not a *place* or a *character*. The other endings have Ezra, Maren, Tomas. The Wind's Name ending has... weather. It needs an anchor.

### Structural notes

- **The graph is a tree with a few loops.** Most paths go: arrival → one of three hubs (fire/chapel/holdouts) → chapel interior → records/meet Maren → ending. The loops (p-chapel-approach reachable from multiple places, p-meet-maren reachable from records and flats) are good but sparse.
- **Flags are underused as gates.** Only two choices have conditions (`maren_ally` and `has_archivist_book`). Most branching is pure choice, not state-dependent. The filing/burning/counting trichotomy is thematic but not mechanical — you could reach any ending from any hub with enough clicks.
- **Inventory is decorative.** You pick up keys and books but they only gate one choice each. No item combination, no item loss, no inventory-based puzzle.

### Recommendations

1. **Add a middle act.** The story is arrival → chapel → ending. A middle act where you gather information from multiple sources (Tomas scene, Maren on the flats, the marsh crossing) before converging on the chapel climax would deepen the 6-step paths to 10-12 steps.
2. **Make Tomas a character.** Give him a scene. Let the player press him, bribe him, threaten him. His silence is characterization but his absence is a missed opportunity.
3. **Gate more endings on state.** The Filed ending should require `has_archivist_book` OR `maren_ally`. The Burning should require `watched_night` OR `maren_ally`. Right now any ending is reachable from any hub, which makes the flags feel cosmetic.
4. **Fix the completionist strategy.** It should prioritize: (a) unvisited passages, (b) passages with items, (c) passages with conditional choices. Current scoring is too flat.
5. **Add a real restart.** Use SugarCube's `<<rewind>>` or a proper StoryMenu instead of the "Play again" link loop.

### Verdict

**B+ for a 26-passage CYOA.** The prose is strong, the atmosphere is excellent, the central metaphor is coherent, and the endings have genuine emotional variety. The structure is too shallow and the middle is too thin — it's a great skeleton that needs more flesh. The engine works; the story needs a second pass.

The best thing in it: the records room. Impossibly dry, in a chapel this deep in the tidal zone. That's the line that makes you want to explore every shelf.