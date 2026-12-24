"""Tests for storygen core, validate, compile, playtest, and lint."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from storygen.compile import _compile_condition, _compile_effects, _escape_twee, compile_twee
from storygen.core import (
    build_graph,
    load_passages,
    load_story,
    save_passage,
    save_story,
    stable_id,
    utc_now,
    write_json,
)
from storygen.lint import lint_twee
from storygen.playtest import (
    STRATEGIES,
    PlaytestState,
    _apply_effects,
    _eval_condition,
    run_personality_suite,
    run_playtest,
)
from storygen.validate import validate_story


@pytest.fixture
def world(tmp_path: Path) -> Path:
    """Create a minimal world package with a story."""
    w = tmp_path / "world"
    w.mkdir()
    write_json(w / "world.json", {
        "id": "test-world",
        "kind": "World",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "active",
        "name": "Test World",
        "description": "A test world",
    })
    (w / "stories" / "test-story").mkdir(parents=True)
    write_json(w / "stories" / "test-story" / "story.json", {
        "id": "test-story",
        "kind": "Story",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "draft",
        "title": "Test Story",
        "premise": "A test premise",
        "themes": [],
        "world_entity_ids": [],
        "target_format": "sugarcube-2",
        "start_passage_id": None,
    })
    (w / "stories" / "test-story" / "passages").mkdir()
    (w / "stories" / "test-story" / "playthroughs").mkdir()
    (w / "stories" / "test-story" / "build").mkdir()
    return w


@pytest.fixture
def story_with_passages(world: Path) -> Path:
    """World with a minimal playable story: start -> middle -> ending."""
    spath = world / "stories" / "test-story"

    # Start
    write_json(spath / "passages" / "p-start.json", {
        "id": "p-start",
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": "test-story",
        "status": "accepted",
        "title": "Start",
        "body_markdown": "You begin.",
        "is_start": True,
        "is_ending": False,
        "choices": [
            {
                "text": "Go left",
                "target": "p-left",
                "effects": [{"set_flag": "went_left", "value": True}],
            },
            {
                "text": "Go right",
                "target": "p-right",
                "effects": [{"set_flag": "went_right", "value": True}],
            },
        ],
    })

    # Left branch
    write_json(spath / "passages" / "p-left.json", {
        "id": "p-left",
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": "test-story",
        "status": "accepted",
        "title": "Left Path",
        "body_markdown": "You went left.",
        "is_start": False,
        "is_ending": False,
        "choices": [
            {
                "text": "Continue",
                "target": "p-ending-left",
                "effects": [{"add_item": "left_token"}],
            },
        ],
    })

    # Right branch
    write_json(spath / "passages" / "p-right.json", {
        "id": "p-right",
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": "test-story",
        "status": "accepted",
        "title": "Right Path",
        "body_markdown": "You went right.",
        "is_start": False,
        "is_ending": False,
        "choices": [
            {
                "text": "Continue",
                "target": "p-ending-right",
                "effects": [{"add_item": "right_token"}],
            },
        ],
    })

    # Endings
    write_json(spath / "passages" / "p-ending-left.json", {
        "id": "p-ending-left",
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": "test-story",
        "status": "accepted",
        "title": "Left Ending",
        "body_markdown": "The left ending.",
        "is_start": False,
        "is_ending": True,
        "choices": [],
    })

    write_json(spath / "passages" / "p-ending-right.json", {
        "id": "p-ending-right",
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": "test-story",
        "status": "accepted",
        "title": "Right Ending",
        "body_markdown": "The right ending.",
        "is_start": False,
        "is_ending": True,
        "choices": [],
    })

    # Update story
    story = load_story(world, "test-story")
    story["start_passage_id"] = "p-start"
    story["status"] = "writing"
    save_story(world, story)

    return world


class TestCore:
    def test_stable_id_format(self):
        sid = stable_id("p")
        assert sid.startswith("p-")
        assert len(sid) == 14  # p- + 12 hex

    def test_load_save_story(self, world: Path):
        story = load_story(world, "test-story")
        assert story["title"] == "Test Story"
        story["title"] = "Renamed"
        save_story(world, story)
        assert load_story(world, "test-story")["title"] == "Renamed"

    def test_load_passages(self, story_with_passages: Path):
        passages = load_passages(story_with_passages / "stories" / "test-story")
        assert len(passages) == 5
        assert "p-start" in passages
        assert passages["p-start"]["is_start"] is True

    def test_build_graph(self, story_with_passages: Path):
        spath = story_with_passages / "stories" / "test-story"
        graph = build_graph(spath)
        assert graph["start_passage_id"] == "p-start"
        assert graph["passage_count"] == 5
        assert "p-start" in graph["reachable"]
        assert "p-ending-left" in graph["reachable"]
        assert "p-ending-right" in graph["reachable"]
        assert len(graph["endings"]) == 2
        assert len(graph["edges"]) == 4  # 2 from start, 1 from each branch


class TestValidate:
    def test_valid_story(self, story_with_passages: Path):
        report = validate_story(story_with_passages, "test-story")
        assert report.ok
        assert len(report.errors) == 0

    def test_dangling_target(self, world: Path):
        spath = world / "stories" / "test-story"
        write_json(spath / "passages" / "p-start.json", {
            "id": "p-start",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Start",
            "body_markdown": "Start.",
            "is_start": True,
            "is_ending": False,
            "choices": [{"text": "Nowhere", "target": "p-nonexistent"}],
        })
        report = validate_story(world, "test-story")
        assert not report.ok
        assert any(i.code == "dangling_target" for i in report.errors)

    def test_no_start(self, world: Path):
        spath = world / "stories" / "test-story"
        write_json(spath / "passages" / "p-orphan.json", {
            "id": "p-orphan",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Orphan",
            "body_markdown": "Orphan.",
            "is_start": False,
            "is_ending": False,
            "choices": [],
        })
        report = validate_story(world, "test-story")
        assert any(i.code == "no_start" for i in report.errors)

    def test_undeclared_flag(self, world: Path):
        spath = world / "stories" / "test-story"
        write_json(spath / "passages" / "p-start.json", {
            "id": "p-start",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Start",
            "body_markdown": "Start.",
            "is_start": True,
            "is_ending": False,
            "choices": [
                {
                    "text": "A",
                    "target": "p-end",
                    "conditions": [{"flag": "magic_flag", "op": "is_true"}],
                },
            ],
        })
        write_json(spath / "passages" / "p-end.json", {
            "id": "p-end",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "End",
            "body_markdown": "End.",
            "is_start": False,
            "is_ending": True,
            "choices": [],
        })
        report = validate_story(world, "test-story")
        assert any(i.code == "undeclared_flag" for i in report.warnings)

    def test_ending_with_choices(self, world: Path):
        """An ending passage with choices has selection paths the engine can never render."""
        spath = world / "stories" / "test-story"
        write_json(spath / "passages" / "p-start.json", {
            "id": "p-start",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Start",
            "body_markdown": "Start.",
            "is_start": True,
            "is_ending": False,
            "choices": [{"text": "Go", "target": "p-ending"}],
        })
        write_json(spath / "passages" / "p-ending.json", {
            "id": "p-ending",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Ending",
            "body_markdown": "Ending.",
            "is_start": False,
            "is_ending": True,
            "choices": [{"text": "The End", "target": "p-hub"}],
        })
        write_json(spath / "passages" / "p-hub.json", {
            "id": "p-hub",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Hub",
            "body_markdown": "Hub.",
            "is_start": False,
            "is_ending": False,
            "choices": [{"text": "Play again", "target": "p-start"}],
        })
        report = validate_story(world, "test-story")
        assert any(i.code == "ending_with_choices" for i in report.errors)

    def test_ending_only_reachable_from_endings(self, world: Path):
        """A passage whose only inbound edges come from endings is unreachable in practice."""
        spath = world / "stories" / "test-story"
        write_json(spath / "passages" / "p-start.json", {
            "id": "p-start",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Start",
            "body_markdown": "Start.",
            "is_start": True,
            "is_ending": False,
            "choices": [{"text": "Go", "target": "p-branch"}],
        })
        write_json(spath / "passages" / "p-branch.json", {
            "id": "p-branch",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Branch",
            "body_markdown": "Branch.",
            "is_start": False,
            "is_ending": False,
            "choices": [{"text": "End it", "target": "p-end-a"}],
        })
        write_json(spath / "passages" / "p-end-a.json", {
            "id": "p-end-a",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "End A",
            "body_markdown": "End A.",
            "is_start": False,
            "is_ending": True,
            "choices": [{"text": "The End", "target": "p-hub"}],
        })
        write_json(spath / "passages" / "p-hub.json", {
            "id": "p-hub",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "test-story",
            "status": "accepted",
            "title": "Hub",
            "body_markdown": "Hub.",
            "is_start": False,
            "is_ending": True,
            "choices": [],
        })
        report = validate_story(world, "test-story")
        # p-hub is an ending whose only inbound edge comes from p-end-a (an ending)
        assert any(i.code == "ending_hub_from_endings" for i in report.errors)


class TestCompile:
    def test_escape_twee(self):
        assert _escape_twee("hello [world]") == "hello (world)"
        assert _escape_twee("<tag>") == "(tag)"

    def test_compile_condition(self):
        assert "$flags['x']" == _compile_condition({"flag": "x", "op": "is_true"})
        assert "!$flags['x']" == _compile_condition({"flag": "x", "op": "is_false"})
        assert "$inventory.includes('key')" == _compile_condition({"item": "key", "op": "has"})

    def test_compile_effects(self):
        result = _compile_effects([{"set_flag": "done", "value": True}])
        assert "$flags['done']" in result
        assert "true" in result

    def test_compile_effects_item_escaping(self):
        result = _compile_effects([{"add_item": "ezra's book"}])
        assert "ezra\\'s book" in result
        # Inline macro, not a widget call (SC2.30 doesn't bind _args in body position)
        assert "<<run" in result
        assert "$inventory.push" in result
        assert "sgAddItem" not in result

    def test_compile_twee(self, story_with_passages: Path):
        twee_path = compile_twee(story_with_passages, "test-story")
        assert twee_path.exists()
        content = twee_path.read_text()
        assert ":: StoryTitle" in content
        assert ":: Start" in content
        assert ":: Left Ending" in content
        assert "sugarcube-2" in content


class TestPlaytest:
    def test_eval_condition(self):
        state = PlaytestState(flags={"x": True}, inventory=["key"])
        assert _eval_condition({"flag": "x", "op": "is_true"}, state)
        assert not _eval_condition({"flag": "x", "op": "is_false"}, state)
        assert _eval_condition({"item": "key", "op": "has"}, state)
        assert not _eval_condition({"item": "sword", "op": "has"}, state)

    def test_apply_effects(self):
        state = PlaytestState()
        _apply_effects([
            {"set_flag": "done", "value": True},
            {"add_item": "torch"},
            {"set_rel": {"character": "npc", "trait": "trust", "delta": 2}},
        ], state)
        assert state.flags["done"] is True
        assert "torch" in state.inventory
        assert state.relationships["npc"]["trust"] == 2

    def test_run_playtest(self, story_with_passages: Path):
        result = run_playtest(story_with_passages, "test-story", personality="exploratory", seed=1)
        assert result.ending_id in ("p-ending-left", "p-ending-right")
        assert result.steps >= 2
        assert result.coverage["passages_visited"] >= 3

    def test_run_suite(self, story_with_passages: Path):
        results = run_personality_suite(story_with_passages, "test-story", seed=42)
        assert len(results) == 5
        endings = {r.ending_id for r in results}
        assert len(endings) >= 1  # at least one ending reached

    def test_all_strategies_exist(self):
        assert len(STRATEGIES) == 5
        for name in ("cautious", "exploratory", "suspicious", "chaotic", "completionist"):
            assert name in STRATEGIES


class TestWorldgenNativeLayout:
    """storygen must consume worldgen-native flat layout: stories/<id>.json
    + stories/passages/ + stories/playthroughs/ at world level."""

    def _make_world(self, tmp_path: Path) -> Path:
        world = tmp_path / "world"
        (world / "stories" / "passages").mkdir(parents=True)
        write_json(world / "stories" / "tale.json", {
            "id": "tale",
            "kind": "Story",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "status": "writing",
            "title": "The Tale",
            "premise": "Flat layout test.",
            "start_passage_id": "p-start",
        })
        for pid, is_start, is_ending, choices in [
            ("p-start", True, False, [{"text": "Go", "target": "p-end"}]),
            ("p-end", False, True, []),
        ]:
            write_json(world / "stories" / "passages" / f"{pid}.json", {
                "id": pid,
                "kind": "Passage",
                "contract_version": "1.0.0",
                "created_at": utc_now(),
                "status": "accepted",
                "story_id": "tale",
                "title": f"Passage {pid}",
                "body_markdown": "Body.",
                "is_start": is_start,
                "is_ending": is_ending,
                "choices": choices,
                "world_refs": [],
            })
        return world

    def test_load_passages_flat(self, tmp_path: Path):
        world = self._make_world(tmp_path)
        passages = load_passages(world / "stories" / "tale")
        assert set(passages.keys()) == {"p-start", "p-end"}

    def test_load_passages_filters_other_stories(self, tmp_path: Path):
        world = self._make_world(tmp_path)
        write_json(world / "stories" / "passages" / "p-other.json", {
            "id": "p-other",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "status": "accepted",
            "story_id": "other-story",
            "title": "Other",
            "body_markdown": "x",
            "choices": [],
        })
        passages = load_passages(world / "stories" / "tale")
        assert "p-other" not in passages
        assert set(passages.keys()) == {"p-start", "p-end"}

    def test_save_passage_writes_flat(self, tmp_path: Path):
        world = self._make_world(tmp_path)
        save_passage(world / "stories" / "tale", {
            "id": "p-new",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "story_id": "tale",
            "title": "New",
            "body_markdown": "y",
            "choices": [],
        })
        assert (world / "stories" / "passages" / "p-new.json").exists()
        assert not (world / "stories" / "tale" / "passages" / "p-new.json").exists()

    def test_load_story_flat(self, tmp_path: Path):
        world = self._make_world(tmp_path)
        story = load_story(world, "tale")
        assert story["title"] == "The Tale"

    def test_save_story_flat(self, tmp_path: Path):
        world = self._make_world(tmp_path)
        story = load_story(world, "tale")
        story["status"] = "compiled"
        save_story(world, story)
        reloaded = load_story(world, "tale")
        assert reloaded["status"] == "compiled"
        # No nested story.json created
        assert not (world / "stories" / "tale" / "story.json").exists()

    def test_build_graph_flat(self, tmp_path: Path):
        world = self._make_world(tmp_path)
        graph = build_graph(world / "stories" / "tale")
        assert graph["story_id"] == "tale"
        assert graph["start_passage_id"] == "p-start"
        assert graph["passage_count"] == 2

    def test_nested_layout_still_works(self, tmp_path: Path):
        """Nested storygen layout unaffected by flat support."""
        world = tmp_path / "world"
        sdir = world / "stories" / "nested"
        write_json(sdir / "story.json", {
            "id": "nested",
            "kind": "Story",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "status": "draft",
            "title": "Nested",
            "premise": "p",
            "start_passage_id": "n-start",
        })
        write_json(sdir / "passages" / "n-start.json", {
            "id": "n-start",
            "kind": "Passage",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "status": "accepted",
            "story_id": "nested",
            "title": "Start",
            "body_markdown": "b",
            "is_start": True,
            "choices": [],
        })
        passages = load_passages(sdir)
        assert set(passages.keys()) == {"n-start"}
        graph = build_graph(sdir)
        assert graph["story_id"] == "nested"


class TestLint:
    def _write_twee(self, tmp_path: Path, content: str) -> Path:
        p = tmp_path / "story.twee"
        p.write_text(content)
        return p

    def test_clean_story(self, tmp_path: Path):
        twee = self._write_twee(tmp_path, """:: StoryTitle
Clean

:: StoryData
{"ifid": "x", "format": "sugarcube-2", "start": "Hub"}

:: Hub
Central passage.

[[Go->Target]]

:: Target
Arrived.

[[Back->Hub]]
""")
        report = lint_twee(twee)
        assert report.ok
        assert len(report.errors) == 0

    def test_missing_start(self, tmp_path: Path):
        twee = self._write_twee(tmp_path, """:: StoryTitle
No Start

:: StoryData
{"ifid": "x", "format": "sugarcube-2", "start": "Nowhere"}

:: Hub
Orphan.
""")
        report = lint_twee(twee)
        assert not report.ok
        assert any(i.code == "start_not_found" for i in report.errors)

    def test_undefined_widget(self, tmp_path: Path):
        twee = self._write_twee(tmp_path, """:: StoryTitle
Widget Test

:: StoryData
{"ifid": "x", "format": "sugarcube-2", "start": "Hub"}

:: Hub
Uses undefined widget.

<<sgAddItem 'thing'>>
""")
        report = lint_twee(twee)
        assert not report.ok
        assert any(i.code == "undefined_widget" for i in report.errors)

    def test_dangling_link(self, tmp_path: Path):
        twee = self._write_twee(tmp_path, """:: StoryTitle
Link Test

:: StoryData
{"ifid": "x", "format": "sugarcube-2", "start": "Hub"}

:: Hub
Links nowhere.

[[Ghost->p-ghost]]
""")
        report = lint_twee(twee)
        assert not report.ok
        assert any(i.code == "dangling_link" for i in report.errors)

    def test_unbalanced_if(self, tmp_path: Path):
        twee = self._write_twee(tmp_path, """:: StoryTitle
If Test

:: StoryData
{"ifid": "x", "format": "sugarcube-2", "start": "Hub"}

:: Hub
<<if $flags['x']>>
Never closed.
""")
        report = lint_twee(twee)
        assert not report.ok
        assert any(i.code == "unbalanced_if" for i in report.errors)

    def test_duplicate_passage(self, tmp_path: Path):
        twee = self._write_twee(tmp_path, """:: StoryTitle
Dup Test

:: StoryData
{"ifid": "x", "format": "sugarcube-2", "start": "Hub"}

:: Hub
First.

:: Hub
Second.
""")
        report = lint_twee(twee)
        assert any(i.code == "duplicate_passage" for i in report.warnings)

    def test_compiled_salt_marsh_passes(self, story_with_passages: Path):
        """The fixture story compiles and lints clean."""
        twee_path = compile_twee(story_with_passages, "test-story")
        report = lint_twee(twee_path)
        assert report.ok, f"Lint errors: {[i.message for i in report.errors]}"


class TestStoryRecipes:
    """Tests for story.context / story.outline / story.passage recipes."""

    def _make_world_with_entities(self, tmp_path: Path) -> Path:
        w = tmp_path / "recipe-world"
        w.mkdir()
        write_json(w / "world.json", {
            "id": "recipe-world",
            "kind": "World",
            "contract_version": "1.0.0",
            "created_at": utc_now(),
            "status": "active",
            "name": "Recipe World",
            "description": "World for recipe tests",
        })
        for d in ["entities", "assertions", "evidence", "relationships",
                  "contexts", "proposals", "recipes/definitions",
                  "stories/test-story/passages", "stories/test-story/playthroughs",
                  "stories/test-story/build"]:
            (w / d).mkdir(parents=True, exist_ok=True)
        write_json(w / "entities" / "e-tomas.json", {
            "id": "e-tomas", "kind": "Entity", "contract_version": "1.0.0",
            "created_at": utc_now(), "status": "accepted",
            "entity_type": "character", "label": "Tomas",
            "description": "The ferryman",
        })
        write_json(w / "entities" / "e-chapel.json", {
            "id": "e-chapel", "kind": "Entity", "contract_version": "1.0.0",
            "created_at": utc_now(), "status": "accepted",
            "entity_type": "location", "label": "Drowned Chapel",
            "description": "A sunken chapel",
        })
        write_json(w / "stories" / "test-story" / "story.json", {
            "id": "test-story", "kind": "Story", "contract_version": "1.0.0",
            "created_at": utc_now(), "status": "draft",
            "title": "Test Story", "premise": "A census worker arrives.",
            "themes": [], "world_entity_ids": ["e-tomas", "e-chapel"],
            "target_format": "sugarcube-2", "start_passage_id": None,
        })
        return w

    def test_story_context(self, tmp_path: Path):
        from storygen.recipes import run_story_context

        w = self._make_world_with_entities(tmp_path)
        result = run_story_context(w, "test-story")
        assert result["context_id"]
        assert (w / "contexts" / f"{result['context_id']}.json").exists()
        story = json.loads((w / "stories" / "test-story" / "story.json").read_text())
        assert story["context_recipe"]["context_id"] == result["context_id"]
        # execution recorded
        execs = list((w / "stories" / "test-story" / "recipes" / "executions").glob("*.json"))
        assert len(execs) == 1

    def test_story_outline_scaffold(self, tmp_path: Path):
        from storygen.recipes import run_story_outline

        w = self._make_world_with_entities(tmp_path)
        result = run_story_outline(w, "test-story")
        assert result["beat_count"] == 4
        proposal_file = w / "proposals" / f"{result['proposal_id']}.json"
        assert proposal_file.exists()
        proposal = json.loads(proposal_file.read_text())
        assert proposal["kind"] == "Proposal"
        assert proposal["status"] == "proposed"
        assert len(proposal["body"]["beats"]) == 4
        # story record updated
        story = json.loads((w / "stories" / "test-story" / "story.json").read_text())
        assert story["outline_recipe"]["proposal_id"] == result["proposal_id"]

    def test_story_outline_custom_beats(self, tmp_path: Path):
        from storygen.recipes import run_story_outline

        w = self._make_world_with_entities(tmp_path)
        beats = [
            {"title": "Opening", "summary": "Arrival.", "world_refs": ["e-tomas"]},
            {"title": "Closing", "summary": "End.", "world_refs": ["e-chapel"]},
        ]
        result = run_story_outline(w, "test-story", beats=beats)
        assert result["beat_count"] == 2

    def test_story_outline_unknown_entity(self, tmp_path: Path):
        from storygen.recipes import run_story_outline

        w = self._make_world_with_entities(tmp_path)
        with pytest.raises(ValueError, match="unknown world entities"):
            run_story_outline(w, "test-story", beats=[
                {"title": "X", "summary": "y", "world_refs": ["e-nonexistent"]},
            ])

    def test_story_passage_requires_outline(self, tmp_path: Path):
        from storygen.recipes import run_story_passages

        w = self._make_world_with_entities(tmp_path)
        with pytest.raises(ValueError, match="no outline"):
            run_story_passages(w, "test-story")

    def test_story_passage_generates_from_beats(self, tmp_path: Path):
        from storygen.recipes import run_story_outline, run_story_passages

        w = self._make_world_with_entities(tmp_path)
        run_story_outline(w, "test-story")
        result = run_story_passages(w, "test-story")
        assert result["count"] == 4
        # passages exist on disk
        pdir = w / "stories" / "test-story" / "passages"
        files = sorted(pdir.glob("*.json"))
        assert len(files) == 4
        # first is start, last is ending
        first = json.loads(files[0].read_text())
        last = json.loads(files[-1].read_text())
        assert first["is_start"] is True
        assert last["is_ending"] is True
        assert first["status"] == "proposed"
        # chaining: first passage choices point to second
        assert first["choices"][0]["target"] == "p-test-story-02"
        # story record updated
        story = json.loads((w / "stories" / "test-story" / "story.json").read_text())
        assert story["start_passage_id"] == "p-test-story-01"
        assert story["status"] == "writing"

    def test_story_passage_idempotent(self, tmp_path: Path):
        from storygen.recipes import run_story_outline, run_story_passages

        w = self._make_world_with_entities(tmp_path)
        run_story_outline(w, "test-story")
        r1 = run_story_passages(w, "test-story")
        r2 = run_story_passages(w, "test-story")
        assert r1["passage_ids"] == r2["passage_ids"]
        pdir = w / "stories" / "test-story" / "passages"
        assert len(list(pdir.glob("*.json"))) == 4

    def test_recipe_catalog_written(self, tmp_path: Path):
        from storygen.recipes import ensure_story_recipe_catalog

        w = self._make_world_with_entities(tmp_path)
        ensure_story_recipe_catalog(w, "test-story")
        defs = sorted((w / "recipes" / "definitions").glob("story.*.json"))
        assert len(defs) == 3
        for d in defs:
            data = json.loads(d.read_text())
            assert data["implementation_status"] == "implemented"
