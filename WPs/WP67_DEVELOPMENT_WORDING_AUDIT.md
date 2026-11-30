# WP67 — Audit Exercises 1-12 for split-meaning "development" wording

## Authority and trigger

The course author asked for a repository-wide audit of Exercises 1-12:
remove "development," "developmental data," and related wording wherever it
means the training set or the combined train-validation set, replacing it
with "training set," "validation set," or "train-validation set" according
to the actual split (or removing the term if no split distinction is
needed), while preserving every legitimate, non-split use of "development"
(course-author process language, neurodevelopmental/biological meaning,
etc.). Generators, student/portable/reference notebooks, figures, output
labels, checks, questions, and tests are all in scope; numerical results,
student tasks, and JupyterLite/Colab behavior must not change.

## Audit findings (what actually needed fixing)

A full-repository search (`scripts/`, `tests/`, `interactive/`, `book/`,
`Homework_Materials/`, `course_overview/`) for "development"/"developmental"
found split-meaning instances in exactly four exercises' live, rendered
surfaces:

- **Exercise 4**: the notebook and generator were already clean (WP62/WP63
  fixed those). One leftover instance remained in the *live widget* source,
  `interactive/src/components/validation-lock-test.ts` -- a rendered label
  read "Training-and-validation development set," redundantly pairing the
  already-correct term with the stale one.
- **Exercise 6**: the generator's module docstring and two markdown cells
  (`wp46-308-refit-note`, `wp46-309-classification-intro`) still said
  "development" where the notebook's own code cell immediately below
  (`wp46-310-classification`, fixed by WP53) already says "train-val."
- **Exercise 7**: the generator's docstring, overview list, a `print()`
  label, the Section 6 pipeline markdown, two code comments, and the Key
  Takeaways bullet all said "development" for the same 753-row
  train-validation partition that other sentences in the same cells already
  correctly call "training-and-validation." The live "Explore the Boosting
  Parameters" widget (`interactive/src/components/boosting-parameter-explorer.ts`)
  and its config (`book/_static/widgets/configs/boosting_parameter_explorer.json`)
  had the same wording in a rendered label, a description, and a testSetNote.
- **Exercise 8**: the generator's docstring and a `print()` label used
  "development" for the same partition.

One **legitimate, must-preserve** instance was found and left unchanged:
Exercise 8's `wp47-404-activity-note` markdown cell asks whether a visible
age gradient across K-means clusters means the algorithm "may be
discretizing a continuous **developmental** pattern into a small number of
bins" -- this is the biological/neurodevelopmental sense (age-related brain
development), not the train/validation split, and the sentence is unrelated
to any data partition.

Exercises 1, 2, 3, 5, 9, 10, 11, 12 contain no split-meaning "development"
wording. Exercise 10's legacy `book/chapters/chapter_10/exercise_10.ipynb`
("Examples and Common Mistakes") uses "development" twice in the generic
"model-development process" sense ("model-development plan," "development
decisions are fixed") -- also legitimate, also left unchanged; that notebook
is in any case not the live Exercise 10 page (a placeholder is).

## Explicit scope exclusions (and why)

Three categories of "development"-naming code were found and deliberately
**not** touched, because they are internal, author-only tooling that is
never read by a student and never rendered on the live site, and their
"development" vocabulary is self-consistently paired with kept Python
identifiers and JSON keys (`dev_pos`, `X_dev`, `n_development`,
`development_test_disjoint`, etc.) that this WP does not rename:

1. The three legacy audit scripts `scripts/decision_tree_model_audit.py`,
   `scripts/gradient_boosting_model_audit.py`, `scripts/pca_kmeans_audit.py`
   (and their `*_result.json` outputs and `tests/test_*_model_audit.py`
   unit tests) -- pre-migration verification tooling consulted only by a
   human author writing the generators' "numbers verified against" docstring
   comments, never executed as part of generating or testing a notebook.
2. `scripts/build_portable_notebook.py`'s `CHAPTER_06`/`CHAPTER_07`/
   `CHAPTER_08` `NotebookSpec` constants (including the Exercise 7
   `_CH7_PARAMETER_EXPLORER_IFRAME_REPLACEMENT` string with "development
   data only"). The file's own `NOTEBOOKS` registry comment states these are
   "intentionally absent... left in place, unused, rather than removed"
   since Exercises 6-8 migrated to the JupyterLite-native generator
   architecture (WP46/WP47); this code is never imported or executed by
   anything.
3. `book/config/abide_modeling.json`'s free-text `note`/`cv`/`cv_note`/
   `standardization` fields (`protocol.sample_size_demo`,
   `decision_tree.classification_complexity_curve`,
   `unsupervised.standardization`, `unsupervised.supervised_pipeline`) --
   maintainer documentation consulted only by a human, never read into any
   notebook cell or printed output. One field in this file
   (`gradient_boosting.cv_pipeline.runtime_audit.measurement_note`, "Timed
   on the development machine...") is itself a legitimate non-split use and
   would need to stay untouched regardless.

If the course author wants these three categories' internal naming
convention changed too, that is a separate, larger refactor (renaming
Python identifiers and JSON schema keys across every consumer) and should
be its own WP.

## Execution contract

1. Fix every split-meaning instance identified above, choosing wording by
   the actual split and by the convention already established in the same
   exercise: Exercise 6 already uses "train-val" (WP53) in its one fixed
   code cell, so its remaining instances also use "train-val." Exercises 7
   and 8 already use "training-and-validation" extensively in prose, so
   prose instances there use that; terse `n_train (...)` print labels
   (matching the terseness of the adjacent `n_fit`/`n_val`/`n_test` labels
   on the same line) use "train-val" in both. The two live widget labels use
   "Training-and-validation" (full form, matching their own full-sentence
   style). Where "development" was a redundant parenthetical or appositive
   next to an already-correct phrase (Exercise 7's Section 6 intro;
   Exercise 4's widget label), delete the redundant word rather than
   introduce a third synonym.
2. Make every notebook-content fix in the generator
   (`scripts/generate_exercise_0{6,7,8}_notebook.py`), never by hand-editing
   a derived notebook, then regenerate with `--write`:
   `book/lite/files/exercise_0{6,7,8}.ipynb`,
   `book/lite/files/exercise_0{6,7,8}_portable.ipynb`,
   `book/downloads/chapter_0{6,7,8}/exercise_0{6,7,8}_portable.ipynb`,
   `scripts/reference_notebooks/exercise_0{6,7,8}_reference.ipynb`.
3. Fix the two live widget labels in
   `interactive/src/components/boosting-parameter-explorer.ts` and
   `interactive/src/components/validation-lock-test.ts`, and
   `book/_static/widgets/configs/boosting_parameter_explorer.json`'s
   `description`/`testSetNote` fields that reach the page through them.
4. Update the three Playwright assertions tied to the exact strings changed:
   `interactive/e2e/boosting-parameter-explorer.spec.ts`,
   `interactive/e2e-book/exercise-07-lite.spec.ts`,
   `interactive/e2e-book/exercise-08-lite.spec.ts`. Leave every other test
   (including `tests/test_wp35_content_audit.py`'s existing "development
   partition" phrase checks, which already pass and need no new assertions)
   untouched.
5. Preserve every number, every student task/blank, every check cell's
   grading logic, and JupyterLite/Colab compatibility exactly as before --
   this WP changes wording only, never computation. Preserve the one
   legitimate "developmental pattern" instance in Exercise 8.
6. Search both the generator source and every regenerated notebook
   afterward to confirm zero split-meaning "development" instances remain
   (and that the one legitimate instance still does).
7. Verify with focused checks only: `generate_exercise_0{6,7,8}_notebook.py
   --check`; `tests.test_exercise_0{6,7,8}_lite_notebook`,
   `tests.test_exercise_0{6,7,8}_reference_execution`,
   `tests.test_exercise_0{6,7,8}_transition_page`,
   `tests.test_exercise_06_lite_notebook`'s existing
   `test_train_val_wording_used_instead_of_development`, and
   `tests.test_wp35_content_audit`; `npm run typecheck` and `npm run build`
   in `interactive/`; a real local `jupyter-book build` + `jupyter lite
   build`; and real local Playwright runs (`--workers=1`) of
   `exercise-06-lite.spec.ts`, `exercise-07-lite.spec.ts`,
   `exercise-08-lite.spec.ts`, `boosting-parameter-explorer.spec.ts`, and
   `validation-lock-test.spec.ts`. Do not run the full project-wide test
   suite or unrelated exercises' local browser suites -- the required
   release gate (`.github/workflows/deploy.yml`) covers the rest on push.
8. Push to `main`, monitor the deploy workflow through completion and
   publication, and verify the corrected wording live: Exercise 6, 7, and 8
   pages/notebooks, and the Exercise 4 and Exercise 7 widgets, with no
   leftover split-meaning "development" text and the legitimate Exercise 8
   "developmental pattern" sentence intact.

## Addendum: drop Exercise 8's feature-order-invariance question

The course author separately asked to remove Exercise 8's final "Questions
to take away" item (`wp47-602-summary` markdown cell, item 6): "Why are PCA
and K-means invariant to the order the original 360 features are stored in,
while a decision tree's chosen splits are not?" Scope: delete that list item
only (items 1-5 and the rest of the Section 6 "What Should We Remember?"
cell, including its own in-prose mention of PCA's order-invariance, are
unchanged) in `scripts/generate_exercise_08_notebook.py`, regenerate
Exercise 8's four derived notebooks with `--write`, and confirm via the
focused Exercise 8 checks (`generate_exercise_08_notebook.py --check`,
`tests.test_exercise_08_lite_notebook`,
`tests.test_exercise_08_reference_execution`,
`tests.test_exercise_08_transition_page`, `tests.test_wp35_content_audit`)
that nothing else regressed. This question removal is unrelated to the
"development" wording audit itself -- it ships in the same WP67 commit
because it arrived as a follow-up instruction in the same working session,
not because the two are substantively connected.

## Required report

Write `WPs/reports/WP67_REPORT.md` (overall result, the audit findings and
scope-exclusion reasoning above, the wording-convention decisions, the
focused test/build/e2e results, the push/deploy run id and conclusion, and
live verification) and `WPs/reports/WP67_EXACT_CHANGELOG.md` (the precise
before/after diff of every changed line, generators and widget source
included).
