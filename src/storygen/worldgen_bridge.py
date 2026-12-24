"""Worldgen-backed story analysis: navigation grounding and reconciliation.

Worldgen is the knowledge substrate for stories. This module connects a
storygen story to the worldgen surfaces that make selection paths verifiable:

- ``worldgen navigate bootstrap`` — the wake-up document: session position,
  a bounded context package for the story anchor, and tokenizer-grounded
  token estimates. Storygen uses it to ground passage ``world_refs`` in
  real world records instead of free-text entity names.
- ``worldgen navigate traverse --format package`` — the bounded walk from
  the story's entities, with explicit exclusion accounting.
- ``worldgen reconcile`` (``reconcile_claims``) — surfaces conflicting and
  superseded assertions about the story's world, so a story author knows
  which claims are contested before writing them into passage prose.

Worldgen resolution follows the same convention as the build scripts:
``WORLDGEN_SRC`` env override, else the sibling checkout
(``<parent of storygen repo>/zachs-assistant/.metagit/worldgen/worldgen/src``),
else an installed worldgen package. When worldgen is unavailable the
functions degrade to deterministic local analysis and say so.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .core import load_passages, load_story, story_dir


def resolve_worldgen_src() -> Path | None:
    """Locate a worldgen source tree (env override, sibling checkout, installed)."""
    env = os.environ.get("WORLDGEN_SRC")
    if env:
        path = Path(env)
        if path.is_dir():
            return path
    sibling = (
        Path(__file__).resolve().parent.parent.parent.parent
        / "zachs-assistant"
        / ".metagit"
        / "worldgen"
        / "worldgen"
        / "src"
    )
    if sibling.is_dir():
        return sibling
    try:
        import worldgen  # noqa: F401

        return None  # installed package: imports work directly
    except ImportError:
        return None


def _ensure_worldgen_on_path() -> bool:
    src = resolve_worldgen_src()
    if src is not None and str(src) not in sys.path:
        sys.path.insert(0, str(src))
    try:
        import worldgen  # noqa: F401

        return True
    except ImportError:
        return False


@dataclass
class StoryWorldReport:
    """Result of grounding a story in its worldgen world."""

    story_id: str
    worldgen_available: bool
    entity_ids: list[str] = field(default_factory=list)
    grounded_refs: list[str] = field(default_factory=list)
    ungrounded_refs: list[str] = field(default_factory=list)
    bootstrap: dict[str, Any] | None = None
    context_package: dict[str, Any] | None = None
    token_estimate: dict[str, Any] | None = None
    reconciliation: dict[str, Any] | None = None
    issues: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "story_id": self.story_id,
            "worldgen_available": self.worldgen_available,
            "entity_count": len(self.entity_ids),
            "grounded_refs": self.grounded_refs,
            "ungrounded_refs": self.ungrounded_refs,
            "bootstrap": self.bootstrap,
            "context_package": self.context_package,
            "token_estimate": self.token_estimate,
            "reconciliation": self.reconciliation,
            "issues": self.issues,
        }


def _collect_refs(world_path: Path, story_id: str) -> tuple[list[str], dict[str, list[str]]]:
    """Return (story entity ids, {passage_id: world_refs})."""
    story = load_story(world_path, story_id)
    entity_ids = list(story.get("world_entity_ids") or [])
    passages = load_passages(story_dir(world_path, story_id))
    refs_by_passage: dict[str, list[str]] = {}
    for pid, passage in passages.items():
        refs_by_passage[pid] = list(passage.get("world_refs") or [])
    return entity_ids, refs_by_passage


def ground_story(world_path: Path, story_id: str, *, depth: int = 1) -> StoryWorldReport:
    """Ground a story's world_refs and entities in the worldgen world.

    Produces:
    - a bootstrap document anchored at the story (session-free; the story is
      the task), with a bounded context package and tokenizer-grounded token
      estimate for the story's entity neighborhood;
    - reconciliation of claims about the story's entities (conflicts and
      supersessions surfaced as proposals, never auto-resolved).
    """
    report = StoryWorldReport(story_id=story_id, worldgen_available=_ensure_worldgen_on_path())
    entity_ids, refs_by_passage = _collect_refs(world_path, story_id)
    report.entity_ids = entity_ids

    if not report.worldgen_available:
        report.issues.append(
            "worldgen not available (set WORLDGEN_SRC or install worldgen); "
            "grounding limited to local ref collection"
        )
        all_refs = {ref for refs in refs_by_passage.values() for ref in refs}
        report.grounded_refs = sorted(r for r in all_refs if r.startswith("e-"))
        report.ungrounded_refs = sorted(r for r in all_refs if not r.startswith("e-"))
        return report

    # Anchor the story's context package at its lead entity (or the first
    # entity with records), walking the neighborhood the story actually uses.
    from worldgen.navigation import bootstrap, traverse
    from worldgen.reconcile import reconcile_claims

    story = load_story(world_path, story_id)
    lead = _lead_entity(world_path, entity_ids)
    if lead:
        try:
            walked = traverse(world_path, f"entity/{lead}", depth=depth, format="package")
            package = walked.get("context_package")
            if package:
                report.context_package = {
                    "anchor": f"entity/{lead}",
                    "entity_ids": [
                        e.get("id") for e in (package.get("world_slice") or {}).get("entities", [])
                    ],
                    "assertion_count": len(
                        (package.get("world_slice") or {}).get("assertions", [])
                    ),
                    "state_fingerprint": package.get("state_fingerprint"),
                }
                report.token_estimate = package.get("token_estimate")
        except Exception as exc:  # noqa: BLE001 — package is best-effort grounding
            report.issues.append(f"context package failed: {exc}")
    else:
        report.issues.append("story has no world_entity_ids to anchor a context package")

    # Bootstrap the story as a session: position, questions, revalidation.
    try:
        boot = bootstrap(world_path, task=f"story: {story.get('title') or story_id}", depth=depth)
        report.bootstrap = {
            "session_id": (boot.get("session") or {}).get("id"),
            "anchor": boot.get("anchor"),
            "suggested_actions": boot.get("suggested_actions"),
        }
    except Exception as exc:  # noqa: BLE001 — bootstrap is best-effort grounding
        report.issues.append(f"bootstrap failed: {exc}")

    # Reconcile claims about the story's entities (bare ids — reconcile_claims
    # matches subject_entity_id, not navigation addresses).
    try:
        scope = entity_ids or None
        proposal_ids = reconcile_claims(world_path, subject_scope=scope)
        report.reconciliation = {
            "proposal_count": len(proposal_ids),
            "proposal_ids": proposal_ids,
        }
    except Exception as exc:  # noqa: BLE001
        report.issues.append(f"reconciliation failed: {exc}")

    # Ref grounding: every world_ref must resolve to a record in the world.
    grounded: set[str] = set()
    ungrounded: set[str] = set()
    for pid, refs in refs_by_passage.items():
        for ref in refs:
            if _ref_exists(world_path, ref):
                grounded.add(ref)
            else:
                ungrounded.add(ref)
                report.issues.append(f"passage '{pid}' references unknown world record '{ref}'")
    report.grounded_refs = sorted(grounded)
    report.ungrounded_refs = sorted(ungrounded)
    return report


def _lead_entity(world_path: Path, entity_ids: list[str]) -> str | None:
    """The story's anchor entity: first declared entity that exists in the world."""
    for eid in entity_ids:
        if (world_path / "entities" / f"{eid}.json").exists():
            return eid
    return None


def _ref_exists(world_path: Path, ref: str) -> bool:
    """Check a world_ref against the world's record directories."""
    if ref.startswith("entity/"):
        return (world_path / "entities" / f"{ref.split('/', 1)[1]}.json").exists()
    if ref.startswith(("a-", "ev-", "r-", "s-", "c-", "k-", "g-", "p-")):
        # assertion/evidence/relationship/story/construct/knowledge/goal/passage ids
        for subdir in (
            "assertions", "evidence", "relationships", "stories",
            "constructs", "knowledge", "goals",
        ):
            directory = world_path / subdir
            if directory.is_dir() and any(f.stem == ref for f in directory.glob("*.json")):
                return True
        return (world_path / "stories" / f"{ref}.json").exists()
    # bare ids: check entities then assertions
    if (world_path / "entities" / f"{ref}.json").exists():
        return True
    if (world_path / "assertions" / f"{ref}.json").exists():
        return True
    return False
