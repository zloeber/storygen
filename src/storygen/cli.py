"""Storygen CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .compile import compile_html, compile_twee
from .core import (
    build_graph,
    load_passages,
    load_story,
    save_graph,
    save_passage,
    save_story,
    stable_id,
    story_dir,
    utc_now,
    write_json,
)
from .lint import lint_twee
from .playtest import run_personality_suite, run_playtest
from .recipes import run_recipe
from .validate import validate_story
from .worldgen_bridge import ground_story


def cmd_init(args: argparse.Namespace) -> int:
    world_path = Path(args.world)
    sdir = world_path / "stories" / args.story_id
    if (sdir / "story.json").exists() and not args.force:
        print(f"Story '{args.story_id}' already exists. Use --force to overwrite.", file=sys.stderr)
        return 1

    story = {
        "id": args.story_id,
        "kind": "Story",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "status": "draft",
        "title": args.title,
        "premise": args.premise,
        "themes": args.themes.split(",") if args.themes else [],
        "world_entity_ids": [],
        "target_format": "sugarcube-2",
        "start_passage_id": None,
    }
    write_json(sdir / "story.json", story)
    (sdir / "passages").mkdir(parents=True, exist_ok=True)
    (sdir / "playthroughs").mkdir(parents=True, exist_ok=True)
    (sdir / "build").mkdir(parents=True, exist_ok=True)
    print(f"Created story '{args.title}' at {sdir}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    world_path = Path(args.world)
    story = load_story(world_path, args.story_id)
    passages = load_passages(story_dir(world_path, args.story_id))
    graph = build_graph(story_dir(world_path, args.story_id))
    print(json.dumps({
        "story": story,
        "passage_count": len(passages),
        "graph": graph,
    }, indent=2))
    return 0


def cmd_add_passage(args: argparse.Namespace) -> int:
    world_path = Path(args.world)
    spath = story_dir(world_path, args.story_id)
    story = load_story(world_path, args.story_id)

    passage = {
        "id": args.passage_id or stable_id("p"),
        "kind": "Passage",
        "contract_version": "1.0.0",
        "created_at": utc_now(),
        "story_id": args.story_id,
        "status": args.status,
        "title": args.title,
        "body_markdown": args.body or "",
        "tags": args.tags.split(",") if args.tags else [],
        "is_start": args.is_start,
        "is_ending": args.is_ending,
        "choices": json.loads(args.choices) if args.choices else [],
        "world_refs": args.world_refs.split(",") if args.world_refs else [],
    }

    if args.is_start:
        story["start_passage_id"] = passage["id"]
        story["status"] = "writing"
        save_story(world_path, story)

    save_passage(spath, passage)
    print(f"Added passage '{passage['title']}' ({passage['id']}) status={passage['status']}")
    return 0


def cmd_accept_all(args: argparse.Namespace) -> int:
    world_path = Path(args.world)
    spath = story_dir(world_path, args.story_id)
    passages = load_passages(spath)
    count = 0
    for pid, p in passages.items():
        if p["status"] == "proposed":
            p["status"] = "accepted"
            save_passage(spath, p)
            count += 1
    print(f"Accepted {count} passages")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    world_path = Path(args.world)
    report = validate_story(world_path, args.story_id)
    print(json.dumps(report.to_dict(), indent=2))
    return 0 if report.ok else 1


def cmd_compile(args: argparse.Namespace) -> int:
    world_path = Path(args.world)

    if args.twee_only:
        twee_path = compile_twee(world_path, args.story_id)
        print(f"Twee source: {twee_path}")
        return 0

    html_path = compile_html(world_path, args.story_id, tweego_path=args.tweego)
    print(f"Compiled HTML: {html_path}")
    print(f"Open in browser: file://{html_path.resolve()}")
    return 0


def cmd_playtest(args: argparse.Namespace) -> int:
    world_path = Path(args.world)

    if args.suite:
        results = run_personality_suite(world_path, args.story_id, seed=args.seed)
        for r in results:
            print(f"\n=== {r.personality} ===")
            print(f"  Ending: {r.ending_id or '(none)'}")
            print(f"  Steps: {r.steps}")
            print(f"  Coverage: {json.dumps(r.coverage, indent=4)}")
        return 0

    result = run_playtest(
        world_path,
        args.story_id,
        personality=args.personality,
        seed=args.seed,
        max_steps=args.max_steps,
    )
    print(json.dumps({
        "story_id": result.story_id,
        "personality": result.personality,
        "ending_id": result.ending_id,
        "steps": result.steps,
        "coverage": result.coverage,
        "final_flags": result.state.flags,
        "final_inventory": result.state.inventory,
    }, indent=2))
    return 0


def cmd_lint(args: argparse.Namespace) -> int:
    world_path = Path(args.world)
    spath = story_dir(world_path, args.story_id)
    twee_path = spath / "build" / "story.twee"
    if not twee_path.exists():
        print("No Twee source found. Run 'compile' first.", file=sys.stderr)
        return 1
    report = lint_twee(twee_path)
    print(json.dumps(report.to_dict(), indent=2))
    return 0 if report.ok else 1


def cmd_graph(args: argparse.Namespace) -> int:
    world_path = Path(args.world)
    graph = save_graph(story_dir(world_path, args.story_id))
    print(json.dumps(graph, indent=2))
    return 0


def cmd_ground(args: argparse.Namespace) -> int:
    """Ground a story in its worldgen world: bootstrap, ref grounding, reconciliation."""
    world_path = Path(args.world)
    report = ground_story(world_path, args.story_id, depth=args.depth)
    print(json.dumps(report.to_dict(), indent=2))
    return 0 if not report.issues else 1


def cmd_recipe(args: argparse.Namespace) -> int:
    world_path = Path(args.world)
    beats = json.loads(args.beats) if args.beats else None
    inputs = {"beats": beats} if beats else {}
    result = run_recipe(world_path, args.recipe_id, args.story_id, inputs)
    print(json.dumps(result, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="storygen", description="Worldgen-powered narrative engine"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Create a new story")
    p_init.add_argument("world", help="Path to world package")
    p_init.add_argument("--story-id", required=True)
    p_init.add_argument("--title", required=True)
    p_init.add_argument("--premise", required=True)
    p_init.add_argument("--themes", help="Comma-separated themes")
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    # show
    p_show = sub.add_parser("show", help="Show story status")
    p_show.add_argument("world")
    p_show.add_argument("story_id")
    p_show.set_defaults(func=cmd_show)

    # add-passage
    p_add = sub.add_parser("add-passage", help="Add a passage")
    p_add.add_argument("world")
    p_add.add_argument("story_id")
    p_add.add_argument("--passage-id")
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--body", help="Passage body markdown")
    p_add.add_argument(
        "--status",
        default="proposed",
        choices=["proposed", "accepted", "rejected", "compiled"],
    )
    p_add.add_argument("--tags", help="Comma-separated tags")
    p_add.add_argument("--is-start", action="store_true")
    p_add.add_argument("--is-ending", action="store_true")
    p_add.add_argument("--choices", help="JSON array of choices")
    p_add.add_argument("--world-refs", help="Comma-separated world entity ids")
    p_add.set_defaults(func=cmd_add_passage)

    # accept-all
    p_accept = sub.add_parser("accept-all", help="Accept all proposed passages")
    p_accept.add_argument("world")
    p_accept.add_argument("story_id")
    p_accept.set_defaults(func=cmd_accept_all)

    # validate
    p_val = sub.add_parser("validate", help="Validate story graph")
    p_val.add_argument("world")
    p_val.add_argument("story_id")
    p_val.set_defaults(func=cmd_validate)

    # compile
    p_compile = sub.add_parser("compile", help="Compile to Twee/HTML")
    p_compile.add_argument("world")
    p_compile.add_argument("story_id")
    p_compile.add_argument("--twee-only", action="store_true", help="Only generate Twee source")
    p_compile.add_argument("--tweego", default="tweego", help="Path to tweego binary")
    p_compile.set_defaults(func=cmd_compile)

    # playtest
    p_pt = sub.add_parser("playtest", help="Run automated playtest")
    p_pt.add_argument("world")
    p_pt.add_argument("story_id")
    p_pt.add_argument(
        "--personality",
        default="exploratory",
        choices=["cautious", "exploratory", "suspicious", "chaotic", "completionist"],
    )
    p_pt.add_argument("--suite", action="store_true", help="Run all personalities")
    p_pt.add_argument("--seed", type=int)
    p_pt.add_argument("--max-steps", type=int, default=200)
    p_pt.set_defaults(func=cmd_playtest)

    # lint
    p_lint = sub.add_parser("lint", help="Lint compiled Twee source")
    p_lint.add_argument("world")
    p_lint.add_argument("story_id")
    p_lint.set_defaults(func=cmd_lint)

    # graph
    p_graph = sub.add_parser("graph", help="Build and show passage graph")
    p_graph.add_argument("world")
    p_graph.add_argument("story_id")
    p_graph.set_defaults(func=cmd_graph)

    # ground
    p_ground = sub.add_parser(
        "ground",
        help="Ground a story in its worldgen world (bootstrap, ref grounding, reconciliation)",
    )
    p_ground.add_argument("world")
    p_ground.add_argument("story_id")
    p_ground.add_argument("--depth", type=int, default=1,
                          help="Traversal depth for the bootstrap package")
    p_ground.set_defaults(func=cmd_ground)

    # recipe
    p_recipe = sub.add_parser(
        "recipe", help="Run a story recipe (story.context|story.outline|story.passage)"
    )
    p_recipe.add_argument("world")
    p_recipe.add_argument("story_id")
    p_recipe.add_argument(
        "recipe_id",
        choices=["story.context", "story.outline", "story.passage"],
    )
    p_recipe.add_argument("--beats", help="JSON array of beats for story.outline")
    p_recipe.set_defaults(func=cmd_recipe)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
