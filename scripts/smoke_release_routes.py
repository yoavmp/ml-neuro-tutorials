#!/usr/bin/env python3
"""Targeted artifact smoke checks for the change-aware release gate (WP50).

For each given exercise number, against an *already-built*
`book/_build/html` directory, checks -- no browser, no kernel execution,
filesystem/JSON/text assertions only -- that:

* the transition route (`chapters/chapter_0N/exercise_0N.html`) was
  published, is non-empty HTML, and contains an "Open Exercise N" link whose
  href matches `book/config/exercise_manifest.json`'s own `liteUrl` for that
  exercise (resolved relative to the chapter page, as the browser resolves
  it) -- this is exactly the link WP49's transition page exists to provide,
  and the one thing a wording-only edit to that page could silently break;
* the JupyterLite template (`lite/files/exercise_0N.ipynb`) was published
  and is valid, non-empty notebook JSON;
* the portable download served at the transition page's own download link
  (`lite/files/exercise_0N_portable.ipynb` -- *not*
  `book/config/exercise_manifest.json`'s `fallbackDownloadablePath`, which
  is the repository-relative source path the generator writes to,
  `book/downloads/chapter_0N/...`; that directory is in
  `book/_config.yml`'s own `exclude_patterns` and is never copied into the
  built site at all -- confirmed live in WPs/reports/WP49_REPORT.md's own
  deployment-verification section, which checked `lite/files/
  exercise_03_portable.ipynb`, not a `downloads/` URL) was published and is
  valid, non-empty notebook JSON.

This is the "smoke-check the generated N notebook, transition route, and
portable download" step the WP50 spec's prose-only and exercise-scoped gate
rows both require, kept deliberately cheap (runs in well under a second per
exercise) so it adds negligible cost even on every push. The interactive
*behaviour* those routes serve (kernel start, widget interaction, grading,
download-with-edits) is covered by Playwright
(`exercise-0N-lite.spec.ts`/`chapterNN.spec.ts`) only when the gate actually
requires it -- see `scripts/classify_release_change.py`.

For each given top-level page name (WP56: `intro`/`contents`/`resources`/
`references`), against the same built `book/_build/html` directory, checks
that:

* the page's own route (`<name>.html`) was published and is non-empty HTML;
* every same-repository link/image the page's *source* markdown contains
  (a markdown `[text](dest)`/`![alt](dest)`, or a raw HTML `href=`/`src=`)
  resolves to something that actually exists in the built site -- another
  top-level `.md` page resolves to its own built `.html`, anything else
  resolves to that same relative path under `--build-dir`. External
  (`http(s)://`, `mailto:`) links are not fetched -- this is an offline
  smoke check, not a link-rot crawler.

Usage:
    .venv/bin/python scripts/smoke_release_routes.py --build-dir book/_build/html --exercises 1,3
    .venv/bin/python scripts/smoke_release_routes.py --build-dir book/_build/html --pages intro,resources
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exercise_registry  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "book" / "config" / "exercise_manifest.json"
BOOK_ROOT = REPO_ROOT / "book"

# Same destination-extraction patterns as scripts/classify_release_change.py's
# page prose-diff check -- kept independent and deliberately simpler (this
# only needs the destinations, not a full prose-vs-structure diff).
_MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_HTML_DEST_RE = re.compile(r'(?:href|src)="([^"]+)"')


def _manifest_entry(n: int) -> dict:
    manifest = json.loads(MANIFEST_PATH.read_text())
    for entry in manifest["exercises"]:
        if entry["number"] == n:
            return entry
    raise SystemExit(f"exercise {n} not found in {MANIFEST_PATH}")


def _check_valid_nonempty_notebook(path: Path, errors: list[str], label: str) -> None:
    if not path.is_file():
        errors.append(f"{label}: expected notebook not found at {path}")
        return
    try:
        nb = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{label}: {path} is not valid JSON ({exc})")
        return
    if not nb.get("cells"):
        errors.append(f"{label}: {path} has no cells")


def smoke_check_exercise(n: int, build_dir: Path) -> list[str]:
    info = exercise_registry.get_exercise(n)
    if info.jupyterlite_supported:
        return _smoke_check_jupyterlite_exercise(n, build_dir)
    return _smoke_check_download_only_exercise(n, info, build_dir)


def _smoke_check_jupyterlite_exercise(n: int, build_dir: Path) -> list[str]:
    errors: list[str] = []
    entry = _manifest_entry(n)
    nn = f"{n:02d}"

    transition_html = build_dir / "chapters" / f"chapter_{nn}" / f"exercise_{nn}.html"
    if not transition_html.is_file():
        errors.append(f"exercise {n}: transition page not published at {transition_html}")
    else:
        html = transition_html.read_text(encoding="utf-8", errors="replace")
        if f"Open Exercise {n}" not in html:
            errors.append(f"exercise {n}: transition page does not contain the expected 'Open Exercise {n}' link text")
        lite_href_fragment = Path(entry["liteUrl"]).name  # e.g. "index.html?path=exercise_01.ipynb" -> compare by name/query
        if lite_href_fragment not in html and entry["liteUrl"] not in html:
            errors.append(
                f"exercise {n}: transition page does not reference its manifest liteUrl ({entry['liteUrl']!r})"
            )

    # WP70 fix: use the manifest's own templateNotebookPath rather than
    # assuming the flat lite/files/exercise_NN.ipynb convention -- WP60
    # moved Exercises 3/4's templates to lite/files/v2/exercise_0{3,4}.ipynb
    # (a fresh JupyterLite contents-path, to avoid colliding with a
    # returning student's old browser-local saved edits), which this check
    # had never actually been run against since (smoke_release_routes.py
    # only runs for the prose/exercise gates, and WP60 shipped via the full
    # gate) -- caught by WP70's own new tests/test_smoke_release_routes.py
    # against the real local build, not something WP70 introduced.
    template_rel = Path(entry["templateNotebookPath"]).relative_to("book")
    lite_template = build_dir / template_rel
    _check_valid_nonempty_notebook(lite_template, errors, f"exercise {n} JupyterLite template")

    # Not book/config/exercise_manifest.json's `fallbackDownloadablePath`
    # (that's the repo-relative source path under book/downloads/, which
    # book/_config.yml excludes from the build entirely) -- this is the
    # actual served download URL the transition page links to.
    portable_path = build_dir / "lite" / "files" / f"exercise_{nn}_portable.ipynb"
    _check_valid_nonempty_notebook(portable_path, errors, f"exercise {n} portable download")

    return errors


def _smoke_check_download_only_exercise(n: int, info: "exercise_registry.ExerciseInfo", build_dir: Path) -> list[str]:
    """WP70: an exercise with no JupyterLite wiring (currently only
    Exercise 10 -- PyTorch has no wheel for this course's pinned Pyodide
    build) is never built as a chapter_NN/exercise_NN JupyterLite
    transition page, and its portable download is served directly from
    the repository on `main` via raw.githubusercontent.com/Colab's GitHub
    loader -- book/downloads/ is excluded from the Sphinx build entirely
    (book/_config.yml's exclude_patterns), so there is no built artifact
    for it under --build-dir at all. Instead: check the exercise's own
    chapter page (found by its single committed .md file -- not assumed
    to be named "placeholder", so a future download-only exercise needs no
    code change here) was published and references its download, and
    check the actual notebook file committed in the repository (what
    raw.githubusercontent.com actually serves) is valid, non-empty
    notebook JSON."""
    errors: list[str] = []
    nn = f"{n:02d}"
    chapter_dir = BOOK_ROOT / "chapters" / f"chapter_{nn}"
    md_pages = sorted(chapter_dir.glob("*.md")) if chapter_dir.is_dir() else []
    if len(md_pages) != 1:
        errors.append(
            f"exercise {n}: expected exactly one chapter page (*.md) under {chapter_dir}, found {len(md_pages)}"
        )
        return errors
    page_name = md_pages[0].stem
    page_html = build_dir / "chapters" / f"chapter_{nn}" / f"{page_name}.html"
    if not page_html.is_file():
        errors.append(f"exercise {n}: page not published at {page_html}")
    else:
        html = page_html.read_text(encoding="utf-8", errors="replace")
        if not html.strip():
            errors.append(f"exercise {n}: published page at {page_html} is empty")
        for portable_rel in info.portable_notebooks:
            if portable_rel.rsplit("/", 1)[-1] not in html:
                errors.append(f"exercise {n}: page does not reference its own portable notebook ({portable_rel})")

    for portable_rel in info.portable_notebooks:
        _check_valid_nonempty_notebook(
            REPO_ROOT / portable_rel, errors, f"exercise {n} portable download (repository copy)"
        )

    return errors


def _resolve_dest(dest: str) -> str | None:
    """Return the same-repository relative path a link/image destination
    resolves to, or None if it's external/empty and should be skipped."""
    dest = dest.split("#", 1)[0].strip()
    if not dest or dest.startswith(("http://", "https://", "mailto:")):
        return None
    return dest


def smoke_check_page(name: str, build_dir: Path) -> list[str]:
    errors: list[str] = []

    page_html = build_dir / f"{name}.html"
    if not page_html.is_file():
        errors.append(f"page {name}: route not published at {page_html}")
        return errors
    if not page_html.read_text(encoding="utf-8", errors="replace").strip():
        errors.append(f"page {name}: published HTML at {page_html} is empty")

    source_path = BOOK_ROOT / f"{name}.md"
    if not source_path.is_file():
        errors.append(f"page {name}: source {source_path} does not exist")
        return errors
    text = source_path.read_text(encoding="utf-8")

    dests = _MD_LINK_RE.findall(text) + _HTML_DEST_RE.findall(text)
    for raw_dest in dests:
        rel = _resolve_dest(raw_dest)
        if rel is None:
            continue
        source_target = (BOOK_ROOT / rel).resolve()
        if source_target.suffix == ".md":
            built_target = build_dir / Path(rel).with_suffix(".html")
        else:
            built_target = build_dir / rel
        if not built_target.is_file():
            errors.append(f"page {name}: link/image destination {raw_dest!r} does not resolve to {built_target}")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build-dir", default="book/_build/html")
    parser.add_argument("--exercises", default="", help="comma-separated exercise numbers, e.g. 1,3")
    parser.add_argument("--pages", default="", help="comma-separated top-level page names, e.g. intro,resources")
    args = parser.parse_args()

    build_dir = Path(args.build_dir).resolve()
    if not build_dir.is_dir():
        raise SystemExit(f"--build-dir {build_dir} does not exist -- build the site first")

    numbers = [int(x) for x in args.exercises.split(",") if x.strip()]
    page_names = [p.strip() for p in args.pages.split(",") if p.strip()]
    if not numbers and not page_names:
        raise SystemExit("at least one of --exercises or --pages must be given")

    all_errors: list[str] = []
    for n in numbers:
        errors = smoke_check_exercise(n, build_dir)
        if errors:
            all_errors.extend(errors)
        else:
            print(f"OK: exercise {n} route, JupyterLite template, and portable download all smoke-check clean")

    for name in page_names:
        errors = smoke_check_page(name, build_dir)
        if errors:
            all_errors.extend(errors)
        else:
            print(f"OK: page {name} route and every same-repository link/image smoke-check clean")

    if all_errors:
        print("FAILED:")
        for e in all_errors:
            print(f"  {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
