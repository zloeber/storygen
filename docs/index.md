# Storygen

**Storygen** is a narrative universe engine built on [Worldgen](https://github.com/zloeber/worldgen). It turns world knowledge — characters, locations, events, secrets — into playable branching interactive fiction, compiled to standalone Twine 2 / SugarCube 2 HTML.

## What it does

- **Stories as world records.** Stories, passages, and playthroughs are first-class Worldgen record kinds with provenance back to the world entities they reference.
- **Deterministic graph validation.** Dangling targets, unreachable passages, dead ends, and undeclared flags are caught before compilation.
- **Twee artifact linting.** A structural linter validates the compiled Twee source — undefined widgets, dangling links, unbalanced macros — before tweego ever runs.
- **Automated playtesting.** Five player personalities (cautious, exploratory, suspicious, chaotic, completionist) walk the graph deterministically, recording per-choice rationale: every scored option, its score, and the reasons behind the pick.
- **Standalone output.** One HTML file. No server, no dependencies, playable in any browser.

## The example: The Salt Marsh

A 52-passage choose-your-own-adventure set in Brinehaven, a fishing village half-swallowed by the marsh. A census worker arrives to complete a census that was never finished. Seven endings. State-gated branches. Relationship tracking.

**[▶ Play The Salt Marsh](salt-marsh/story.html)**

The world behind it — 10 entities (the ferryman Tomas, the Archivist Ezra, his apprentice Maren, the gull-keeper Wren, the Census Ledger, the Drowned Chapel, the Marsh itself) — is a real Worldgen world package at `/tmp/saltmarsh-worldgen` in the development environment, validated with `worldgen validate_world`.

## Architecture

```
Worldgen world package
├── entities/          # canonical world truth
├── assertions/
├── evidence/
└── stories/
    ├── <story-id>.json        # Story record
    ├── passages/<id>.json     # Passage records (branching choices)
    ├── playthroughs/<id>.json # Playthrough event logs + rationale
    └── <story-id>/
        ├── build/story.twee   # compiled Twee 3 source
        ├── build/story.html   # standalone playable artifact
        └── graph.json         # passage graph + reachability
```

Storygen consumes the world package directly — no conversion step. See [Record Layouts](record-layouts.md) for both supported layouts.

## CLI

```bash
storygen init <world> --story-id <id> --title "..." --premise "..."
storygen add-passage <world> <story-id> --title "..." --body "..." --choices '[...]'
storygen validate <world> <story-id>       # graph validation
storygen compile <world> <story-id>        # Twee + lint + tweego -> HTML
storygen lint <world> <story-id>           # standalone Twee lint
storygen playtest <world> <story-id> --suite --seed 42
storygen graph <world> <story-id>
```

## Relationship to Worldgen

Storygen is a consumer, not a replacement. Worldgen remains the source of canonical truth: ingestion, reconciliation, characterization, and navigation all live there. Storygen adds the narrative layer on top — and its passage `world_refs` are validated against Worldgen's canonical records, so a story scene that cites a character that doesn't exist in the world fails validation.

The full architectural rationale lives in Worldgen's [Narrative Universe Engine exploration](https://zloeber.github.io/worldgen/development/exploration-narrative-universe-engine/).

## Status

- **Engine:** complete. 32 tests passing. Ruff clean.
- **Content:** The Salt Marsh v2 (52 passages, 7 endings), agent-playtested across three runs.
- **Next:** `story.context` / `story.outline` / `story.passage` Worldgen recipes; `worldgen stories list` CLI; headless-browser artifact validation.