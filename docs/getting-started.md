# Getting Started

## Install

```bash
git clone https://github.com/zloeber/storygen
cd storygen
uv sync
```

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/). For HTML compilation you also need [tweego](https://www.tweego.io/) v2.1.1+ with the SugarCube 2 story format:

```bash
# tweego binary
curl -L https://github.com/tweego/tweego/releases/download/v2.1.1/tweego-2.1.1-linux-x64.zip -o tweego.zip
unzip tweego.zip -d ~/.local/bin/

# story formats
mkdir -p ~/.local/share/tweego
unzip -q tweego.zip -d ~/.local/share/tweego
export TWEEGO_PATH=~/.local/share/tweego/storyformats
```

## Create a story

```bash
storygen init /path/to/world --story-id my-story \
  --title "My Story" \
  --premise "A lighthouse keeper finds a letter that shouldn't exist." \
  --themes "isolation,secrets"
```

This creates the nested story layout under `<world>/stories/my-story/`.

## Add passages

```bash
storygen add-passage /path/to/world my-story \
  --passage-id p-arrival \
  --title "Arrival" \
  --body "The boat docks at midnight." \
  --is-start \
  --choices '[
    {"text": "Go to the lighthouse", "target": "p-light"},
    {"text": "Read the letter first", "target": "p-letter",
     "effects": [{"set_flag": "read_first", "value": true}]}
  ]'
```

Choices support:

- `conditions` — gate a choice on flags or items (`is_true`, `is_false`, `has`, `has_not`, `equals`, `not_equals`)
- `effects` — mutate state (`set_flag`, `add_item`, `remove_item`, `set_rel` for character relationships)
- `world_refs` — cite Worldgen entity/assertion IDs this scene is grounded in

## Validate, compile, playtest

```bash
storygen validate /path/to/world my-story    # graph check
storygen compile /path/to/world my-story     # -> build/story.html
storygen playtest /path/to/world my-story --suite --seed 42
```

## Worldgen integration

If your world package already has `stories/` records in Worldgen's native flat layout (`stories/<story-id>.json` + `stories/passages/`), storygen reads them directly — no conversion. See [Record Layouts](record-layouts.md).

Passage `world_refs` are validated against the world's canonical records by `worldgen validate_world`: a scene citing `e-tomas` fails if the world has no entity with that ID.