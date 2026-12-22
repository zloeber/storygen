#!/usr/bin/env python3
"""Build the storygen docs site: MkDocs + playable Salt Marsh artifact.

Produces site/ with:
- MkDocs documentation
- site/salt-marsh/story.html — the compiled playable story
- site/salt-marsh/story.twee — the Twee source (inspectable)

Run: python3 scripts/build_site.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORLD = Path("/tmp/saltmarsh-worldgen-site")
STORY_ID = "salt-marsh"
TWEEGO = os.path.expanduser("~/.local/bin/tweego")
TWEEGO_FORMATS = os.path.expanduser("~/.local/share/tweego/storyformats")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print(f"FAILED: {' '.join(map(str, cmd))}\n{r.stdout}\n{r.stderr}", file=sys.stderr)
        sys.exit(1)
    return r


def main():
    # 1. Build the world package fresh at the site world path
    if WORLD.exists():
        shutil.rmtree(WORLD)
    sys.path.insert(0, str(REPO / "scripts"))
    import build_salt_marsh_world  # noqa: E402

    build_salt_marsh_world.build_world(WORLD)

    # 2. Compile the story to HTML with storygen (runs lint internally)
    env = os.environ.copy()
    env["PATH"] = f"{os.path.expanduser('~/.local/bin')}:{env['PATH']}"
    env["TWEEGO_PATH"] = TWEEGO_FORMATS
    r = subprocess.run(
        ["uv", "run", "storygen", "compile", str(WORLD), STORY_ID],
        capture_output=True, text=True, cwd=REPO, env=env,
    )
    if r.returncode != 0:
        print(f"compile failed:\n{r.stdout}\n{r.stderr}", file=sys.stderr)
        sys.exit(1)
    print(r.stdout.strip())

    # 3. Stage the playable story into docs/ so mkdocs sees it
    story_build = WORLD / "stories" / STORY_ID / "build"
    docs_stage = REPO / "docs" / "salt-marsh"
    docs_stage.mkdir(parents=True, exist_ok=True)
    shutil.copy2(story_build / "story.html", docs_stage / "story.html")
    shutil.copy2(story_build / "story.twee", docs_stage / "story.twee")

    # 4. Build MkDocs site
    site = REPO / "site"
    if site.exists():
        shutil.rmtree(site)
    run(["uv", "run", "mkdocs", "build", "--strict"], cwd=REPO)

    # 5. The staged artifacts are already in site/salt-marsh/ via docs_dir
    target = site / "salt-marsh"

    html_size = (target / "story.html").stat().st_size
    print(f"Site built: {site}")
    print(f"  salt-marsh/story.html: {html_size / 1024:.0f}K")
    print(f"  salt-marsh/story.twee: bundled")


if __name__ == "__main__":
    main()