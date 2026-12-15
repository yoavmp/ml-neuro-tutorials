# WP70 Report — Centralized CI Exercise Registry

Branch: `feature/wp70-ci-exercise-registry`, built on top of
`feature/wp69-exercise10-architecture-comparison`. Not merged, not pushed,
not deployed at the time of this report (see **Deployment status** at the
end, filled in after the author's merge/push/deploy instruction is
carried out).

## Summary

`scripts/classify_release_change.py`'s narrow-CI-gate path classifier
hardcoded `PUBLISHED_EXERCISE_NUMBERS = range(1, 10)` and matched
per-exercise paths with `0[1-9]`-anchored regexes. Any change to Exercise
10, 11, or 12's own files forced the **full** CI gate -- correct by design
for Exercise 10 (no JupyterLite wiring), but an **oversight** for 11 and
12, which have been fully migrated and published since WP57/WP61D and
simply were never added to the pattern list.

New `scripts/exercise_registry.py`, driven entirely by
`book/config/exercise_manifest.json` (extended with an optional
per-exercise `"customPaths"` override for the handful of exercises whose
files deviate from the `exercise_NN_*` naming convention), replaces the
hardcoded range/regexes everywhere they were used:
`classify_release_change.py` (path classification, prose-only-diff
notebook list), `run_selected_checks.py` (pretest/postbuild command
construction), and a new `scripts/check_all_generators.py` (replaces
`deploy.yml`'s old `for n in 01..09` full-gate staleness loop).

## Resulting exercise configuration

| Exercise | JupyterLite | Path source | Notes |
|---|---|---|---|
| 1, 2, 5, 6, 8 | yes | convention | |
| 3, 4 | yes | `customPaths.liteNotebooks` | WP60's `v2/` template subdirectory |
| 7 | yes | `customPaths` (generator/test/expensive-generator) | + explorer-cache support script |
| 9 | yes | `customPaths` (generator/reference/test/expensive-\*) | + SVR benchmark support script+data |
| 10 | **no** (by design -- no PyTorch wheel for this course's pinned Pyodide build) | `customPaths` (generator/reference/test/portable; lite+transition explicitly empty) | WP58/WP59/WP69 |
| 11, 12 | yes | convention | WP61D, WP57 |

`jupyterlite_supported` is derived (`migrationState == "migrated" and
templateNotebookPath is not None`), not a new stored flag -- single source
of truth, unchanged from what WP59/WP61 already use to drive the real
JupyterLite build.

## CI classification rules (after WP70)

1. Changed paths are classified via a registry-built, memoized
   `path -> exercise number` lookup (pattern-based -- works correctly for
   *deleted* paths, never a filesystem existence check) before falling
   through to the existing shared-pattern list, then to `unknown`.
2. An exercise's prose-only-diff check (`exercise_is_prose_only`) now
   probes only the `.ipynb` paths that exercise actually has
   (`ExerciseInfo.generated_notebook_paths`) -- Exercise 10 is not probed
   for a nonexistent JupyterLite template, and Exercise 9's non-notebook
   SVR-benchmark JSON is excluded from the notebook-structure diff (it has
   no `cells`/`metadata` to compare, which would otherwise make any real
   change to it look prose-only by accident).
3. `run_selected_checks.py`'s pretest phase runs every touched exercise's
   registered generator `--check`(s) and test file(s), except those
   registered as "expensive" (kernel-execution-grade cost: refits or
   retrains something), which run only on the `exercise` gate, not `prose`.
4. The postbuild phase's Playwright spec selection uses
   **existence-checked** spec names (`available_lite_spec_names`/
   `available_page_spec_names`) -- never assumes a spec file exists just
   because an exercise is JupyterLite-supported in general (Exercises
   11/12 have no `chapterNN.spec.ts`; Exercise 10 has no
   `exercise-10-lite.spec.ts`).
5. Shared/infrastructure paths (including `exercise_registry.py` and
   `check_all_generators.py` themselves) and genuinely unrecognized paths
   are unchanged: both still force the full gate.
6. Multiple touched exercises still take the union of their individual
   gate requirements, exactly as before WP70.

## Verification

### Targeted test suites (registry, classifier, command builder, smoke routes, manifest)

```
.venv/bin/python -m unittest tests.test_classify_release_change \
    tests.test_exercise_registry tests.test_run_selected_checks \
    tests.test_exercise_manifest tests.test_smoke_release_routes
# Ran 118 tests -- OK
```

Covers every scenario WP70's own work order named explicitly: Exercise
10-only, 11-only, and 12-only changes each select their narrow gate;
Exercises 1-9 retain existing behavior; a change spanning Exercises 10/11/12
together unions their gates; shared-infrastructure and unknown-path changes
still force the full gate; a synthetic "Exercise 13" registered only in a
temp manifest (no code change) classifies correctly, proving the
generalization claim; `exercise_registry.py` itself is shared-scoped, not
exercise-scoped.

### Full project test suite

```
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
# Ran 1489 tests in 1144.5s -- OK (skipped=11)
```

Every test in the repository (all 12 exercises' lite/reference-execution/
transition-page/manifest suites, the widget-app data exports, the content
audits, the classifier/registry suites above, everything) passes -- zero
regressions anywhere from either WP69 or WP70. The 11 skips are
environment-conditional (e.g. a local-build-dependent check skipped when no
`book/_build/html` exists yet), not failures.

### `scripts/check_all_generators.py` (replaces the old `01..09` loop)

Ran directly: all 12 registered exercises' generator scripts (including
Exercise 10's, Exercise 7's explorer-cache, and Exercise 9's SVR
benchmark) report up to date -- confirms WP69's Exercise 10 notebooks are
not stale, and that nothing else in the repository was accidentally left
stale by this work.

### Two bugs found and fixed along the way (not WP70's intended scope, but directly adjacent and small)

Writing `tests/test_smoke_release_routes.py` -- including running it
against this repo's own real local `book/_build/html` for every registered
exercise -- surfaced two pre-existing bugs in `scripts/smoke_release_routes.py`,
neither caused by WP70:

1. **Would have hard-failed the first narrow-gate CI run ever to touch
   Exercise 10.** It unconditionally checked for a JupyterLite transition
   page and template/portable copy that simply do not exist for a
   download-only exercise. Fixed by branching on `jupyterlite_supported`:
   the new branch checks Exercise 10's actual chapter page (found by its
   single `*.md` file, not a hardcoded "placeholder" name, so a future
   download-only exercise needs no code change) and the real notebook file
   committed in the repository (what `raw.githubusercontent.com` actually
   serves).
2. **Assumed the flat `lite/files/exercise_NN.ipynb` path for every
   exercise**, which has been wrong for Exercises 3/4 since WP60 moved
   their templates to `lite/files/v2/exercise_0{3,4}.ipynb`. This check had
   simply never run against that reality in CI (`smoke_release_routes.py`
   only runs for the `prose`/`exercise` gates; WP60 shipped via the `full`
   gate, which never calls it). Fixed by reading the manifest's own
   `templateNotebookPath` instead of reconstructing the path from the
   exercise number. The same gap existed in `exercise_registry.py`'s own
   `lite_notebooks` pattern (a change to `book/lite/files/v2/exercise_03.ipynb`
   classified as `"unknown"`, forcing a conservative-but-suboptimal full
   gate); fixed with a `customPaths.liteNotebooks` override on Exercises
   3 and 4's manifest entries.

Both confirmed fixed by: (a) new targeted unit tests
(`tests/test_smoke_release_routes.py`,
`tests/test_classify_release_change.py::test_exercise_03_and_04_v2_lite_templates_are_exercise_scoped`),
and (b) re-running `smoke_check_exercise()` for all 12 registered exercises
against this repo's real local `book/_build/html` -- all 12 now pass clean
(before the fix, Exercises 3 and 10 both failed).

Six existing `test_classify_release_change.py` tests used Exercise 3 or 4
purely as an arbitrary example number for a flat-path fixture (not testing
anything specific to those exercises); updated to use Exercise 5/6 instead,
since 3/4's real files moved under their new `customPaths` override.

### Deploy workflow

`.github/workflows/deploy.yml`'s full-gate staleness step now calls
`scripts/check_all_generators.py`; validated as valid YAML
(`yaml.safe_load`) and exercised directly (see above). The JupyterLite
build step's stale "(Exercises 1-9)" label was also corrected (cosmetic
only -- that step already builds every migrated exercise via
`book/lite/jupyter_lite_config.json`, unaffected by this WP).

## Confirmations (per the work order's explicit checklist)

- **Future Exercise 10-only changes will trigger narrow CI without
  unnecessary JupyterLite checks**: confirmed by
  `test_exercise_10_only_change_selects_narrow_exercise_10_gate` and
  `PretestCommandsExercise10`/`PostbuildCommandsSpecSelection` in
  `tests/test_run_selected_checks.py` (no JupyterLite template probed, no
  `exercise-10-lite` spec ever selected, since none exists).
- **Future Exercise 11-only and 12-only changes will trigger their
  respective narrow CI gates, including their JupyterLite validation**:
  confirmed by `test_exercise_11_only_change_selects_narrow_exercise_11_gate`/
  `test_exercise_12_only_change_selects_narrow_exercise_12_gate` and
  `PretestCommandsExercise11And12` (full standard command set, including
  the `*_reference_execution.py` test gated to the exercise gate as usual).
- **Exercises 1-9 remain unaffected**: confirmed by
  `test_exercises_1_through_9_retain_existing_narrow_gate_behavior` and the
  full project test suite (above).
- **Instructor solutions are not exposed through student-facing links**:
  unaffected by WP70 -- `scripts/reference_notebooks/` was never under
  `book/downloads/` or linked from any chapter page before this WP, and
  nothing here changes that; WP70 only changed *which CI gate* a change to
  those files selects, never *where* they are published (nowhere, by
  design).

## Deployment status

Merged `feature/wp70-ci-exercise-registry` (which carries WP69's commits)
into `main` with a `--no-ff` merge commit `432b3c9aae46f17cfcd7aa21a6ca17e24ceb8c2d`,
pushed. GitHub Actions run
[`49549597635`](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/49549597635):
`classify` correctly selected the **full** gate (self-referential
confirmation -- this push touches the classifier/registry infrastructure
itself, which the classifier itself correctly recognizes as a
shared/full-gate change); `build-and-deploy` **succeeded** in 1h22m54s,
every step green, including the new "Check every registered exercise
generator is not stale" step (`scripts/check_all_generators.py`) and the
full "Unit-test the Python scripts" step (the complete 1,489-test suite, in
CI, not just locally) and the full Playwright "End-to-end test the combined
book + JupyterLite build" step. Deployed `gh-pages` commit
`2b0408294f24d74964132e39cdddeeafcab1912c`
(`deploy: 432b3c9aae46f17cfcd7aa21a6ca17e24ceb8c2d`), confirmed via
`git fetch origin gh-pages && git log origin/gh-pages -1` -- matches the
pushed merge commit exactly. The separate "Legacy notebook smoke test
(Exercise 10)" workflow (covers the frozen, untouched WP38 legacy
notebook, unrelated to this work) also passed, confirming it is
unaffected.

## Deployed SHA

`432b3c9aae46f17cfcd7aa21a6ca17e24ceb8c2d` (gh-pages:
`2b0408294f24d74964132e39cdddeeafcab1912c`).

## Live verification (fetched directly, not assumed)

- **Download link**: `https://raw.githubusercontent.com/yoavmp/ml-neuro-tutorials/main/book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb`
  fetched and diffed byte-for-byte against the locally committed copy:
  **identical** (126,430 bytes). Parsed JSON confirms all 88 cells, the
  `[64, 32]`/dropout architecture text, the "Does a Larger Network Perform
  Better?" section, `run_comparison_architecture`, and both new questions
  (`q-overfitting-evidence`, `q-training-loss-generalization`) are present.
- **Colab link**: the live book page's "Open in Colab" href resolves to
  `colab.research.google.com/github/yoavmp/ml-neuro-tutorials/blob/main/book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb`
  -- the same file just verified identical above (Colab loads directly
  from the GitHub blob at this path).
- **Live book page**: `https://yoavmp.github.io/ml-neuro-tutorials/chapters/chapter_10/placeholder.html`
  returns HTTP 200 and contains both links.
- **Exercises 11/12 JupyterLite**: `lite/files/exercise_11.ipynb` (HTTP
  200, 49,690 bytes) and `lite/files/exercise_12.ipynb` (HTTP 200, 83,042
  bytes) both serve correctly; their transition pages
  (`chapters/chapter_{11,12}/exercise_{11,12}.html`) both return HTTP 200
  and contain their "Open Exercise N" link.
- **Exercises 1-9 unaffected**: spot-checked `lite/files/exercise_{01,02,09}.ipynb`
  (all HTTP 200) and the v2-migrated `lite/files/v2/exercise_{03,04}.ipynb`
  (both HTTP 200 -- also confirms the Exercise 3/4 smoke-route and
  registry fix deployed correctly); transition pages for chapters 1, 5, 9
  all HTTP 200.
- **Instructor solution not exposed through the student website or
  download/Colab links**: `https://yoavmp.github.io/ml-neuro-tutorials/scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb`
  returns HTTP 404 (never built into the site -- `scripts/` is outside the
  Sphinx build), and the live placeholder page contains zero references to
  `reference_notebooks` or `_reference.ipynb`. **Caveat, stated plainly**:
  because this GitHub repository itself is public, its raw file content
  (`raw.githubusercontent.com/.../scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb`,
  confirmed HTTP 200) is technically fetchable by anyone who knows or finds
  that exact path -- exactly as true for every other exercise's reference
  notebook in this repository, both before and after this work. WP69/WP70
  changed nothing about that; "not exposed through the student website or
  downloadable student materials" is satisfied (no link, no site route,
  404 on the built site), but the repository's own public visibility is a
  separate, pre-existing characteristic outside this WP's scope to change.

## Local path to the solved instructor notebook

`scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb`
(absolute: `/Users/crazyjoe/Projects/ml-neuro-tutorials/scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb`)
-- never published to `book/downloads/`, never linked from any book page,
not part of the Sphinx build (`book/_config.yml` excludes `scripts/`
entirely), confirmed unreachable from the public site.
