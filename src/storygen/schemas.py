"""Record schemas for Story, Passage, Playthrough."""

from __future__ import annotations

STORY_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["id", "kind", "contract_version", "created_at", "status", "title", "premise"],
    "properties": {
        "id": {"type": "string", "minLength": 1},
        "kind": {"const": "Story"},
        "contract_version": {"const": "1.0.0"},
        "created_at": {"type": "string", "format": "date-time"},
        "updated_at": {"type": "string", "format": "date-time"},
        "status": {
            "enum": ["draft", "outlining", "writing", "review", "accepted", "compiled", "archived"]
        },
        "title": {"type": "string", "minLength": 1},
        "premise": {"type": "string", "minLength": 1},
        "themes": {"type": "array", "items": {"type": "string"}},
        "world_entity_ids": {"type": "array", "items": {"type": "string"}},
        "target_format": {"type": "string", "default": "sugarcube-2"},
        "start_passage_id": {"type": ["string", "null"]},
    },
    "additionalProperties": True,
}

PASSAGE_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["id", "kind", "contract_version", "story_id", "status", "title", "body_markdown"],
    "properties": {
        "id": {"type": "string", "minLength": 1},
        "kind": {"const": "Passage"},
        "contract_version": {"const": "1.0.0"},
        "created_at": {"type": "string", "format": "date-time"},
        "updated_at": {"type": "string", "format": "date-time"},
        "status": {"enum": ["proposed", "accepted", "rejected", "compiled"]},
        "story_id": {"type": "string", "minLength": 1},
        "title": {"type": "string", "minLength": 1},
        "body_markdown": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "is_start": {"type": "boolean", "default": False},
        "is_ending": {"type": "boolean", "default": False},
        "choices": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["text", "target"],
                "properties": {
                    "text": {"type": "string", "minLength": 1},
                    "target": {"type": "string", "minLength": 1},
                    "conditions": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "flag": {"type": "string"},
                                "item": {"type": "string"},
                                "op": {
                                    "enum": [
                                        "is_true", "is_false", "has",
                                        "has_not", "equals", "not_equals"
                                    ]
                                },
                                "value": {},
                            },
                        },
                    },
                    "effects": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "set_flag": {"type": "string"},
                                "value": {},
                                "add_item": {"type": "string"},
                                "remove_item": {"type": "string"},
                                "set_rel": {
                                    "type": "object",
                                    "properties": {
                                        "character": {"type": "string"},
                                        "trait": {"type": "string"},
                                        "delta": {"type": "number"},
                                    },
                                },
                            },
                        },
                    },
                    "world_refs": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "world_refs": {"type": "array", "items": {"type": "string"}},
        "evidence_ids": {"type": "array", "items": {"type": "string"}},
        "provenance": {
            "type": "object",
            "properties": {
                "recipe_execution_id": {"type": "string"},
                "world_context_id": {"type": "string"},
                "generated_by": {"type": "string"},
            },
        },
    },
    "additionalProperties": True,
}

PLAYTHROUGH_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["id", "kind", "contract_version", "story_id", "personality", "events"],
    "properties": {
        "id": {"type": "string", "minLength": 1},
        "kind": {"const": "Playthrough"},
        "contract_version": {"const": "1.0.0"},
        "created_at": {"type": "string", "format": "date-time"},
        "story_id": {"type": "string", "minLength": 1},
        "personality": {"type": "string"},
        "events": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["passage_id", "timestamp"],
                "properties": {
                    "passage_id": {"type": "string"},
                    "choice_index": {"type": ["integer", "null"]},
                    "timestamp": {"type": "string", "format": "date-time"},
                    "state_snapshot": {"type": "object"},
                    "rationale": {
                        "type": "object",
                        "properties": {
                            "strategy": {"type": "string"},
                            "scored_choices": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "index": {"type": "integer"},
                                        "text": {"type": "string"},
                                        "target": {"type": "string"},
                                        "score": {"type": "number"},
                                        "reasons": {"type": "array", "items": {"type": "string"}},
                                    },
                                },
                            },
                            "chosen": {"type": "integer"},
                            "summary": {"type": "string"},
                        },
                    },
                },
            },
        },
        "final_flags": {"type": "object"},
        "final_inventory": {"type": "array", "items": {"type": "string"}},
        "ending_id": {"type": ["string", "null"]},
        "completed_at": {"type": ["string", "null"], "format": "date-time"},
    },
    "additionalProperties": True,
}

RECORD_SCHEMAS = {
    "Story": STORY_SCHEMA,
    "Passage": PASSAGE_SCHEMA,
    "Playthrough": PLAYTHROUGH_SCHEMA,
}
