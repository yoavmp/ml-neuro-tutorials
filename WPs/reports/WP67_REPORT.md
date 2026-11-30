# WP67 — Report

## Result

Done. A repository-wide search for "development"/"developmental" found
split-meaning wording (standing in for the training set or the combined
train-validation partition) in exactly four places: Exercise 4's live
validation-lock widget label, and Exercises 6, 7, and 8's generators,
markdown cells, print labels, and (for Exercise 7) its live "Explore the
Boosting Parameters" widget and config. All of it is now "train-val" or
"training-and-validation" (chosen per-exercise to match whichever term that
exercise already uses elsewhere -- see "Wording decisions" below), or simply
removed where it was a redundant parenthetical. One legitimate,
non-split use of "developmental" (Exercise 8's neurodevelopmental-pattern
question) was confirmed and left untouched. Exercises 1, 2, 3, 5, 9, 10, 11,
and 12 needed no changes. No number, student task, check-cell grading logic,
or JupyterLite/Colab behavior changed.

## Audit method and findings

Searched `scripts/`, `tests/`, `interactive/`, `book/` (excluding the
gitignored `book/_build/`), `Homework_Materials/`, and `course_overview/`
case-insensitively for "development"/"developmental", then read every hit in
context to classify it as split-meaning (in scope) or legitimate (out of
scope: course-author process language, a literal "development machine," or
the neurodevelopmental/biological sense). Full findings, including the
specific legitimate instance preserved and the three categories of internal
author-only tooling deliberately excluded (with the reasoning for each), are
recorded in `WPs/WP67_DEVELOPMENT_WORDING_AUDIT.md` ("Audit findings" and
"Explicit scope exclusions"). In short: Exercise 4's notebook/generator were
already clean (WP62/WP63); Exercise 6's notebook was already mostly clean
(WP53) except its module docstring and two markdown cells; Exercises 7 and
8's generators and Exercise 7's live widget still said "development"
throughout.

## Wording decisions

No single replacement word was imposed repo-wide; each exercise already had
an established local convention, and matching it kept the diff minimal and
consistent with what surrounding sentences in the same cell already say:

- **Exercise 6**: "train-val" -- its one previously-fixed code cell
  (`wp46-310-classification`, WP53) already uses this short form in both a
  print label and a chart title, so the two remaining markdown cells and the
  docstring now match it.
- **Exercises 7 and 8**: "training-and-validation" in prose (matching
  extensive pre-existing "training-and-validation data"/"training-and-
  validation participants" phrasing already in the same cells/docstrings),
  but "train-val" in the terse `n_train (...)` print labels specifically, to
  match the terseness of the `n_fit`/`n_val`/`n_test` labels on the same
  print line.
- **Exercise 7's live widget and config**: "Training-and-validation" (full
  form), matching the widget's own full-sentence UI copy style.
- **Exercise 4's live widget**: the redundant word was deleted outright
  ("Training-and-validation development set" -> "Training-and-validation
  set") since the correct term was already present in the same string.
- Exercise 7's Section 6 pipeline intro had the same redundancy
  ("training-and-validation\n(development) data") -- the parenthetical was
  deleted rather than replaced.

## Changes

See `WPs/reports/WP67_EXACT_CHANGELOG.md` for the complete line-by-line
diff: 3 generator files (`generate_exercise_06/07/08_notebook.py`, 12
instances total), 2 widget source files (one rendered label each), 1 widget
config (2 fields), and 3 Playwright assertions updated to match. Nine
derived notebooks (lite template, lite portable copy, download portable,
reference, times three exercises) were regenerated via each generator's
`--write`, never hand-edited. The interactive widget app
(`book/_static/widgets/app/`, gitignored) was rebuilt locally to verify the
two label changes reach the compiled bundle; CI rebuilds it fresh from
source on push.

## Verification that no split-meaning instance remains

After regenerating, grepped every derived notebook
(`book/lite/files/exercise_0{6,7,8}.ipynb` and `_portable.ipynb`,
`book/downloads/chapter_0{6,7,8}/exercise_0{6,7,8}_portable.ipynb`,
`scripts/reference_notebooks/exercise_0{6,7,8}_reference.ipynb`) for
"development": Exercises 6 and 7's derived notebooks have zero hits.
Exercise 8's derived notebooks have exactly one hit each, all the same
preserved line: "...may be discretizing a continuous **developmental**
pattern into a small number of bins..." -- confirmed, not a regression.
Rebuilt the widget app and grepped the compiled bundle: zero "development"
hits, both new labels ("Training-and-validation data only",
"Training-and-validation set") present.

## Focused checks (all passed; full project-wide suite and unrelated
exercises' local browser suites intentionally not run)

- `python scripts/generate_exercise_0{6,7,8}_notebook.py --check` -- all
  three report "OK: all requested outputs are up to date."
- `python -m unittest tests.test_exercise_06_lite_notebook
  tests.test_exercise_06_reference_execution
  tests.test_exercise_06_transition_page tests.test_exercise_07_lite_notebook
  tests.test_exercise_07_reference_execution
  tests.test_exercise_07_transition_page tests.test_exercise_08_lite_notebook
  tests.test_exercise_08_reference_execution
  tests.test_exercise_08_transition_page tests.test_wp35_content_audit -v`
  -- **189 tests, OK** (1004.0s). This includes
  `test_exercise_06_lite_notebook.test_train_val_wording_used_instead_of_development`
  (WP53's own regression guard) and both of
  `test_wp35_content_audit.py`'s audit classes.
- `npm run typecheck` in `interactive/` -- clean.
- `npm run build` in `interactive/` -- succeeded; confirmed the two changed
  labels in the output bundle, zero "development" hits.
- `jupyter-book build book` -- succeeded ("build succeeded, 1 warning" --
  the warning is pre-existing and unrelated).
- `jupyter lite build --config book/lite/jupyter_lite_config.json
  --lite-dir book/lite --output-dir book/_build/html/lite` -- succeeded.
- Local Playwright (`--workers=1`, matching CI's serialized full-gate
  setting), against the real local book + JupyterLite build:
  - `exercise-06-lite.spec.ts`: **9 passed** (9.7m).
  - `exercise-07-lite.spec.ts` + `exercise-08-lite.spec.ts`: **11 passed**
    (22.4m) -- including the updated "n_train (train-val) = 753" assertions
    for both exercises.
  - `boosting-parameter-explorer.spec.ts` +
    `validation-lock-test.spec.ts`: **22 passed** (17.2s) -- including the
    updated "training-and-validation data only" assertion.

## Addendum: dropped Exercise 8's feature-order-invariance question

Also removed, per a same-session follow-up instruction: item 6 of Exercise
8's "Questions to take away" (`wp47-602-summary`), "Why are PCA and K-means
invariant to the order the original 360 features are stored in, while a
decision tree's chosen splits are not?" Changed only in
`scripts/generate_exercise_08_notebook.py`; items 1-5 and the rest of the
Section 6 conclusion cell (including its own, separate in-prose mention of
PCA's order-invariance) are untouched. Regenerated Exercise 8's four derived
notebooks via `--write` and confirmed the question text is gone from all
four (`book/lite/files/exercise_08.ipynb`, `exercise_08_portable.ipynb`,
`book/downloads/chapter_08/exercise_08_portable.ipynb`,
`scripts/reference_notebooks/exercise_08_reference.ipynb`). Focused checks:
`generate_exercise_08_notebook.py --check` ("up to date"); `python -m
unittest tests.test_exercise_08_lite_notebook
tests.test_exercise_08_reference_execution
tests.test_exercise_08_transition_page -v` -- **55 tests, OK**;
`tests.test_wp35_content_audit` -- **7 tests, OK** (both audit classes still
pass). This change is unrelated to the "development" wording audit; it is
recorded in this report only because it landed in the same commit.

## Push, deploy, and live verification

Pushed commit `b8500c2` to `main`. Deploy workflow run
[46472173908](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/46472173908):
`classify` selected the full gate; `build-and-deploy` completed **success**
(~55 minutes, dominated by "End-to-end test the combined book + JupyterLite
build"). `gh-pages` now points at `1af22ac`, deploying `b8500c2`.

Fetched the live site directly and confirmed:
- `lite/files/exercise_06.ipynb`: `train-val` present, zero "development"
  hits.
- `lite/files/exercise_07.ipynb`: `n_train (train-val)` present.
- `lite/files/exercise_08.ipynb`: `n_train (train-val)` present, and the
  legitimate "continuous developmental pattern" sentence is intact.
- `_static/widgets/configs/boosting_parameter_explorer.json`:
  "training-and-validation data" present.
- `_static/widgets/app/`'s live compiled bundle: both new labels
  ("Training-and-validation data only", "Training-and-validation set")
  present, zero "development" hits.

This commit did not yet include the Exercise 8 question removal below (it
was requested afterward); that change ships in a separate follow-up commit
and deploy, reported next.

## Follow-up push: Exercise 8 question removal

Pushed commit `3b0048c` ("WP67 addendum: drop Exercise 8's
feature-order-invariance question") to `main`. Deploy workflow run
[46487444034](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/46487444034):
`classify` selected the **prose** gate ("every touched exercise's generated
notebooks and/or top-level page(s) differ only in wording" --
`generate_exercise_08_notebook.py` and its four derived notebooks were the
only non-WP-doc files touched, and the classifier determined the diff is
markdown-cell-only); `build-and-deploy` completed **success** in 1m37s.
`gh-pages` now points at `f5b5efb`, deploying `3b0048c`.

Fetched the live site directly and confirmed:
- `lite/files/exercise_08.ipynb`: the removed question's text ("invariant
  to the order the original 360...") no longer appears; the legitimate
  "continuous developmental pattern" sentence is still present and
  unaffected.
- `downloads/chapter_08/exercise_08_portable.ipynb`: same -- question text
  gone.

Both WP67 pushes are now live. Final state: zero split-meaning
"development" wording anywhere in Exercises 1-12's live notebooks or
widgets; the one legitimate "developmental" instance preserved; Exercise
8's sixth take-away question removed.
