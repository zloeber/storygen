"""Tests for the worldgen story-grounding bridge."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from storygen.core import utc_now, write_json
from storygen.worldgen_bridge import (
    _lead_entity,
    _ref_exists,
    ground_story,
    resolve_worldgen_src,
)

WORLDGEN_SRC = os.environ.get(
    "WORLDGEN_SRC",
    "/home/zloeber/Projects/zachs-assistant/.metagit/worldgen/worldgen/src",
)

pytestmark = pytest.mark.skipif(
    not Path(WORLDGEN_SRC).is_dir(),
    reason="worldgen source tree not available (set WORLDGEN_SRC)",
)


@pytest.fixture
def grounded_world(tmp_path: Path) -> Path:
    """A minimal worldgen world with one entity, one assertion, one relationship."""
    w = tmp_path / "world"
    w.mkdir()
    write_json(w / "world.json", {
        "id": "bridge-world",
        "kind": "World",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "active",
        "name": "Bridge World",
        "description": "World for bridge tests",
    })
    (w / "entities").mkdir()
    write_json(w / "entities" / "e-lighthouse.json", {
        "id": "e-lighthouse",
        "kind": "Entity",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "active",
        "label": "The Lighthouse",
        "aliases": ["the light"],
        "entity_type": "location",
        "summary": "A lighthouse that keeps its own hours.",
    })
    (w / "entities" / "e-keeper.json", )
    write_json(w / "entities" / "e-keeper.json", {
        "id": "e-keeper",
        "kind": "Entity",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "active",
        "label": "The Keeper",
        "aliases": [],
        "entity_type": "character",
        "summary": "Keeps the light. Keeps the secret.",
    })
    (w / "evidence").mkdir()
    write_json(w / "evidence" / "ev-log.json", {
        "id": "ev-log",
        "kind": "Evidence",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "recorded",
        "source_id": "src-bridge",
        "source_reference": "story:bridge/p-start",
        "excerpt": "The light went out on a Tuesday.",
        "observed_at": utc_now(),
    })
    (w / "assertions").mkdir()
    write_json(w / "assertions" / "a-light-out.json", {
        "id": "a-light-out",
        "kind": "Assertion",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "accepted",
        "subject_entity_id": "e-lighthouse",
        "predicate": "went_out_on",
        "object_text": "a Tuesday",
        "evidence_ids": ["ev-log"],
        "interpretation_level": "source_claim",
        "source_id": "src-bridge",
    })
    (w / "relationships").mkdir()
    write_json(w / "relationships" / "r-keeper-light.json", {
        "id": "r-keeper-light",
        "kind": "Relationship",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "accepted",
        "from_entity_id": "e-keeper",
        "to_entity_id": "e-lighthouse",
        "relationship_type": "keeps",
        "relationship_basis": "explicit",
        "evidence_ids": ["ev-log"],
    })
    (w / "stories" / "bridge-story").mkdir(parents=True)
    write_json(w / "stories" / "bridge-story" / "story.json", {
        "id": "bridge-story",
        "kind": "Story",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "draft",
        "title": "The Light Goes Out",
        "premise": "A keeper's last night.",
        "themes": [],
        "world_entity_ids": ["e-lighthouse", "e-keeper"],
        "target_format": "sugarcube-2",
        "start_passage_id": None,
    })
    spath = w / "stories" / "bridge-story"
    (spath / "passages").mkdir()
    write_json(spath / "passages" / "p-start.json", {
        "id": "p-start",
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": "bridge-story",
        "status": "accepted",
        "title": "Start",
        "body_markdown": "The light goes out.",
        "is_start": True,
        "is_ending": False,
        "choices": [{"text": "Climb", "target": "p-top"}],
        "world_refs": ["e-lighthouse", "e-keeper", "e-ghost"],
    })
    write_json(spath / "passages" / "p-top.json", {
        "id": "p-top",
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": "bridge-story",
        "status": "accepted",
        "title": "Top",
        "body_markdown": "At the top.",
        "is_start": False,
        "is_ending": True,
        "choices": [],
        "world_refs": ["e-lighthouse"],
    })
    return w


class TestGroundStory:
    def test_grounded_and_ungrounded_refs(self, grounded_world: Path):
        report = ground_story(grounded_world, "bridge-story")
        assert report.worldgen_available
        assert "e-lighthouse" in report.grounded_refs
        assert "e-keeper" in report.grounded_refs
        assert "e-ghost" in report.ungrounded_refs
        assert any("e-ghost" in issue for issue in report.issues)

    def test_context_package_anchored_at_lead_entity(self, grounded_world: Path):
        report = ground_story(grounded_world, "bridge-story")
        assert report.context_package is not None
        assert report.context_package["anchor"] == "entity/e-lighthouse"
        assert "e-lighthouse" in report.context_package["entity_ids"]
        assert report.token_estimate is not None
        assert report.token_estimate["tokens"] > 0

    def test_reconciliation_runs(self, grounded_world: Path):
        report = ground_story(grounded_world, "bridge-story")
        assert report.reconciliation is not None
        assert report.reconciliation["proposal_count"] >= 0

    def test_lead_entity_prefers_existing(self, grounded_world: Path):
        assert _lead_entity(grounded_world, ["e-ghost", "e-lighthouse"]) == "e-lighthouse"
        assert _lead_entity(grounded_world, ["e-ghost"]) is None

    def test_ref_exists(self, grounded_world: Path):
        assert _ref_exists(grounded_world, "entity/e-lighthouse")
        assert _ref_exists(grounded_world, "a-light-out")
        assert _ref_exists(grounded_world, "r-keeper-light")
        assert not _ref_exists(grounded_world, "e-ghost")
        assert not _ref_exists(grounded_world, "a-ghost")


class TestResolveWorldgenSrc:
    def test_env_override(self, tmp_path: Path, monkeypatch):
        monkeypatch.setenv("WORLDGEN_SRC", str(tmp_path))
        assert resolve_worldgen_src() == tmp_path

    def test_falls_back_to_sibling_or_installed(self):
        # Either the sibling checkout exists or worldgen is installed;
        # resolve_worldgen_src must not raise either way.
        resolve_worldgen_src()
