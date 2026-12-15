# WP71 Report — Exercise 10 Robustness Fix

Branch: committed directly on `main` (small, targeted bug fix on top of
the already-deployed WP69/WP70). See
`WPs/WP71_EXERCISE_10_ROBUSTNESS_FIX.md` for the full root-cause analysis
and fix description.

## Summary

Fixed `AttributeError: 'ellipsis' object has no attribute 'shape'` in
Exercise 10, reported in both the student and instructor notebooks. The
instructor (reference) notebook runs cleanly top-to-bottom from a fresh
kernel -- confirmed directly before writing any fix -- so this is a
robustness gap (unguarded dependency on a not-yet-completed/not-yet-called
student blank), not a top-to-bottom execution bug in either notebook.

Three distinct bugs, all in the same family, found and fixed in
`scripts/generate_exercise_10_deep_learning_notebook.py`:

1. The dropout illustration and parameter-count table cells had **no
   guard at all** on `X_train_t` -- decoupled to `X_train_s` (always
   available), per the work order's explicit instruction.
2. The model-check cell's `try/except/else` put the `.shape` assertion in
   the `else:` clause, which Python does **not** protect -- an unfinished
   `forward()` silently returns the `...` placeholder (no exception) and
   only fails once inspected. Moved the check inside `try`, with an
   explicit `isinstance` guard first.
3. A **second-order** case the first two fixes alone did not cover: a
   function existing (passes a name/Ellipsis check) does not prove its
   *body* is finished. The main training cell and Section 5's comparison
   cell both call `train_one_epoch`/`evaluate` for real; neither had a
   safety net for that call itself failing. Added a `try/except` around
   both, reporting the real underlying error (never suppressed) with a
   pointer back to the relevant blank/CHECK cell.

Every cell that depends on an earlier blank now either runs independently
of it (dropout/paramcount) or checks for it explicitly via a new shared
`prereqs_ready()` helper, printing one specific, friendly message. Every
downstream cell (plots, tables, final evaluation) checks for an explicit
`None` "not ready" sentinel and degrades gracefully instead of raising
`NameError`.

## Root cause in the instructor notebook

**There isn't one, when run as intended.** Executed fresh, top-to-bottom,
via `nbclient` against a real kernel, before any fix: zero errors. The bug
report's "instructor notebook" symptom only reproduces under out-of-order
or partial execution (e.g. restarting the kernel partway through and
re-running cells individually, or -- as this WP's own scenario-2 test
constructs -- a copy with only some sections completed). This is now fixed
structurally, so it cannot occur in either notebook regardless of
execution order.

## Verification

### Three required scenarios

All three executed via two independent routes (ad hoc `nbclient` against a
real registered kernel during development, and the new committed
in-process regression test for the final check) -- see
`WPs/WP71_EXERCISE_10_ROBUSTNESS_FIX.md` for the full table. Headline:
**zero uncaught errors in all three**, every expected friendly message
confirmed present verbatim, and the fully-completed scenario's numbers
(best epoch 19, val loss 0.6653, etc.) are bit-for-bit unchanged from
WP69's own verification -- the robustness fixes changed zero behavior on
the correct path.

### Regression tests

- New `tests/test_exercise_10_deep_learning_scenarios.py` (13 tests):
  executes all three scenarios end to end, in-process (no kernel needed),
  asserting zero uncaught errors and the exact expected message per cell.
  Needs network + PyTorch; skips cleanly when PyTorch is unavailable
  (consistent with Exercise 10 never requiring PyTorch as a project
  dependency) rather than failing, and is registered as an
  `expensiveTestFiles` entry (same tier as every exercise's own
  `*_reference_execution.py`) so it only runs on the `exercise`/`full`
  gates, never `prose`.
- Extended `tests/test_exercise_10_deep_learning_notebook.py` (+5 tests,
  offline, no network/torch): structural checks that the illustration/
  demo cells use `X_train_s` not `X_train_t`, the model-check's shape
  assertion sits inside its `try` block, every dependent cell checks its
  prerequisites, and the training/comparison cells have the safety-net
  `try/except` with the real error preserved.

### Test results

```
.venv/bin/python -m unittest tests.test_exercise_10_deep_learning_notebook -v
# Ran 36 tests -- OK (31 pre-existing + 5 new structural)

<torch-capable venv>/bin/python -m unittest tests.test_exercise_10_deep_learning_scenarios -v
# Ran 13 tests in 18.1s -- OK

.venv/bin/python -m unittest tests.test_exercise_manifest tests.test_exercise_registry \
    tests.test_run_selected_checks tests.test_classify_release_change \
    tests.test_exercise_10_deep_learning_notebook tests.test_smoke_release_routes
# Ran 154 tests -- OK

.venv/bin/python scripts/check_all_generators.py
# OK: every registered exercise's generator(s) are up to date (12 exercises).

.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
# Ran 1507 tests in 1110.4s -- OK (skipped=24)
```

Full project suite: zero regressions. Two of my own earlier WP70 tests
(`test_exercise_10_custom_paths_override_the_convention`,
`test_same_commands_for_both_gates`) needed updating -- they hardcoded
Exercise 10's test-file list before this WP added a second one; fixed
alongside.

## CI gate for this push

This push touches `book/config/exercise_manifest.json` (registering the
new `tests/test_exercise_10_deep_learning_scenarios.py` test file in
Exercise 10's `customPaths`), which WP70 classifies as a **shared** path
by design. **This push therefore selects the full gate, not the narrow
Exercise 10 gate** -- stated plainly, not worked around: this is the
classifier behaving correctly (a manifest edit can affect any exercise's
classification), and the narrow-gate selection logic itself is otherwise
unaffected, as WP70's own regression tests (re-run above, still passing)
confirm.

## Deployment status

Merged `feature/wp71-exercise10-robustness-fix` into `main` with
`--no-ff` (merge commit `d5bc12b`), pushed. Classify job selected the
full gate as predicted above (log confirms `GATE: full`, reason: the
manifest edit plus the two shared test files). Deploy workflow run
[49629482252](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/49629482252)
completed successfully. gh-pages marker `8f7d1c8` carries
`deploy: d5bc12b...`.

## Verified live links

- Student download (raw.githubusercontent.com/main): HTTP 200, and
  confirmed by direct fetch that the dropout-illustration,
  parameter-count-table, and model-check cells now use `X_train_s`
  (never `X_train_t`), with the model-check's shape assertion inside
  its `try` block.
- Colab open-in-Colab link: HTTP 200.
- Book page (chapter_10/placeholder.html): HTTP 200, links the fixed
  portable notebook; the solved reference notebook's filename appears
  nowhere on the page.
- Local path to the solved instructor notebook:
  `scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb`.

## Changed files

```
 M book/config/exercise_manifest.json
 M book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb
 M scripts/generate_exercise_10_deep_learning_notebook.py
 M scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb
 M tests/test_exercise_10_deep_learning_notebook.py
 M tests/test_exercise_registry.py
 M tests/test_run_selected_checks.py
 A tests/test_exercise_10_deep_learning_scenarios.py
 A WPs/WP71_EXERCISE_10_ROBUSTNESS_FIX.md
 A WPs/reports/WP71_REPORT.md
```
