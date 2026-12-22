"""Deterministic playtest runner with personality strategies."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .core import load_passages, stable_id, utc_now, write_json


@dataclass
class PlaytestState:
    flags: dict[str, Any] = field(default_factory=dict)
    inventory: list[str] = field(default_factory=list)
    relationships: dict[str, dict[str, float]] = field(default_factory=dict)
    current_passage: str = ""
    visited: list[str] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class PlaytestResult:
    story_id: str
    personality: str
    state: PlaytestState
    ending_id: str | None
    steps: int
    coverage: dict[str, Any]


class PersonalityStrategy:
    """Base strategy: picks choices based on state, with scored rationale."""

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)
        self.name = type(self).__name__.replace("Strategy", "").lower()

    def score_choices(
        self,
        passage: dict[str, Any],
        state: PlaytestState,
        available_choices: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Score each available choice. Returns [{index, score, reasons}, ...] sorted desc."""
        raise NotImplementedError

    def pick_choice(
        self,
        passage: dict[str, Any],
        state: PlaytestState,
        available_choices: list[dict[str, Any]],
    ) -> int:
        scored = self.score_choices(passage, state, available_choices)
        return scored[0]["index"]

    def _base_score(self, choice: dict[str, Any], state: PlaytestState) -> tuple[float, list[str]]:
        """Common scoring signals shared by all strategies."""
        score = 0.0
        reasons = []
        if choice.get("world_refs"):
            score += 5
            reasons.append(f"grounded in world records ({len(choice['world_refs'])} refs)")
        if choice.get("effects"):
            score += 3
            reasons.append("has state effects")
        if choice.get("conditions"):
            score += 2
            reasons.append("gated choice (state-dependent)")
        return score, reasons


class CautiousStrategy(PersonalityStrategy):
    """Prefers choices that test known flags/items, avoids unknown territory."""

    def score_choices(self, passage, state, available_choices):
        scored = []
        for i, choice in enumerate(available_choices):
            score, reasons = self._base_score(choice, state)
            conds = choice.get("conditions", [])
            if not conds:
                score += 4
                reasons.append("ungated — always available")
            else:
                all_known = all(
                    (c.get("flag") in state.flags) or (c.get("item") in state.inventory)
                    for c in conds
                )
                if all_known:
                    score += 6
                    reasons.append("all condition prerequisites already satisfied")
                else:
                    score -= 3
                    reasons.append("prerequisites unmet — may lead nowhere")
            scored.append({"index": i, "score": score, "reasons": reasons,
                           "text": choice["text"], "target": choice["target"]})
        scored.sort(key=lambda x: (-x["score"], x["index"]))
        return scored


class ExploratoryStrategy(PersonalityStrategy):
    """Prefers unvisited passages, takes risks."""

    def __init__(self, seed=None):
        super().__init__(seed)
        self.visited_targets: set[str] = set()

    def score_choices(self, passage, state, available_choices):
        scored = []
        for i, choice in enumerate(available_choices):
            score, reasons = self._base_score(choice, state)
            if choice["target"] not in self.visited_targets:
                score += 10
                reasons.append("unvisited territory")
            else:
                score -= 2
                reasons.append("already visited")
            scored.append({"index": i, "score": score, "reasons": reasons,
                           "text": choice["text"], "target": choice["target"]})
        scored.sort(key=lambda x: (-x["score"], self.rng.random()))
        return scored


class SuspiciousStrategy(PersonalityStrategy):
    """Prefers choices that investigate, presses NPCs, looks for secrets."""

    def score_choices(self, passage, state, available_choices):
        scored = []
        for i, choice in enumerate(available_choices):
            score, reasons = self._base_score(choice, state)
            if choice.get("world_refs"):
                score += 6
                reasons.append("investigative — pulls world records")
            if any("set_flag" in e for e in choice.get("effects", [])):
                score += 4
                reasons.append("presses for information (sets knowledge flags)")
            if any("set_rel" in e for e in choice.get("effects", [])):
                score += 2
                reasons.append("affects relationships — reveals character")
            scored.append({"index": i, "score": score, "reasons": reasons,
                           "text": choice["text"], "target": choice["target"]})
        scored.sort(key=lambda x: (-x["score"], x["index"]))
        return scored


class ChaoticStrategy(PersonalityStrategy):
    """Random, ignores conditions mostly."""

    def score_choices(self, passage, state, available_choices):
        scored = []
        for i, choice in enumerate(available_choices):
            score = self.rng.random() * 10
            reasons = ["random pick — no preference"]
            scored.append({"index": i, "score": score, "reasons": reasons,
                           "text": choice["text"], "target": choice["target"]})
        scored.sort(key=lambda x: (-x["score"], x["index"]))
        return scored


class CompletionistStrategy(PersonalityStrategy):
    """Tries to visit everything, collects items, satisfies gates."""

    def __init__(self, seed=None):
        super().__init__(seed)
        self.visited_targets: set[str] = set()

    def score_choices(self, passage, state, available_choices):
        scored = []
        for i, choice in enumerate(available_choices):
            score, reasons = self._base_score(choice, state)
            if choice["target"] not in self.visited_targets:
                score += 10
                reasons.append("unvisited passage — coverage")
            if any("add_item" in e for e in choice.get("effects", [])):
                score += 8
                reasons.append("grants an item")
            if any("set_rel" in e for e in choice.get("effects", [])):
                score += 4
                reasons.append("builds relationship")
            if choice.get("conditions"):
                satisfiable = all(
                    (c.get("flag") in state.flags) or (c.get("item") in state.inventory)
                    for c in choice["conditions"]
                )
                if satisfiable:
                    score += 5
                    reasons.append("gate can be satisfied now")
                else:
                    score -= 4
                    reasons.append("gate unsatisfiable with current state")
            scored.append({"index": i, "score": score, "reasons": reasons,
                           "text": choice["text"], "target": choice["target"]})
        scored.sort(key=lambda x: (-x["score"], x["index"]))
        return scored


STRATEGIES = {
    "cautious": CautiousStrategy,
    "exploratory": ExploratoryStrategy,
    "suspicious": SuspiciousStrategy,
    "chaotic": ChaoticStrategy,
    "completionist": CompletionistStrategy,
}


def _eval_condition(cond: dict[str, Any], state: PlaytestState) -> bool:
    op = cond.get("op", "is_true")
    if "flag" in cond:
        val = state.flags.get(cond["flag"])
        if op == "is_true":
            return bool(val)
        elif op == "is_false":
            return not val
        elif op == "equals":
            return val == cond.get("value")
        elif op == "not_equals":
            return val != cond.get("value")
    elif "item" in cond:
        has = cond["item"] in state.inventory
        if op == "has":
            return has
        elif op == "has_not":
            return not has
    return True


def _apply_effects(effects: list[dict[str, Any]], state: PlaytestState) -> None:
    for eff in effects:
        if "set_flag" in eff:
            state.flags[eff["set_flag"]] = eff.get("value", True)
        elif "add_item" in eff:
            if eff["add_item"] not in state.inventory:
                state.inventory.append(eff["add_item"])
        elif "remove_item" in eff:
            if eff["remove_item"] in state.inventory:
                state.inventory.remove(eff["remove_item"])
        elif "set_rel" in eff:
            rel = eff["set_rel"]
            char = rel["character"]
            trait = rel["trait"]
            delta = rel.get("delta", 1)
            state.relationships.setdefault(char, {})
            state.relationships[char][trait] = state.relationships[char].get(trait, 0) + delta


def run_playtest(
    world_path: Path,
    story_id: str,
    personality: str = "exploratory",
    seed: int | None = None,
    max_steps: int = 200,
) -> PlaytestResult:
    story_path = world_path / "stories" / story_id
    passages = load_passages(story_path)

    accepted = {pid: p for pid, p in passages.items() if p["status"] == "accepted"}
    if not accepted:
        raise ValueError(f"No accepted passages in story '{story_id}'")

    start_id = next((pid for pid, p in accepted.items() if p.get("is_start")), None)
    if not start_id:
        raise ValueError(f"No start passage in story '{story_id}'")

    strategy_cls = STRATEGIES.get(personality, ExploratoryStrategy)
    strategy = strategy_cls(seed=seed)

    state = PlaytestState(current_passage=start_id)
    steps = 0
    ending_id = None

    while steps < max_steps:
        passage = accepted[state.current_passage]
        steps += 1

        # Record visit
        state.visited.append(state.current_passage)
        if hasattr(strategy, "visited_targets"):
            strategy.visited_targets.add(state.current_passage)  # ty: ignore[missing-attribute]

        # Check if ending
        if passage.get("is_ending"):
            ending_id = state.current_passage
            break

        choices = passage.get("choices", [])
        if not choices:
            break  # dead end

        # Filter available choices by conditions
        available = []
        available_indices = []
        for i, choice in enumerate(choices):
            conds = choice.get("conditions", [])
            if all(_eval_condition(c, state) for c in conds):
                available.append(choice)
                available_indices.append(i)

        if not available:
            break  # no available choices

        # Pick choice with rationale
        scored = strategy.score_choices(passage, state, available)
        choice_idx = scored[0]["index"]
        chosen = available[choice_idx]

        # Apply effects
        _apply_effects(chosen.get("effects", []), state)

        # Record event with full reasoning rationale
        state.events.append({
            "passage_id": state.current_passage,
            "choice_index": choices.index(chosen),
            "timestamp": utc_now(),
            "state_snapshot": {
                "flags": dict(state.flags),
                "inventory": list(state.inventory),
                "relationships": {k: dict(v) for k, v in state.relationships.items()},
            },
            "rationale": {
                "strategy": strategy.name,
                "scored_choices": [
                    {
                        "index": s["index"],
                        "text": s["text"],
                        "target": s["target"],
                        "score": round(s["score"], 2),
                        "reasons": s["reasons"],
                    }
                    for s in scored
                ],
                "chosen": choice_idx,
                "summary": (
                    f"{strategy.name} scored {len(scored)} choices; "
                    f"picked #{choice_idx} -> {chosen['target']} "
                    f"(score {round(scored[0]['score'], 2)}: {', '.join(scored[0]['reasons'])})"
                ),
            },
        })

        # Move to target
        target = chosen["target"]
        if target not in accepted:
            break  # dangling target
        state.current_passage = target

    # Build coverage report
    all_ids = set(accepted.keys())
    visited_set = set(state.visited)
    ending_ids = {pid for pid, p in accepted.items() if p.get("is_ending")}

    coverage = {
        "passages_visited": len(visited_set),
        "passages_total": len(all_ids),
        "passage_coverage": len(visited_set) / len(all_ids) if all_ids else 0,
        "endings_reached": len(visited_set & ending_ids),
        "endings_total": len(ending_ids),
        "ending_coverage": len(visited_set & ending_ids) / len(ending_ids) if ending_ids else 0,
        "flags_set": sorted(state.flags.keys()),
        "items_collected": sorted(state.inventory),
        "steps": steps,
    }

    # Save playthrough record
    playthrough = {
        "id": stable_id("pt"),
        "kind": "Playthrough",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": story_id,
        "personality": personality,
        "events": state.events,
        "final_flags": state.flags,
        "final_inventory": state.inventory,
        "ending_id": ending_id,
        "completed_at": utc_now(),
    }
    pt_dir = story_path / "playthroughs"
    pt_dir.mkdir(parents=True, exist_ok=True)
    write_json(pt_dir / f"{playthrough['id']}.json", playthrough)

    return PlaytestResult(
        story_id=story_id,
        personality=personality,
        state=state,
        ending_id=ending_id,
        steps=steps,
        coverage=coverage,
    )


def run_personality_suite(
    world_path: Path,
    story_id: str,
    seed: int | None = None,
) -> list[PlaytestResult]:
    """Run all personality strategies, return results."""
    results = []
    for i, personality in enumerate(STRATEGIES.keys()):
        s = seed + i if seed is not None else None
        results.append(run_playtest(world_path, story_id, personality=personality, seed=s))
    return results
