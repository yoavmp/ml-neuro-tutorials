# WP68 — Exercise 9: remove PLS, redesign the PCR activity and question

## Authority and trigger

The course author decided not to teach Partial Least Squares (PLS) in this
course. Exercise 9 ("Advanced Models") currently teaches PCR and PLS
side by side in its own Sections 2-3, with a combined PCR-vs-PLS validation
MSE figure, a "PCR or PLS?" native interactive activity, and a checked
question contrasting the two methods. All of that PLS material must be
removed, Section 2 (PCR) revised to absorb what remains relevant, and the
interactive activity and its question redesigned around a PCR-only
question: "How many principal components should we keep?"

Deployment is authorized immediately on green focused checks; no local
review gate.

## Scope

In scope: `scripts/generate_exercise_09_notebook.py` and its four generated
outputs (`book/lite/files/exercise_09.ipynb`,
`book/lite/files/exercise_09_portable.ipynb`,
`book/downloads/chapter_09/exercise_09_portable.ipynb`,
`scripts/reference_notebooks/exercise_09_reference.ipynb`),
`tests/test_exercise_09_lite_notebook.py`,
`tests/test_exercise_09_reference_execution.py`, and
`interactive/e2e-book/exercise-09-lite.spec.ts`.

Out of scope, deliberately: `scripts/export_pcr_pls_widget.py`,
`book/_static/widgets/{configs,data}/pcr_pls_explore.json`,
`interactive/src/components/pcr-pls-explore.ts` (and its registry/config
wiring and tests), and `scripts/advanced_models_audit.py` (and its result
JSON/test). These belong to the pre-WP51 standalone-iframe "PCR or PLS?"
widget embedded only in the legacy, excluded-from-the-Sphinx-build
`book/chapters/chapter_09/exercise_09.ipynb` (dead, unbuilt content per
WP51's own stated boundary -- `exercise_manifest.json`'s `migrationState:
"migrated"` entry for Exercise 9 points students at the generator-built
`book/lite/files/exercise_09.ipynb` instead). Touching that separate
TypeScript/Vite build is unrelated shared infrastructure for a notebook
content change and is explicitly excluded here, matching WP51's precedent
of leaving the same legacy file and its iframe untouched. Also out of
scope: any other exercise, `book/config/exercise_manifest.json`, and any
shared/platform file.

## Execution contract

1. **Remove PLS completely** from the generator:
   - Drop `partial least squares (PLS)` from the overview's numbered intro
     list; item 1 becomes PCR plus the question of how many components to
     keep.
   - Delete `_section_3_pls()` entirely: its intro/comparison-table prose,
     the student PLS coding task and its hidden answer key, the PLS check
     cell, the combined PCR-vs-PLS figure, and the old "PCR or PLS?"
     question and activity.
   - Delete every PLS-only generator constant
     (`EXPECTED_PLS_MSE`, `EXPECTED_PLS_R2`) and rename
     `PCR_PLS_COMPONENT_GRID` to `PCR_COMPONENT_GRID` (it now feeds PCR
     alone).
   - Remove the `q-leakage` question's `"(or PLSRegression)"` aside and its
     `PCA/PLS` phrasing (PCA only, since PLS no longer appears in this
     notebook).
   - Remove the PLS row from Section 6 (renumbered Section 5)'s comparison
     table/bar chart and its own "what should we remember" bullet about
     PCR/PLS component construction; `comparison_df` now has 4 rows (PCR,
     Ridge, KernelRidge, SVR benchmark), not 5.
   - Renumber Sections 4, 5, 6 to 3, 4, 5 in every markdown heading and
     cross-reference (`"Section N"` mentions in markdown and code comments);
     cell IDs stay as already assigned (an established convention in this
     generator -- ids are stable identifiers independent of a WP's
     renumbering, see WP52-54's own precedent of leaving `wp51-*` ids in
     place across later edits).
2. **Revise Section 2 (PCR)**: keep the existing student coding task, its
   hidden check, and the existing PCR-only validation-MSE-vs-components
   figure exactly as already built (it was already PCR-only, never
   PCR-vs-PLS -- no figure swap needed there). Keep the ABIDE data, the
   `[2, 5, 10, 20, 50]` component grid, and the directly-verified numbers
   (`val_mse`/`val_r2` per component count) unchanged.
3. **Redesign the interactive activity**, moved into Section 2 right after
   its existing `q-leakage` question: replace "PCR or PLS?" with "How many
   principal components should we keep?" on the same synthetic 2-D dataset
   and the same two controls (Weight on PC1; components to keep, 1 or 2).
   Display the data scatter plot (colored by target), the fixed PC1/PC2
   directions and the rotating true-signal direction, and a two-bar
   validation-MSE comparison (PCR with 1 component vs. PCR with 2
   components) that visually highlights whichever component count the
   control currently selects. Keep the y-axis range fixed across every
   control setting, keep the existing responsive-control/label-overflow
   fix, and keep annotations clear of every arrow at every setting. The
   takeaway: the direction explaining the most variance in the predictors
   is not necessarily the direction that best predicts the target. Add two
   or three concise exploration prompts under the activity.
4. **Replace the checked question** immediately following the activity:
   drop "Both PCR and PLS build..." and add a new single-choice question
   testing why retaining more explained predictor variance does not
   guarantee better prediction, with plausible distractors, going through
   the existing `show_question()`/hidden-answer-key/`shuffle_seed`
   mechanism exactly like every other question in this notebook.
5. **Regenerate** all four derived notebook copies via `--write` (never
   hand-edited), update `tests/test_exercise_09_lite_notebook.py` and
   `tests/test_exercise_09_reference_execution.py` for the new structure,
   counts, ids, and wording, and update
   `interactive/e2e-book/exercise-09-lite.spec.ts`'s PCR/PLS anchors and
   assertions to match the redesigned activity and question. Confirm with
   a case-insensitive repository search that no "pls"/"partial least
   squares" substring remains anywhere in the four generated notebooks
   (including internal identifiers such as a stray `_pcrpls_*` prefix, not
   only visible prose).
6. **Verify numbers**: PCR's own `val_mse`/`val_r2` per component count,
   Ridge, KernelRidge, and the instructor SVR benchmark must be unchanged
   from before this WP (re-executed and compared, not assumed) -- nothing
   about their computation changes, only PLS's removal and the comparison
   table's row count.
7. **Test**: `generate_exercise_09_notebook.py --check`,
   `tests/test_exercise_09_lite_notebook.py`,
   `tests/test_exercise_09_reference_execution.py`,
   `tests/test_exercise_09_transition_page.py` (unaffected, confirm still
   green), and a real local JupyterLite browser run of
   `interactive/e2e-book/exercise-09-lite.spec.ts` (`--workers=1`) against a
   real local `jupyter-book build` + `jupyter lite build`. Do not run or
   wait on the full project-wide suite or other exercises' suites here --
   the required release gate (`.github/workflows/deploy.yml`) covers that,
   and this change touches only Exercise 9's own scoped surface.
8. **Deploy**: commit on a feature branch, merge to `main`, push, monitor
   the deploy workflow (`classify_release_change.py`'s own gate selection
   expected to be the `exercise` gate, scoped to Exercise 9) through
   completion and publication, and verify the live notebook directly
   (fetch and diff byte-for-byte against the committed copy; run the
   redesigned activity and question in a real headless browser against the
   published site).

## Required report

Write `WPs/reports/WP68_REPORT.md` (overall result, what was removed and
why, the redesigned activity and question, the renumbered sections, the
re-verified numbers, focused test and local-browser results, the push/
deploy run id and conclusion, and live verification) and
`WPs/reports/WP68_EXACT_CHANGELOG.md` (the precise before/after diff of
every changed line, generator included).
