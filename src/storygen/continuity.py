"""Prose continuity checks: the semantic layer the graph validator can't see.

Two deterministic checks per passage:

1. ``unestablished_noun`` — a choice references a noun (dune, fire, ledger,
   Wren, chapel...) that never appears in the parent passage's body text.
   The player is being offered an action involving something the scene never
   showed them.

2. ``convergent_choice`` — two sibling choices lead to passages that merge
   within a few steps AND set overlapping state (flags/items). The options
   look different on the board but deliver the same information and the same
   state, so the choice is cosmetic.

Both are warnings, not errors: prose judgment is fuzzy, and a human should
decide. But they surface at authoring time instead of at playtime.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Nouns worth tracking in choice text. Deliberately small and concrete:
# story-specific nouns come from world entity labels; these are the generic
# CYOA furniture that shows up in choices.
_GENERIC_NOUNS = {
    "dune", "chapel", "ledger", "fire", "boat", "ferry", "marsh", "lantern",
    "key", "door", "window", "letter", "book", "road", "house", "church",
    "bell", "path", "beach", "shore", "harbor", "light", "lamp", "candle",
    "boat", "river", "water", "gate", "bridge", "tower", "cellar", "attic",
    "garden", "field", "wood", "cave", "well", "stone", "ring", "map",
    "knife", "rope", "mirror", "clock", "train", "station", "forest",
}

# Function words / verbs that look like nouns but aren't.
_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "you", "your", "it",
    "its", "this", "that", "these", "those", "here", "there", "now", "not",
    "no", "yes", "go", "head", "walk", "climb", "ask", "press", "follow",
    "return", "back", "up", "down", "in", "out", "on", "off", "with", "from",
    "to", "of", "for", "at", "by", "before", "after", "while", "once", "get",
    "take", "give", "stay", "leave", "wait", "watch", "listen", "look",
    "see", "find", "open", "close", "read", "write", "carry", "hide", "burn",
    "break", "force", "quiet", "softly", "slowly", "quickly", "first",
    "second", "third", "last", "next", "one", "two", "three", "more", "all",
    "something", "nothing", "everything", "anything", "someone", "noone",
    "who", "what", "where", "when", "why", "how", "does", "did", "done",
    "has", "have", "had", "will", "would", "can", "could", "should", "may",
    "might", "must", "shall", "do", "does", "doing", "been", "being", "was",
    "were", "is", "are", "be", "am", "about", "into", "through", "over",
    "under", "again", "still", "even", "only", "just", "very", "too", "so",
    "end", "again", "restart", "play", "begin", "continue", "finish",
}

_WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z'-]{2,}")
# Choice texts that are pure navigation chrome, not story actions.
_CHROME_RE = re.compile(
    r"^(the end|restart|play again|start over|begin again|return to the start)\.?$",
    re.IGNORECASE,
)


def _normalize_noun(word: str) -> str:
    """Strip possessive 's so 'Ezra's' matches 'Ezra'."""
    return word.rstrip("'s") if word.endswith("'s") else word


@dataclass
class ContinuityIssue:
    severity: str  # warning
    code: str
    message: str
    passage_id: str | None = None


@dataclass
class ContinuityReport:
    story_id: str
    issues: list[ContinuityIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return True  # warnings only; story still valid

    def to_dict(self) -> dict[str, Any]:
        return {
            "story_id": self.story_id,
            "warning_count": len(self.issues),
            "issues": [
                {
                    "severity": i.severity,
                    "code": i.code,
                    "message": i.message,
                    "passage_id": i.passage_id,
                }
                for i in self.issues
            ],
        }


def _extract_nouns(text: str) -> set[str]:
    """Lowercased content nouns from prose, minus stopwords."""
    words = _WORD_RE.findall(text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 2}


def _entity_labels(entity_labels: dict[str, str]) -> set[str]:
    """Labels (and label words) from world entities, for choice-noun matching."""
    labels: set[str] = set()
    for label in entity_labels.values():
        label = label.strip()
        if not label:
            continue
        labels.add(label.lower())
        for word in _WORD_RE.findall(label.lower()):
            if word not in _STOPWORDS and len(word) > 2:
                labels.add(word)
    return labels


def _body_nouns(passage: dict[str, Any]) -> set[str]:
    body = passage.get("body_markdown", "")
    title = passage.get("title", "")
    return _extract_nouns(body) | _extract_nouns(title)


def check_continuity(
    passages: dict[str, dict[str, Any]],
    story_id: str,
    entity_labels: dict[str, str] | None = None,
) -> ContinuityReport:
    """Run continuity checks over a passage set.

    ``entity_labels`` maps entity id -> label; used to recognize proper nouns
    in choices (a character name counts as established if it appears in the
    body, or if it's a world entity the story references).
    """
    report = ContinuityReport(story_id=story_id)
    entity_labels = entity_labels or {}

    # Edges for convergence analysis.
    edges: dict[str, list[str]] = {}
    for pid, p in passages.items():
        edges[pid] = [c["target"] for c in p.get("choices", []) if c.get("target")]

    for pid, p in sorted(passages.items()):
        body_nouns = _body_nouns(p)
        choices = p.get("choices", [])

        # --- Check 1: unestablished nouns in choice text ---
        for i, choice in enumerate(choices):
            text = choice.get("text", "")
            if _CHROME_RE.match(text.strip()):
                continue  # navigation chrome, not story action
            choice_nouns = _extract_nouns(text)
            # Nouns established: in parent body, or world-entity labels the
            # passage/story references (proper nouns are "known" via the world).
            established = body_nouns | _entity_labels(entity_labels)
            established_norm = {_normalize_noun(w) for w in established}
            missing = sorted(
                _normalize_noun(w) for w in choice_nouns
                if _normalize_noun(w) not in established_norm
            )
            # Filter: only flag nouns that are generic story furniture or
            # capitalized proper nouns in the choice text (likely entities).
            flagged = []
            for noun in missing:
                if noun in _GENERIC_NOUNS:
                    flagged.append(noun)
                else:
                    # Proper noun check: appears capitalized mid-sentence in
                    # the choice text but not in the body.
                    if re.search(rf"(?<!^)(?<![.!?]\s){re.escape(noun.capitalize())}", text):
                        flagged.append(noun)
            if flagged:
                report.issues.append(ContinuityIssue(
                    "warning", "unestablished_noun",
                    f"Passage '{pid}' choice {i} ('{text}') references unestablished "
                    f"noun(s): {', '.join(flagged)} — not present in the passage body",
                    passage_id=pid,
                ))

        # --- Check 2: convergent sibling choices ---
        if len(choices) < 2:
            continue
        states: list[set[str]] = []
        for choice in choices:
            state: set[str] = set()
            for effect in choice.get("effects", []):
                if "set_flag" in effect:
                    state.add(f"flag:{effect['set_flag']}")
                if "add_item" in effect:
                    state.add(f"item:{effect['add_item']}")
            states.append(state)

        for a in range(len(choices)):
            for b in range(a + 1, len(choices)):
                ta, tb = choices[a].get("target"), choices[b].get("target")
                if not ta or not tb or ta == tb:
                    continue
                # Do the subtrees merge within 3 steps?
                if _subtrees_merge(passages, edges, ta, tb, depth=3):
                    overlap = states[a] & states[b]
                    # Same-state convergence is the strong signal; different
                    # state but merged is a softer signal.
                    if overlap:
                        report.issues.append(ContinuityIssue(
                            "warning", "convergent_choice",
                            f"Passage '{pid}' choices {a} ('{choices[a].get('text', '')}') "
                            f"and {b} ('{choices[b].get('text', '')}') converge on the same "
                            f"state within 3 steps (shared: {', '.join(sorted(overlap))}) — "
                            f"the choice may be cosmetic",
                            passage_id=pid,
                        ))
    return report


def _subtrees_merge(
    passages: dict[str, dict[str, Any]],
    edges: dict[str, list[str]],
    a: str,
    b: str,
    depth: int,
) -> bool:
    """True if following choices from a and b can reach a common passage."""
    if a == b:
        return True
    if depth <= 0:
        return False
    # BFS from a up to depth steps.
    frontier = {a}
    for _ in range(depth):
        nxt: set[str] = set()
        for node in frontier:
            for target in edges.get(node, []):
                if target == b:
                    return True
                nxt.add(target)
        if b in nxt:
            return True
        frontier = nxt
        if not frontier:
            return False
    return False
