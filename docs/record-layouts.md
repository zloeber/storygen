# Record Layouts

Storygen supports two record layouts. Both are read natively; no conversion step is required.

## Worldgen-native (flat)

The canonical Worldgen contract. Records live at world level:

```
<world>/stories/
  <story-id>.json          # Story record
  passages/
    <passage-id>.json      # Passage records (story_id field links them)
  playthroughs/
    <playthrough-id>.json  # Playthrough event logs
```

Passages from all stories share `stories/passages/`; storygen filters by the `story_id` recorded in each passage. This is the layout `worldgen validate_world` enforces and `worldgen navigate` addresses (`story/<id>`, `passage/<id>`, `playthrough/<id>`).

## Storygen-native (nested)

Created by `storygen init`. Everything for one story lives together:

```
<world>/stories/<story-id>/
  story.json               # Story record
  passages/<passage-id>.json
  playthroughs/<playthrough-id>.json
  build/
    story.twee             # compiled Twee 3 source
    story.html             # standalone playable artifact
  graph.json               # passage graph + reachability
```

Build artifacts (`build/`, `graph.json`) always live in the nested directory regardless of which record layout the world uses.

## Resolution rules

- `load_story` checks `stories/<story-id>/story.json` first, then `stories/<story-id>.json`.
- `load_passages` checks the nested `passages/` dir first, then falls back to world-level `stories/passages/` filtered by `story_id`.
- `save_story` / `save_passage` write to whichever layout the story already uses; new stories default to nested.

## Referential integrity

When the world is validated with `worldgen validate_world` (Worldgen PR #42+), story records participate in full referential integrity checking:

| Reference | Must resolve to |
|---|---|
| `Story.world_entity_ids` | canonical Entity records |
| `Passage.story_id` | the Story record |
| `Passage.world_refs` (record + per-choice) | any canonical record |
| `Passage.evidence_ids` | Evidence records |
| `Playthrough.story_id` | the Story record |

This means a story scene that cites a character, location, or artifact that doesn't exist in the world fails validation — provenance is a graph edge, not a string.