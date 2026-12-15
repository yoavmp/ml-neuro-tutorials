# WP70 — Centralized exercise registry for CI classification

## Status and scope

Built on `feature/wp70-ci-exercise-registry`, branched from
`feature/wp69-exercise10-architecture-comparison` (which branches from
`main`). Separate commit(s) from WP69, per the author's instruction, but
intended to merge and deploy together with it.

## Problem

`scripts/classify_release_change.py`'s path classifier hardcodes
`PUBLISHED_EXERCISE_NUMBERS = range(1, 10)` and matches per-exercise paths
with regexes anchored to `0[1-9]` (zero-padded single digits only). Any
change to Exercise 10, 11, or 12's own files -- generator script, student
notebook, reference notebook, or test file -- therefore falls through to
the generic `^scripts/`/`^book/downloads/`/`^book/chapters/`/`^tests/`
shared-path patterns and forces the **full** CI gate, even though
Exercises 11 and 12 have been fully migrated and published (JupyterLite +
Colab + download) since WP57/WP61, and WP69 just gave Exercise 10 a
real, substantial, from-scratch notebook of its own. The
`range(1, 10)`/`0[1-9]` cutoff predates that migration and was never
updated.

Separately, `.github/workflows/deploy.yml`'s full-gate "check every
migrated exercise generator is not stale" step has the same gap: it loops
`for n in 01 02 ... 09`, so a full-gate CI run today does not verify
Exercises 10, 11, or 12's generators are up to date either.

## What changed

- **`book/config/exercise_manifest.json`**: added an optional
  `"customPaths"` object to Exercise 10's entry (its generator script,
  reference notebook, and test file deviate from the `exercise_NN_*`
  naming convention every other exercise follows, due to the
  "deep learning" infix). No other exercise needed a manifest change --
  they already follow the convention the registry derives paths from.
- **New `scripts/exercise_registry.py`**: single source of truth, loaded
  from the manifest, for which files belong to which exercise and whether
  that exercise supports JupyterLite. See its module docstring for the
  full design and the "registering a future exercise" instructions (also
  summarized below).
- **New `scripts/check_all_generators.py`**: replaces the hardcoded
  `for n in 01 ... 09` loop in `deploy.yml`'s full-gate staleness check;
  iterates every exercise's generator scripts from the registry.
- **`scripts/classify_release_change.py`**: path classification and the
  prose-only-diff check's per-exercise generated-notebook path list are
  now registry-driven instead of hardcoded regex/range.
- **`scripts/run_selected_checks.py`**: pretest/postbuild command
  construction is now registry-driven (generator/test-file lists, and
  existence-checked Playwright spec names) instead of assuming every
  exercise has the same fixed set of files under the same fixed naming
  convention.
- **`.github/workflows/deploy.yml`**: the full-gate staleness-check step
  now calls `scripts/check_all_generators.py` instead of the hardcoded
  `01..09` loop (also renamed the stale "Build JupyterLite (Exercises
  1-9)" step label, cosmetic only -- that step already builds every
  migrated exercise).
- **`scripts/smoke_release_routes.py`**: generalized the same way (see
  "Two bugs found along the way" below).
- **Tests**: `tests/test_classify_release_change.py` extended;
  `tests/test_exercise_registry.py`, `tests/test_run_selected_checks.py`,
  and `tests/test_smoke_release_routes.py` added; `tests/test_exercise_manifest.py`
  updated for the new optional `customPaths` field.

## Expensive-check gating (generator --check and test files)

Some exercises' generator `--check` or test files actually retrain/refit a
model (Exercise 9's SVR benchmark script and its test; Exercise 7's
explorer-cache generator, ~2 minutes) rather than just comparing
already-generated content. These must only run on the `exercise` gate, not
on every `prose` touch -- `ExerciseInfo.expensive_test_files` and
`.expensive_generator_scripts` (standard convention: the one
`*_reference_execution.py` test; declared via manifest
`expensiveTestFiles`/`expensiveGeneratorScripts` overrides for anything
else) is what `run_selected_checks.py`'s `pretest_commands()` checks
against. This replaces an earlier, more fragile draft that matched on the
`_reference_execution` filename substring and would have missed Exercise
9/7's extra expensive files entirely.

## Two bugs found along the way (not WP70's own scope, fixed anyway)

Writing `tests/test_smoke_release_routes.py` against this exercise's own
work (exercising `smoke_check_exercise()` for every registered exercise,
including against this repo's real local `book/_build/html`) surfaced two
pre-existing bugs, neither caused by WP70, both now fixed in the same
commit since they are small, contained, and directly adjacent:

1. **`smoke_release_routes.py` would have hard-failed the very first
   narrow-gate CI run that touched Exercise 10** -- it unconditionally
   checked for a `chapter_10/exercise_10.html` JupyterLite transition page
   and `lite/files/exercise_10*.ipynb` template/portable copy, none of
   which exist for a download-only exercise. Fixed by branching on
   `jupyterlite_supported`; the new branch checks the exercise's actual
   chapter page (found by its single `*.md` file, not a hardcoded name) and
   the real notebook file committed in the repository (what
   raw.githubusercontent.com actually serves), since `book/downloads/` is
   excluded from the Sphinx build entirely.
2. **The JupyterLite-template check assumed the flat `lite/files/
   exercise_NN.ipynb` path for every exercise**, which has been wrong for
   Exercises 3 and 4 since WP60 moved their templates to
   `lite/files/v2/exercise_0{3,4}.ipynb` (a fresh JupyterLite contents-path,
   to avoid colliding with a returning student's old browser-local saved
   edits). This check simply had never been exercised in CI since --
   `smoke_release_routes.py` only runs for the `prose`/`exercise` gates,
   and WP60 shipped via the `full` gate. Fixed by reading the manifest's
   own `templateNotebookPath` instead of reconstructing the path from the
   exercise number.

3. **Exercises 3 and 4's `lite_notebooks` pattern also assumed the flat
   path**, so a change to `book/lite/files/v2/exercise_03.ipynb` or
   `.../exercise_04.ipynb` classified as `"unknown"` (forcing the
   conservative full gate) instead of being recognized as an Exercise 3/4
   change -- same pre-existing gap, the old `0[1-9]` regex didn't match the
   `v2/` path either. Fixed with a `customPaths.liteNotebooks` override on
   Exercises 3 and 4's manifest entries (their generator/reference/test
   files already followed the standard convention and needed no override).

## Design: capability derivation, not a new flag

`jupyterlite_supported` for an exercise is **derived**, not a new stored
field: `migrationState == "migrated" and templateNotebookPath is not
None`, both already present in the manifest since WP41. This avoids a
second source of truth that could drift from the fields WP59/WP61 already
use to drive the actual JupyterLite build and the download/Colab page
text.

## Design: pattern-based classification vs. existence-based commands

Two different questions need two different techniques:

1. **"Which exercise does this changed path belong to?"** (used by the
   classifier) must work for paths that were *deleted* in the diff being
   classified, so it is answered by a **path pattern** per exercise (the
   `exercise_{NN}_*` convention, or the exercise's `customPaths` override)
   -- never a filesystem existence check, which would silently misclassify
   a deletion as "unknown" the moment the file is gone.
2. **"Which commands/specs can we actually run right now?"** (used by
   `run_selected_checks.py` to build `npx playwright test ...` argument
   lists) is answered with an **existence check against the current
   checkout**, because passing a nonexistent spec name to Playwright is a
   hard failure ("no tests found"), and not every exercise has every
   possible spec file (`chapter11.spec.ts`/`chapter12.spec.ts` do not
   exist, for instance -- Exercise 11/12's transition-page coverage lives
   inside their own `exercise-NN-lite.spec.ts` instead).

## Registering a future exercise

- **Follows the existing `exercise_NN_*` naming convention** (generator
  `scripts/generate_exercise_NN_notebook.py` [+ `_transition_page.py`],
  reference notebook `scripts/reference_notebooks/exercise_NN_reference.ipynb`,
  tests `tests/test_exercise_NN_{lite_notebook,reference_execution,transition_page}.py`,
  JupyterLite templates under `book/lite/files/`, portable download under
  `book/downloads/chapter_NN/`, transition page under
  `book/chapters/chapter_NN/`): add its entry to
  `book/config/exercise_manifest.json` (as every exercise already must, to
  drive the JupyterLite build/manifest validation) and nothing else --
  `scripts/exercise_registry.py` derives every CI-scoped path from the
  number alone.
- **Deviates from that convention** (a different generator filename, no
  JupyterLite support, extra support scripts like Exercise 7's explorer
  cache or Exercise 9's SVR benchmark): add a `"customPaths"` object to
  that exercise's manifest entry (see Exercise 10's entry for the shape:
  `generatorScripts`/`referenceNotebooks`/`testFiles`, each a plain list of
  repo-relative paths) -- this entirely replaces the convention-derived set
  for the categories it specifies.
- **JupyterLite support** is controlled purely by `migrationState` +
  `templateNotebookPath` in the manifest entry -- set `migrationState` to
  anything other than `"migrated"`, or leave `templateNotebookPath` null,
  to keep an exercise off the in-browser launcher (as Exercise 10
  deliberately is, due to PyTorch having no wheel for this course's pinned
  Pyodide build).

No code change is required in `classify_release_change.py`,
`run_selected_checks.py`, or `check_all_generators.py` for either case.
