# Storygen

[![GitHub Pages](https://img.shields.io/badge/docs-zloeber.github.io%2Fstorygen-blue)](https://zloeber.github.io/storygen/)
[![Play The Salt Marsh](https://img.shields.io/badge/▶_play-The_Salt_Marsh-green)](https://zloeber.github.io/storygen/salt-marsh/story.html)

Narrative universe engine: Worldgen-powered branching interactive fiction.

**[Documentation](https://zloeber.github.io/storygen/)** · **[▶ Play The Salt Marsh](https://zloeber.github.io/storygen/salt-marsh/story.html)** · **[Worldgen](https://github.com/zloeber/worldgen)**

Storygen turns Worldgen world packages into playable interactive fiction. Stories live as first-class artifacts nested inside world packages, with their own record types, provenance, playthrough state, and recipe execution history. The first output target is Twine 2 / SugarCube 2 / Twee 3; the architecture is format-agnostic.

## Architecture

```
<world>/
  world.json, entities/, assertions/, ...     # canonical world truth
  stories/
    <story-id>/
      story.json                # Story record: premise, themes, world refs
      outline.json              # beats/arcs (proposal-governed)
      passages/
        <passage-id>.json       # Passage records: body, choices, conditions, effects
      graph.json                # derived passage graph (rebuildable)
      playthroughs/
        <run-id>.json           # decision events + derived state snapshot
      build/
        story.twee              # generated Twee 3 source
        story.html              # standalone playable export
```

### Record types

- **Story** — a narrative artifact bound to a world. References world entities by id; never mutates them.
- **Passage** — one node in the story graph. Body (markdown), choices (text, target, conditions, effects), provenance (world_refs, recipe execution).
- **Playthrough** — an append-only event log of decisions plus derived state (flags, inventory, ending). Deterministic replay.

### Condition/effect DSL

Tiny, deterministic, compiles directly to SugarCube `$flags`/`$inventory`:

- Conditions: `{"flag": "knows_fire", "op": "is_true"}`, `{"item": "lantern", "op": "has"}`
- Effects: `{"set_flag": "pressed_keeper", "value": true}`, `{"add_item": "chapel_key"}`, `{"set_rel": {"character": "tomas", "trait": "trust", "delta": 1}}`

### Pipeline

1. `story.init` — create story record
2. `story.context` — compile bounded world context (reuses worldgen `compile_context`)
3. `story.outline` — generate beats (model-assisted, proposal)
4. `story.passage` — generate passages incrementally (per-passage content hash)
5. `story.validate` — deterministic graph checks (dangling targets, unreachable passages, undeclared flags)
6. `story.compile` — emit Twee 3 → standalone HTML via tweego
7. `story.playtest` — deterministic traversal with personality strategies; coverage report

## Quick start

```bash
# Install tweego (one-time)
curl -sL https://github.com/tmedwards/tweego/releases/download/v2.1.1/tweego-2.1.1-linux-x64.zip -o /tmp/tweego.zip
unzip -o /tmp/tweego.zip -d /tmp/tweego-extract
cp /tmp/tweego-extract/tweego ~/.local/bin/
chmod +x ~/.local/bin/tweego
mkdir -p ~/.local/share/tweego
cp -r /tmp/tweego-extract/storyformats ~/.local/share/tweego/
export TWEEGO_PATH=~/.local/share/tweego/storyformats

# Build a story
uv run storygen init ./my-world --title "The Salt Marsh" --premise "..."
uv run storygen compile ./my-world/stories/salt-marsh
uv run storygen playtest ./my-world/stories/salt-marsh --personality cautious
```

## Relationship to Worldgen

Storygen is a consumer of [Worldgen](https://github.com/zloeber/worldgen)'s record substrate. It adds:
- Three new record kinds (Story, Passage, Playthrough) under `stories/` — now first-class Worldgen record kinds (worldgen PR #42)
- A deterministic passage graph validator
- A Twee 3 emitter + SugarCube runtime preamble
- A deterministic Twee artifact linter (catches undefined widgets, dangling links, unbalanced macros before runtime)
- A playtest runner with five personality strategies (cautious, exploratory, suspicious, chaotic, completionist), recording per-choice rationale (scored choices, reasons, summary) in every playthrough event

It does not replace Worldgen's ingestion, reconciliation, or navigation. Stories reference world entities; worldgen remains the source of canonical truth.

### Record layouts

Storygen reads both layouts:

- **Worldgen-native (flat):** `stories/<story-id>.json` + `stories/passages/*.json` + `stories/playthroughs/*.json` — the canonical worldgen contract. Passages are filtered by `story_id`.
- **Storygen-native (nested):** `stories/<story-id>/{story.json, passages/, playthroughs/, build/, graph.json}` — build artifacts always live nested regardless of record layout.

`init` creates the nested layout; any world package with the flat layout works without conversion.

The full architectural rationale — why stories fit Worldgen's model, the record design, the recipe workflow, and the roadmap — lives in the [Narrative Universe Engine exploration report](https://zloeber.github.io/worldgen/development/exploration-narrative-universe-engine/).

## Example: The Salt Marsh

A complete 62-passage choose-your-own-adventure built with the engine: a census worker arrives in a drowning village where an Archivist filed himself into the parish records and the marsh keeps what it's given. Seven endings, state-gated branches, relationship tracking, and a deterministic playtest suite. Build scripts in `scripts/build_salt_marsh_v2.py`; agent playtest reports in `docs/`.

## Status

- **Engine:** complete. Record schemas, graph builder, validator (incl. selection-path integrity: `ending_with_choices`, `ending_hub_from_endings`), Twee/SugarCube compiler, artifact linter, playtest engine, worldgen grounding bridge (`ground`), CLI (`init`, `show`, `add-passage`, `accept-all`, `validate`, `compile`, `lint`, `playtest`, `graph`, `ground`). 56 tests passing.
- **Content:** The Salt Marsh v2 (62 passages, 7 endings + terminus hub). Agent playtested across five personalities and 10 seeds; grounding via `storygen ground` (bootstrap, context package, ref grounding, reconciliation).
- **Next:** worldgen record-kind integration, model-assisted generation recipes (`story.context`, `story.outline`, `story.passage`), headless-browser artifact validation.