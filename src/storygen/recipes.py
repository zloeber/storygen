"""Story recipes: deterministic worldgen-backed generation pipeline.

Three recipes, executed against a worldgen world package:

- ``story.context``  — compile a bounded world context for a story (delegates
  to worldgen's ``compile_context``), record the Context id on the Story.
- ``story.outline``  — derive a beat outline (proposal) from the story premise
  and the world's referenced entities. Deterministic scaffolding; model
  refinement happens outside the recipe (beats stay reviewable).
- ``story.passage``  — generate passage records from outline beats. Each beat
  becomes a Passage (status ``proposed``) with world_refs drawn from the
  story's entity set, plus choice stubs wired to the next beat. Idempotent
  per beat (passage id derived from beat id).

All three write a worldgen-shaped RecipeExecution record under
``stories/<story-id>/recipes/`` so storygen remains self-contained even when
worldgen's recipe engine doesn't know about story recipes.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from .core import (
    load_story,
    read_json,
    save_passage,
    save_story,
    stable_id,
    story_dir,
    utc_now,
    write_json,
)

RECIPE_CONTRACT_VERSION = "1.0.0"
EXECUTION_CONTRACT_VERSION = "1.0.0"

# Proposal types allowed by worldgen's Proposal schema.
_PROPOSAL_TYPE = "world_characterization"


def _load_entities(world_path: Path) -> dict[str, dict[str, Any]]:
    entities: dict[str, dict[str, Any]] = {}
    edir = world_path / "entities"
    if edir.exists():
        for f in sorted(edir.glob("*.json")):
            e = read_json(f)
            entities[e["id"]] = e
    return entities


def _recipes_dir(world_path: Path, story_id: str) -> Path:
    return story_dir(world_path, story_id) / "recipes"


def _record_execution(
    world_path: Path,
    story_id: str,
    recipe_id: str,
    inputs: dict[str, Any],
    outputs: dict[str, Any],
    status: str = "completed",
    error: str | None = None,
) -> dict[str, Any]:
    execution_id = f"story-exec-{uuid.uuid4().hex[:12]}"
    started = utc_now()
    execution = {
        "id": execution_id,
        "kind": "RecipeExecution",
        "execution_contract_version": EXECUTION_CONTRACT_VERSION,
        "recipe_id": recipe_id,
        "recipe_version": RECIPE_CONTRACT_VERSION,
        "story_id": story_id,
        "status": status,
        "started_at": started,
        "completed_at": utc_now(),
        "inputs": inputs,
        "outputs": outputs,
        "lifecycle": [
            {"step": "resolve_recipe_version", "status": "completed", "timestamp": started},
            {"step": "gather_inputs", "status": "completed", "timestamp": started},
            {
                "step": "execute_operations",
                "status": "completed" if status == "completed" else "failed",
                "timestamp": utc_now(),
            },
            {
                "step": "record_results_and_provenance",
                "status": "completed",
                "timestamp": utc_now(),
            },
        ],
        "failure": error,
        "runtime": {"agent_independent": True, "deterministic_recipe": True},
    }
    exec_path = _recipes_dir(world_path, story_id) / "executions" / f"{execution_id}.json"
    write_json(exec_path, execution)
    return execution


def _definition(
    recipe_id: str,
    name: str,
    purpose: str,
    inputs_required: list[str],
    outputs: list[str],
) -> dict[str, Any]:
    return {
        "id": recipe_id,
        "version": RECIPE_CONTRACT_VERSION,
        "name": name,
        "purpose": purpose,
        "implementation_status": "implemented",
        "inputs": {"required": inputs_required, "optional": []},
        "prerequisites": ["world package initialized", "Story record exists"],
        "outputs": outputs,
        "applicable_record_kinds": ["Story", "Passage", "Context", "Proposal", "Entity"],
        "deterministic_operations": [
            "load Story record and world entities",
            "execute recipe operations",
            "write records and RecipeExecution provenance",
        ],
        "model_assisted_operations": [],
        "validation_requirements": ["story record exists", "world package readable"],
        "evidence_and_provenance_requirements": [
            "recipe execution recorded under stories/<id>/recipes/executions/",
        ],
        "side_effects_and_mutations": [
            "writes story-scoped records only; canonical world records untouched",
        ],
        "human_review_requirements": {
            "automatic_acceptance": ["deterministic context bundles"],
            "requires_human_review": ["outline beats", "generated passages"],
        },
        "execution_metadata_requirements": ["execution id", "timestamps", "input snapshot"],
        "reproducibility": {
            "deterministic": True,
            "notes": "Given identical world state and inputs, output is deterministic.",
        },
        "depends_on": [],
    }


def ensure_story_recipe_catalog(world_path: Path, story_id: str) -> None:
    """Write story recipe definitions into the world's recipe catalog."""
    defs_dir = world_path / "recipes" / "definitions"
    defs_dir.mkdir(parents=True, exist_ok=True)
    catalog = [
        _definition(
            "story.context",
            "Story Context",
            "Compile a bounded world context for a story from its referenced entities.",
            ["story_id"],
            ["Context record", "story.context_recipe pointer on Story record"],
        ),
        _definition(
            "story.outline",
            "Story Outline",
            "Derive a beat outline proposal from the story premise and referenced entities.",
            ["story_id", "beats"],
            ["Proposal record (story outline)"],
        ),
        _definition(
            "story.passage",
            "Story Passages",
            "Generate Passage records from outline beats.",
            ["story_id"],
            ["Passage records (status proposed)"],
        ),
    ]
    for definition in catalog:
        path = defs_dir / f"{definition['id']}@{definition['version']}.json"
        if not path.exists():
            write_json(path, definition)


def run_story_context(world_path: Path, story_id: str, *, max_entities: int = 40) -> dict[str, Any]:
    """story.context: compile a world context bounded to the story's entities."""
    story = load_story(world_path, story_id)
    entity_ids = story.get("world_entity_ids") or []
    purpose = (
        f"Narrative context for story '{story.get('title', story_id)}': "
        f"{story.get('premise', '')}"
    )

    try:
        from worldgen.context import compile_context

        context = compile_context(
            world_path,
            purpose,
            entity_ids=entity_ids or None,
            max_entities=max_entities,
        )
        context_id = context["id"]
    except ImportError:
        # worldgen not installed: deterministic fallback bundle.
        entities = _load_entities(world_path)
        included = [entities[eid] for eid in entity_ids if eid in entities]
        context_id = stable_id(f"ctx-story-{story_id}")
        write_json(
            world_path / "contexts" / f"{context_id}.json",
            {
                "id": context_id,
                "kind": "Context",
                "contract_version": "1.0.0",
                "created_at": utc_now(),
                "status": "active",
                "purpose": purpose,
                "entity_ids": [e["id"] for e in included],
                "fallback": True,
            },
        )

    story["context_recipe"] = {
        "context_id": context_id,
        "recipe": "story.context",
        "run_at": utc_now(),
    }
    current_status = story.get("status", "draft")
    story["status"] = "outlining" if current_status == "draft" else current_status
    save_story(world_path, story)

    execution = _record_execution(
        world_path,
        story_id,
        "story.context",
        {"story_id": story_id, "max_entities": max_entities},
        {"context_id": context_id},
    )
    return {"context_id": context_id, "execution_id": execution["id"]}


def run_story_outline(
    world_path: Path,
    story_id: str,
    beats: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """story.outline: derive a beat outline proposal.

    ``beats`` is a list of {"title", "summary", "world_refs"?} dicts. When
    omitted, a deterministic scaffold is derived from the premise: arrival,
    investigation, confrontation, resolution — each anchored to referenced
    entities when available.
    """
    story = load_story(world_path, story_id)
    entities = _load_entities(world_path)
    entity_ids = [eid for eid in story.get("world_entity_ids", []) if eid in entities]

    if beats is None:
        beats = _scaffold_beats(story, entities)

    # Validate beats reference known entities.
    unknown: list[str] = []
    for beat in beats:
        for ref in beat.get("world_refs", []):
            if ref not in entities:
                unknown.append(ref)
    if unknown:
        raise ValueError(f"outline references unknown world entities: {sorted(set(unknown))}")

    proposal_id = stable_id(f"proposal-outline-{story_id}")
    write_json(
        world_path / "proposals" / f"{proposal_id}.json",
        {
            "id": proposal_id,
            "kind": "Proposal",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "status": "proposed",
            "title": f"Story outline: {story.get('title', story_id)}",
            "proposal_type": _PROPOSAL_TYPE,
            "approach": "story_outline_scaffold",
            "evidence_ids": [],
            "body": {
                "story_id": story_id,
                "beats": beats,
                "world_entity_ids": entity_ids,
            },
        },
    )

    story["outline_recipe"] = {
        "proposal_id": proposal_id,
        "recipe": "story.outline",
        "run_at": utc_now(),
    }
    save_story(world_path, story)

    execution = _record_execution(
        world_path,
        story_id,
        "story.outline",
        {"story_id": story_id, "beats": beats},
        {"proposal_id": proposal_id, "beat_count": len(beats)},
    )
    return {"proposal_id": proposal_id, "beat_count": len(beats), "execution_id": execution["id"]}


def _scaffold_beats(
    story: dict[str, Any],
    entities: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Deterministic four-beat scaffold from premise + referenced entities."""
    title = story.get("title", "Untitled")
    premise = story.get("premise", "")
    refs = story.get("world_entity_ids", [])
    chars = [
        entities[e].get("label", e)
        for e in refs
        if entities.get(e, {}).get("entity_type") == "character"
    ]
    places = [
        entities[e].get("label", e)
        for e in refs
        if entities.get(e, {}).get("entity_type") == "location"
    ]

    anchor = chars[0] if chars else (places[0] if places else "the world")
    place = places[0] if places else anchor

    return [
        {
            "title": f"Arrival at {place}",
            "summary": f"Opening beat of '{title}': the protagonist arrives; {premise[:200]}",
            "world_refs": refs[:2],
        },
        {
            "title": f"Meeting {anchor}",
            "summary": (
                f"Investigation beat: the protagonist encounters {anchor} "
                "and the central tension surfaces."
            ),
            "world_refs": [
                e for e in refs if entities.get(e, {}).get("entity_type") == "character"
            ][:2],
        },
        {
            "title": "The Reckoning",
            "summary": "Confrontation beat: the story's central choice is forced.",
            "world_refs": refs[:3],
        },
        {
            "title": "What Remains",
            "summary": "Resolution beat: consequences settle; the world is left changed.",
            "world_refs": refs[-2:] if len(refs) >= 2 else refs,
        },
    ]


def run_story_passages(world_path: Path, story_id: str) -> dict[str, Any]:
    """story.passage: materialize outline beats as Passage records.

    Reads the latest story.outline proposal for the story. Each beat becomes
    a passage (id derived from beat index + story id, so re-running is
    idempotent). Choice stubs chain beats together; the final beat is an
    ending. Passages are written with status ``proposed`` for human review.
    """
    story = load_story(world_path, story_id)
    outline = story.get("outline_recipe", {}).get("proposal_id")
    if not outline:
        raise ValueError(f"story '{story_id}' has no outline; run story.outline first")

    proposal = read_json(world_path / "proposals" / f"{outline}.json")
    beats = proposal["body"]["beats"]
    if not beats:
        raise ValueError("outline proposal contains no beats")

    entities = _load_entities(world_path)
    created: list[str] = []
    start_id: str | None = story.get("start_passage_id")

    for i, beat in enumerate(beats):
        is_last = i == len(beats) - 1
        passage_id = f"p-{story_id}-{i + 1:02d}"
        existing = _find_passage(world_path, story_id, passage_id)
        if existing:
            created.append(passage_id)
            continue

        body = beat.get("summary", "")
        choices: list[dict[str, Any]] = []
        if not is_last:
            next_id = f"p-{story_id}-{i + 2:02d}"
            choices.append({
                "text": f"Continue to {beats[i + 1].get('title', 'next')}",
                "target": next_id,
                "world_refs": beat.get("world_refs", []),
            })

        passage = {
            "id": passage_id,
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": story_id,
            "status": "proposed",
            "title": beat.get("title", f"Beat {i + 1}"),
            "body_markdown": body,
            "tags": ["recipe-generated"],
            "is_start": i == 0 and start_id is None,
            "is_ending": is_last,
            "choices": choices,
            "world_refs": [r for r in beat.get("world_refs", []) if r in entities],
            "provenance": {
                "recipe_execution_id": None,  # filled below
                "world_context_id": story.get("context_recipe", {}).get("context_id"),
                "generated_by": "story.passage",
            },
        }
        save_passage(story_dir(world_path, story_id), passage)
        created.append(passage_id)
        if passage["is_start"]:
            start_id = passage_id

    if start_id and story.get("start_passage_id") != start_id:
        story["start_passage_id"] = start_id
        story["status"] = "writing"
        save_story(world_path, story)

    execution = _record_execution(
        world_path,
        story_id,
        "story.passage",
        {"story_id": story_id, "proposal_id": outline},
        {"passage_ids": created, "count": len(created)},
    )
    return {"passage_ids": created, "count": len(created), "execution_id": execution["id"]}


def _find_passage(world_path: Path, story_id: str, passage_id: str) -> dict[str, Any] | None:
    """Look up a passage by id across both layouts."""
    nested = story_dir(world_path, story_id) / "passages" / f"{passage_id}.json"
    if nested.exists():
        return read_json(nested)
    flat = world_path / "stories" / "passages" / f"{passage_id}.json"
    if flat.exists():
        return read_json(flat)
    return None


def run_recipe(
    world_path: Path,
    recipe_id: str,
    story_id: str,
    inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Dispatch a story recipe. Mirrors worldgen's run_recipe contract."""
    inputs = inputs or {}
    ensure_story_recipe_catalog(world_path, story_id)
    if recipe_id == "story.context":
        return run_story_context(world_path, story_id, max_entities=inputs.get("max_entities", 40))
    if recipe_id == "story.outline":
        return run_story_outline(world_path, story_id, beats=inputs.get("beats"))
    if recipe_id == "story.passage":
        return run_story_passages(world_path, story_id)
    raise ValueError(f"unknown story recipe: {recipe_id}")
