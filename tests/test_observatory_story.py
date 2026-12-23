"""Tests for The Last Observatory story (G5 PoC).

Verifies the story graph, compile pipeline, and playtest divergence across
personalities — the human interface to the G5 world.

Requires a sibling worldgen checkout. Set WORLDGEN_REPO to its root, or rely
on the sibling convention (<parent of storygen repo>/zachs-assistant/.metagit/
worldgen/worldgen). Skipped when neither resolves.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest


def _resolve_worldgen_repo() -> Path | None:
    env = os.environ.get("WORLDGEN_REPO")
    if env:
        path = Path(env)
        return path if (path / "scripts" / "build_observatory_world.py").is_file() else None
    sibling = (
        Path(__file__).resolve().parent.parent.parent
        / "zachs-assistant" / ".metagit" / "worldgen" / "worldgen"
    )
    return sibling if (sibling / "scripts" / "build_observatory_world.py").is_file() else None


def _resolve_worldgen_src(repo: Path) -> Path:
    env = os.environ.get("WORLDGEN_SRC")
    return Path(env) if env else repo / "src"


WORLDGEN_REPO = _resolve_worldgen_repo()
if WORLDGEN_REPO is not None:
    _src = _resolve_worldgen_src(WORLDGEN_REPO)
    if str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from storygen.compile import compile_twee  # noqa: E402
from storygen.core import load_passages, load_story  # noqa: E402
from storygen.playtest import run_personality_suite, run_playtest  # noqa: E402
from storygen.validate import validate_story  # noqa: E402

STORY_ID = "last-observatory"

pytestmark = pytest.mark.skipif(
    WORLDGEN_REPO is None,
    reason="no sibling worldgen checkout (set WORLDGEN_REPO)",
)


def _worldgen_python() -> str:
    """The worldgen repo's venv python (has current worldgen with G2 kinds)."""
    venv_python = WORLDGEN_REPO / ".venv" / "bin" / "python"
    return str(venv_python) if venv_python.exists() else sys.executable


@pytest.fixture(scope="module")
def world(tmp_path_factory) -> Path:
    """Build the observatory world + story once for the module."""
    world_path = tmp_path_factory.mktemp("observatory") / "observatory-world"
    # Build the worldgen world with the worldgen repo's venv.
    build_world_script = WORLDGEN_REPO / "scripts" / "build_observatory_world.py"
    subprocess.run([_worldgen_python(), str(build_world_script), str(world_path)], check=True, capture_output=True)
    # Build the story with storygen's venv.
    build_story_script = Path(__file__).resolve().parent.parent / "scripts" / "build_observatory_story.py"
    subprocess.run([sys.executable, str(build_story_script), str(world_path)], check=True, capture_output=True)
    return world_path


def test_story_loads(world: Path) -> None:
    story = load_story(world, STORY_ID)
    assert story["title"] == "The Last Observatory"
    assert story["start_passage_id"] == "p-arrival"


def test_passage_count(world: Path) -> None:
    story_path = world / "stories" / STORY_ID
    passages = load_passages(story_path)
    assert len(passages) == 26


def test_story_validates(world: Path) -> None:
    report = validate_story(world, STORY_ID)
    assert report.errors == [], [f"{i.code}: {i.message}" for i in report.errors]


def test_compile_twee(world: Path) -> None:
    twee = compile_twee(world, STORY_ID)
    assert twee.exists()
    content = twee.read_text()
    assert ":: StoryTitle" in content
    assert "The Last Observatory" in content
    assert "p-arrival" in content or "Arrival at the Observatory" in content


def test_both_endings_reachable(world: Path) -> None:
    """The stay and tell endings are both reachable by some personality."""
    endings = set()
    for personality in ["cautious", "suspicious", "chaotic", "completionist", "exploratory"]:
        result = run_playtest(world, STORY_ID, personality=personality, seed=42)
        if result.ending_id:
            endings.add(result.ending_id)
    assert "p-ending-stay" in endings
    assert "p-ending-tell" in endings


def test_personality_suite_runs(world: Path) -> None:
    """The full personality suite runs without error."""
    suite = run_personality_suite(world, STORY_ID, seed=42)
    assert len(suite) >= 5
    for result in suite:
        assert result.personality
        assert result.steps >= 0


def test_playtest_records_rationale(world: Path) -> None:
    """Playtest events carry per-choice rationale."""
    result = run_playtest(world, STORY_ID, personality="exploratory", seed=7)
    assert len(result.state.events) > 0
    first = result.state.events[0]
    assert "rationale" in first
    assert "scored_choices" in first["rationale"]