"""Tests for storygen core, validate, compile, playtest, and lint."""

from __future__ import annotations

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
        assert "sgAddItem" in result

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
