# WP71 — Exercise 10: robustness against unfinished/partial execution

## Status and scope

Fixes a runtime bug reported in both the deployed student and instructor
Exercise 10 notebooks: `AttributeError: 'ellipsis' object has no
attribute 'shape'`, in the model-definition check and the dropout
illustration. Built directly on `main` (the branch is on top of WP69/
WP70, already deployed).

## Root cause

**The reference (instructor) notebook runs cleanly, top-to-bottom, from a
fresh kernel** -- verified directly (`HAD_ERROR=False`) before writing any
fix. The bug is a **structural robustness gap**, not a top-to-bottom
execution bug: several cells depended on `X_train_t` (a tensor that only
exists once Section 2's YOUR CODE HERE blank is completed) without any
guard. Any execution path that reaches those cells before that blank is
filled -- an unfinished student run, or *either* notebook if a cell is
skipped/re-run out of order (e.g. after a kernel restart) -- hits this
error. Three distinct failure modes were found, all sharing the same root
cause family:

1. **Two cells had no guard at all**: the dropout illustration
   (`wp58-304d-dropout-figure`) and the parameter-count table
   (`wp58-306-paramcount-table`) read `X_train_t.shape` directly, with
   zero protection -- a raw, uncaught traceback.
2. **One cell's guard didn't actually guard**: the model-definition check
   (`wp58-304-model-check`) wrapped the risky code in `try/except`, but
   the `.shape` assertion lived in the `try`'s `else:` clause -- which
   Python does **not** protect with the `except`. An unfinished
   `forward()` (`x = ...; x = ...; return ...`) does not raise on its own
   (it silently returns the `...` placeholder itself); the crash came from
   *inspecting* that placeholder's `.shape` afterward, outside the
   protected block.
3. **A subtler, second-order case**: a *name* existing and not being `...`
   only proves a blank was *started*, not that its *body* is finished.
   `train_one_epoch`/`evaluate` are real functions as soon as their `def`
   cell runs, even with an unfinished body -- the main training cell
   (`wp58-406-train-run`) and Section 5's comparison cell
   (`wp58-506-run-comparison`) both call them for real, and neither had a
   safety net for that call failing.

## Fix

- **Decoupled** the dropout illustration, parameter-count table, and
  model-check cell from `X_train_t` entirely -- they now use `X_train_s`
  (the plain NumPy array from Section 2's own RUN FIRST preprocessing
  cell, always available regardless of the student's blank) and, for the
  model-check cell, a small dummy input built from it. These three cells
  now run successfully even when Section 2 is entirely unfinished.
- **Moved the model-check cell's postcondition check inside its `try`**
  (with an explicit `isinstance(_out, torch.Tensor)` guard first), so an
  unfinished `forward()` reports "is a 'YOUR CODE HERE' placeholder still
  left in forward()?" instead of a raw `AttributeError`.
- **Added a shared `prereqs_ready(names)` helper** (hidden setup cell) used
  by every CHECK/RUN FIRST cell that depends on an earlier blank's output,
  printing one clear, specific message naming what to complete.
- **Added a safety-net `try/except`** around the main training loop and
  Section 5's comparison training, for the second-order "function exists,
  body doesn't work yet" case -- reports a friendly message *with the real
  underlying error preserved* (`Training did not complete ... Underlying
  error: AttributeError: ...`), never suppressing a genuine bug.
- **Every downstream cell degrades gracefully**: training/comparison
  results use `None` as an explicit "not ready" sentinel; every cell that
  plots or tables those results checks for `None` first and prints "Nothing
  to show yet" instead of raising `NameError`/`AttributeError`.

## Verification

### Three scenarios (the work order's own checklist)

Executed via two independent routes for thoroughness: ad hoc real-kernel
execution (nbclient, a registered Jupyter kernel) during development, and
a new committed regression test (`tests/test_exercise_10_deep_learning_scenarios.py`,
in-process `exec()`, no kernel needed -- see below) for the final,
repeatable check.

| Scenario | Result |
|---|---|
| All assignments unfinished (student notebook, as distributed) | Completes with **zero** uncaught errors; every dependent cell prints a specific, friendly message; the dropout illustration and parameter-count table run independently and correctly (94,337 params, 602 participants) |
| Partially completed (tensors + model blanks done, training-loop blank unfinished) | Completes with **zero** uncaught errors; the model check now passes; the loop check and main training cell both report the real underlying error (`AttributeError: 'ellipsis' object has no attribute 'backward'`), not suppressed; every downstream cell degrades gracefully |
| All assignments correctly completed (solved instructor notebook) | Completes with **zero** errors; numbers unchanged from WP69's own verification (best epoch 19, stopped at 27, best val loss 0.6653) -- confirms the robustness fixes introduced zero behavioral change on the correct path |

### Regression tests added

- `tests/test_exercise_10_deep_learning_scenarios.py` (new): executes all
  three scenarios above end to end (in-process `exec()`, modeled on
  `tests/test_exercise_09_reference_execution.py` -- no real kernel
  needed), asserting zero uncaught errors and the exact friendly messages
  expected per cell. Needs network (the pinned ABIDE-II download, cached
  once per test run across all three scenario executions) and PyTorch
  (not a project requirement -- Exercise 10 is Colab/local-only by design,
  so this test **skips cleanly** rather than failing when torch is not
  installed in the running environment; registered as an `expensiveTestFiles`
  entry in the manifest, same tier as every exercise's own
  `*_reference_execution.py`).
- `tests/test_exercise_10_deep_learning_notebook.py` (extended): five new,
  fast, offline structural tests -- the illustration/demo cells use
  `X_train_s` not `X_train_t`; the model-check cell builds its own dummy
  input and keeps its shape assertion inside the `try` block; every
  dependent cell checks its prerequisites; the training/comparison cells
  have the safety-net `try/except` with the real error preserved. These
  run everywhere (no network, no torch) and catch a structural regression
  even in an environment that can't run the heavier scenario test.

### Full suite

```
.venv/bin/python -m unittest discover -s tests -p 'test_*.py'
# Ran 1507 tests in 1110.4s -- OK (skipped=24)
```

Run with the project's own `.venv` (no PyTorch, matching CI's actual
environment) -- zero failures; the 13 new scenario tests skip cleanly
(torch unavailable, as designed), plus the pre-existing 11 environment-
conditional skips. Separately confirmed, with a PyTorch-capable
environment, that those 13 tests actually **pass** rather than merely
skip:

```
<torch-capable venv>/bin/python -m unittest tests.test_exercise_10_deep_learning_scenarios -v
# Ran 13 tests in 18.1s -- OK
```

### `scripts/check_all_generators.py`

All 12 registered exercises' generators report up to date, confirming
Exercise 10's regenerated notebooks match the (fixed) generator exactly.

## CI gate for this deployment

This push also registers the new test file in
`book/config/exercise_manifest.json` (`customPaths.testFiles` /
`expensiveTestFiles`), which WP70 classifies as a **shared** path by
design (any manifest edit could affect classification for any exercise) --
so **this specific push selects the full gate, not the narrow Exercise 10
gate** WP70 built. This is the classifier working correctly, not a
limitation of it: the narrow-gate *mechanism* is exercised and unaffected
-- a future Exercise-10-only change that does not also touch the manifest
will still select the narrow gate, as WP70's own regression tests confirm.

## Deployment status

Merged `feature/wp71-exercise10-robustness-fix` into `main` with
`--no-ff` (merge commit `d5bc12b`), pushed. The push's classify job
selected the **full gate** (confirmed in its log output: `GATE: full`),
as anticipated, because this push also edits
`book/config/exercise_manifest.json` plus two shared test files
(`tests/test_exercise_registry.py`, `tests/test_run_selected_checks.py`)
-- all three correctly classified `[shared]`. Deploy workflow run
[49629482252](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/49629482252)
completed successfully. gh-pages marker commit `8f7d1c8` carries
`deploy: d5bc12b...`, confirming the live site is built from this
exact commit.

## Verified live links

- Student download: https://raw.githubusercontent.com/yoavmp/ml-neuro-tutorials/main/book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb
  -- HTTP 200; fetched and confirmed the dropout-illustration,
  parameter-count, and model-check cells use `X_train_s`, with the
  model-check's shape assertion inside its `try` block.
- Colab: https://colab.research.google.com/github/yoavmp/ml-neuro-tutorials/blob/main/book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb
  -- HTTP 200.
- Book page: https://yoavmp.github.io/ml-neuro-tutorials/chapters/chapter_10/placeholder.html
  -- HTTP 200; links the fixed portable notebook by filename; the
  solved reference notebook's filename does not appear anywhere on the
  page (0 matches), so it stays unlinked from students, same as WP69.
- Local path to the solved instructor notebook: `scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb`.
