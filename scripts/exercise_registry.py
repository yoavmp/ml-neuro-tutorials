"""Centralized, manifest-driven registry of per-exercise CI scope (WP70).

Single source of truth for "which files belong to which exercise" and
"does this exercise support JupyterLite", read from
``book/config/exercise_manifest.json``. Replaces
``scripts/classify_release_change.py``'s old hardcoded
``PUBLISHED_EXERCISE_NUMBERS = range(1, 10)`` and
``scripts/run_selected_checks.py``'s hardcoded ``exercise_{nn}_*`` naming
assumptions -- both silently excluded Exercises 10-12 from the narrow CI
gate: Exercise 10 by design (it has no JupyterLite wiring -- see below),
but Exercises 11 and 12 by oversight, since both have been fully migrated
and published (WP57, WP61D) and their own files simply were never added to
the old pattern list.

Two different questions need two different techniques here:

1. "Which exercise does this changed path belong to?" (used by
   ``classify_release_change.py`` to classify a git diff) must work for
   paths that were *deleted*, so it is answered with a **path pattern**
   per exercise -- the ``exercise_NN_*`` naming convention, or an
   exercise's ``customPaths`` override -- never a filesystem existence
   check, which would silently misclassify a deletion as "unknown" (full
   gate) the moment the file is gone. ``ExerciseInfo``'s plain
   tuple-of-paths fields answer this question.
2. "Which commands/specs can we actually run right now?" (used by
   ``run_selected_checks.py`` to build ``npx playwright test ...``
   argument lists) is answered with an **existence check against the
   current checkout**, because passing a nonexistent spec name to
   Playwright is a hard failure, and not every exercise has every
   possible spec file (``chapter11.spec.ts``/``chapter12.spec.ts`` do not
   exist -- Exercises 11/12's transition-page coverage lives inside their
   own ``exercise-NN-lite.spec.ts`` instead). ``available_lite_specs()``/
   ``available_page_specs()`` answer this question.

## Registering a future exercise

- **Follows the existing ``exercise_NN_*`` convention**: add its entry to
  ``book/config/exercise_manifest.json`` (as every exercise already must)
  and nothing else -- every CI-scoped path is derived from the number
  alone.
- **Deviates from that convention** (different generator filename, extra
  support scripts, etc.): add a ``"customPaths"`` object to that
  exercise's manifest entry -- see Exercise 10's entry for the shape
  (``generatorScripts``/``referenceNotebooks``/``testFiles``, each a plain
  list of repo-relative paths; ``liteNotebooks``/``portableNotebooks``/
  ``transitionPages`` are also accepted if those need overriding too).
  Declaring any one of these keys entirely replaces the convention-derived
  set for that category only -- the others still fall back to convention.
- **JupyterLite support** is controlled purely by the manifest's existing
  ``migrationState``/``templateNotebookPath`` fields (derived here as
  ``jupyterlite_supported``, not a new stored flag, so there is exactly
  one source of truth for it) -- set ``migrationState`` to anything other
  than ``"migrated"``, or leave ``templateNotebookPath`` null, to keep an
  exercise off the in-browser launcher.

No code change is required in this file, ``classify_release_change.py``,
``run_selected_checks.py``, or ``check_all_generators.py`` for either
case.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "book" / "config" / "exercise_manifest.json"


@dataclass(frozen=True)
class ExerciseInfo:
    number: int
    title: str
    jupyterlite_supported: bool
    generator_scripts: tuple[str, ...]
    reference_notebooks: tuple[str, ...]
    test_files: tuple[str, ...]
    lite_notebooks: tuple[str, ...]
    portable_notebooks: tuple[str, ...]
    transition_pages: tuple[str, ...]
    lite_spec_paths: tuple[str, ...]
    page_spec_paths: tuple[str, ...]
    expensive_test_files: tuple[str, ...]
    expensive_generator_scripts: tuple[str, ...]

    @property
    def generated_notebook_paths(self) -> tuple[str, ...]:
        """Every *notebook* (.ipynb) path whose content is checked for
        prose-only diffs (classify_release_change.py's
        exercise_is_prose_only) -- only the categories this exercise
        actually has, so an exercise with no JupyterLite template
        (Exercise 10) is not probed for one, and a non-notebook support
        file in reference_notebooks (e.g. Exercise 9's
        exercise_09_svr_benchmark.json) is excluded -- it has no
        "cells"/"metadata" structure for notebooks_differ_beyond_prose to
        compare, so including it would make any change to its actual
        content look prose-only by accident."""
        paths = (*self.lite_notebooks, *self.portable_notebooks, *self.transition_pages, *self.reference_notebooks)
        return tuple(p for p in paths if p.endswith(".ipynb"))


def load_manifest(path: Path = MANIFEST_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _standard_paths(nn: str, *, jupyterlite_supported: bool) -> dict[str, tuple[str, ...]]:
    """The exercise_NN_* naming convention every exercise follows unless
    it declares a customPaths override. Pure path-pattern construction --
    no filesystem access, so it is safe to use for classifying deleted
    paths too."""
    generator_scripts = (
        f"scripts/generate_exercise_{nn}_notebook.py",
        f"scripts/generate_exercise_{nn}_transition_page.py",
    )
    reference_notebooks = (f"scripts/reference_notebooks/exercise_{nn}_reference.ipynb",)
    test_files = (
        f"tests/test_exercise_{nn}_lite_notebook.py",
        f"tests/test_exercise_{nn}_reference_execution.py",
        f"tests/test_exercise_{nn}_transition_page.py",
    )
    # Kernel-execution-grade cost (actually trains/fits a model): worth
    # paying for only when something beyond prose changed (GATE_EXERCISE),
    # never on every prose-only touch. The standard convention's one
    # reference-execution test is always in this bucket; an exercise with
    # extra, similarly expensive support tests (e.g. Exercise 9's SVR
    # benchmark, which also refits a model) adds them via its manifest
    # "expensiveTestFiles" override -- see _entry_to_info below.
    expensive_test_files = (f"tests/test_exercise_{nn}_reference_execution.py",)
    # The standard notebook/transition-page generators' --check only
    # compares already-generated content (cheap); none are expensive by
    # convention -- an exercise with an expensive one (Exercise 9's SVR
    # benchmark, which refits a model in --check mode too) adds it via its
    # manifest "expensiveGeneratorScripts" override.
    expensive_generator_scripts: tuple[str, ...] = ()
    lite_notebooks = (
        (f"book/lite/files/exercise_{nn}.ipynb", f"book/lite/files/exercise_{nn}_portable.ipynb")
        if jupyterlite_supported
        else ()
    )
    portable_notebooks = (f"book/downloads/chapter_{nn}/exercise_{nn}_portable.ipynb",)
    transition_pages = (f"book/chapters/chapter_{nn}/exercise_{nn}.ipynb",)
    lite_spec_paths = (f"interactive/e2e-book/exercise-{nn}-lite.spec.ts",) if jupyterlite_supported else ()
    page_spec_paths = (f"interactive/e2e-book/chapter{nn}.spec.ts",)
    return dict(
        generator_scripts=generator_scripts,
        reference_notebooks=reference_notebooks,
        test_files=test_files,
        lite_notebooks=lite_notebooks,
        portable_notebooks=portable_notebooks,
        transition_pages=transition_pages,
        lite_spec_paths=lite_spec_paths,
        page_spec_paths=page_spec_paths,
        expensive_test_files=expensive_test_files,
        expensive_generator_scripts=expensive_generator_scripts,
    )


def _entry_to_info(entry: dict) -> ExerciseInfo:
    n = entry["number"]
    nn = f"{n:02d}"
    jupyterlite_supported = entry.get("migrationState") == "migrated" and bool(entry.get("templateNotebookPath"))
    std = _standard_paths(nn, jupyterlite_supported=jupyterlite_supported)
    custom = entry.get("customPaths") or {}

    def field(key: str, std_key: str) -> tuple[str, ...]:
        if key in custom:
            return tuple(custom[key])
        return std[std_key]

    return ExerciseInfo(
        number=n,
        title=entry.get("title", ""),
        jupyterlite_supported=jupyterlite_supported,
        generator_scripts=field("generatorScripts", "generator_scripts"),
        reference_notebooks=field("referenceNotebooks", "reference_notebooks"),
        test_files=field("testFiles", "test_files"),
        lite_notebooks=field("liteNotebooks", "lite_notebooks"),
        portable_notebooks=field("portableNotebooks", "portable_notebooks"),
        transition_pages=field("transitionPages", "transition_pages"),
        lite_spec_paths=std["lite_spec_paths"],
        page_spec_paths=std["page_spec_paths"],
        expensive_test_files=field("expensiveTestFiles", "expensive_test_files"),
        expensive_generator_scripts=field("expensiveGeneratorScripts", "expensive_generator_scripts"),
    )


def load_exercises(manifest_path: Path = MANIFEST_PATH) -> list[ExerciseInfo]:
    manifest = load_manifest(manifest_path)
    return [_entry_to_info(e) for e in manifest["exercises"]]


def all_exercise_numbers(manifest_path: Path = MANIFEST_PATH) -> list[int]:
    return sorted(e.number for e in load_exercises(manifest_path))


def jupyterlite_exercise_numbers(manifest_path: Path = MANIFEST_PATH) -> list[int]:
    return sorted(e.number for e in load_exercises(manifest_path) if e.jupyterlite_supported)


def get_exercise(number: int, manifest_path: Path = MANIFEST_PATH) -> ExerciseInfo:
    for e in load_exercises(manifest_path):
        if e.number == number:
            return e
    raise KeyError(f"no exercise {number} in {manifest_path}")


def path_to_exercise_map(manifest_path: Path = MANIFEST_PATH) -> dict[str, int]:
    """Every CI-scoped path (generator/reference/test/lite/portable/
    transition) mapped to its owning exercise number. A path appearing for
    more than one exercise (should never happen; guarded by
    tests/test_exercise_registry.py) raises rather than silently picking
    one."""
    mapping: dict[str, int] = {}
    for e in load_exercises(manifest_path):
        for p in (
            *e.generator_scripts,
            *e.reference_notebooks,
            *e.test_files,
            *e.lite_notebooks,
            *e.portable_notebooks,
            *e.transition_pages,
            *e.lite_spec_paths,
            *e.page_spec_paths,
        ):
            if p in mapping and mapping[p] != e.number:
                raise ValueError(f"path {p!r} claimed by both exercise {mapping[p]} and exercise {e.number}")
            mapping[p] = e.number
    return mapping


def _spec_basename(spec_path: str) -> str:
    # "interactive/e2e-book/exercise-09-lite.spec.ts" -> "exercise-09-lite"
    return Path(spec_path).name.removesuffix(".spec.ts")


def available_lite_spec_names(exercise: ExerciseInfo, repo_root: Path = REPO_ROOT) -> list[str]:
    """Playwright spec basenames (without .spec.ts) for this exercise's
    JupyterLite coverage that actually exist on disk right now -- never
    assume a spec file exists just because the exercise supports
    JupyterLite in general."""
    return [_spec_basename(p) for p in exercise.lite_spec_paths if (repo_root / p).exists()]


def available_page_spec_names(exercise: ExerciseInfo, repo_root: Path = REPO_ROOT) -> list[str]:
    """Playwright spec basenames for this exercise's transition-page
    coverage that actually exist on disk right now. Not every exercise has
    one -- e.g. chapter11.spec.ts/chapter12.spec.ts do not exist, because
    Exercises 11/12's page coverage lives inside their own
    exercise-NN-lite.spec.ts instead."""
    return [_spec_basename(p) for p in exercise.page_spec_paths if (repo_root / p).exists()]
