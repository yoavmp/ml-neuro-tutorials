# WP68 — Exact changelog

Full diffs saved during implementation (not committed, for reference while
writing this changelog): `scripts/generate_exercise_09_notebook.py` (763
lines), `tests/test_exercise_09_lite_notebook.py` +
`tests/test_exercise_09_reference_execution.py` (278 lines),
`interactive/e2e-book/exercise-09-lite.spec.ts` (158 lines). This document
quotes every logically distinct change; the four regenerated notebook
files are derived mechanically from the generator (`--write`, never
hand-edited) and are not quoted line-by-line here beyond one representative
excerpt per change, consistent with WP66's own changelog convention.

## scripts/generate_exercise_09_notebook.py

### Module docstring

Added a new `**WP68 update:**` paragraph (after the existing `**Local-only
scope (WP51):**` paragraph) documenting the PLS removal, the Section 2
absorption, and the 4/5/6 -> 3/4/5 renumbering. Removed PLS from the
"Content:" paragraph's required-student-tasks list and native-widget
description, and deleted the PLS headline-results bullet (the PLS
validation MSE/R2 numbers are no longer computed anywhere in this
notebook):

**Before:**
```
five required student tasks (PCR, PLS, SVR, Ridge, KernelRidge) plus one
optional RBFSampler/Lasso challenge, two native ipywidgets activities (a
PCR-vs-PLS explorer on a small synthetic 2-D dataset, and an SVM
decision-boundary explorer on a small synthetic 2-D classification
dataset), and six checked conceptual questions. ...
...
  PLS (StandardScaler -> PLSRegression(scale=False)), same grid:
    validation MSE = 39.935 / 29.658 / 38.797 / 48.906 / 49.555 -- best at
    n_components=5, then *worse* with more components (overfits the
    train/validation split actually used here). PLS's 5-component best
    (29.658) is close to, but not quite as good as, PCR's 50-component best
    (29.610) -- a genuine near-tie at very different component counts, not
    a universal ranking.
```

**After:**
```
required student tasks (PCR, SVR, Ridge, KernelRidge), native ipywidgets
activities (a PCR component-count explorer on a small synthetic 2-D
dataset, and an SVM decision-boundary explorer on a small synthetic 2-D
classification dataset), and checked conceptual questions. ...
```
(PLS headline bullet deleted outright; no replacement needed.)

### Module constants

**Before:**
```python
PCR_PLS_COMPONENT_GRID = [2, 5, 10, 20, 50]
EXPECTED_PCR_MSE = {2: 51.138, 5: 44.488, 10: 34.808, 20: 31.943, 50: 29.610}
EXPECTED_PCR_R2 = {2: 0.452, 5: 0.523, 10: 0.627, 20: 0.658, 50: 0.683}
EXPECTED_PLS_MSE = {2: 39.935, 5: 29.658, 10: 38.797, 20: 48.906, 50: 49.555}
EXPECTED_PLS_R2 = {2: 0.572, 5: 0.682, 10: 0.584, 20: 0.476, 50: 0.469}
MSE_TOLERANCE = 6.0
```

**After:**
```python
PCR_COMPONENT_GRID = [2, 5, 10, 20, 50]
EXPECTED_PCR_MSE = {2: 51.138, 5: 44.488, 10: 34.808, 20: 31.943, 50: 29.610}
EXPECTED_PCR_R2 = {2: 0.452, 5: 0.523, 10: 0.627, 20: 0.658, 50: 0.683}
MSE_TOLERANCE = 6.0
```
`EXPECTED_PCR_MSE`/`EXPECTED_PCR_R2` values themselves are byte-identical
(unchanged) -- only the grid constant was renamed and the two PLS constants
deleted.

### Overview (`_title_and_overview`)

**Before:**
```
1. compare principal component regression (PCR) and partial least squares
   (PLS) on the same ABIDE-II age-prediction task;
```

**After:**
```
1. fit principal component regression (PCR) on the same ABIDE-II
   age-prediction task, and explore how the number of retained components
   changes what the model can predict;
```

### Section 1 intro (`_section_1_load_and_split`)

**Before:** `Every method compared in this notebook -- PCR, PLS, SVR,
Ridge, and KernelRidge --`
**After:** `Every method compared in this notebook -- PCR, SVR, Ridge, and
KernelRidge --`
(and `"...Section 6 meaningful..."` -> `"...Section 5 meaningful..."`, the
first of several renumbering edits below).

### Section 2 (PCR) -- grid rename only

`grid_literal = repr(PCR_PLS_COMPONENT_GRID)` -> `grid_literal =
repr(PCR_COMPONENT_GRID)`. Every other cell in Section 2's existing task,
hidden check, and PCR-only validation-MSE-vs-component-count figure
(`wp51-201-header` through `wp51-208-q-leakage`) is **byte-identical** --
confirmed by diff, not merely asserted.

### `q-leakage` question (hidden setup cell, `_QUESTIONS`)

**Before:**
```python
"q-leakage": dict(
    ...
    prompt=(
        "Why must StandardScaler and PCA (or PLSRegression) be fit only on "
        "X_train, never on the full X before the train/validation split?"
    ),
    options=[
        "Fitting them on the full dataset lets information from the validation rows leak into preprocessing, making the validation score optimistic -- even though PCA/PLS never look at the validation target directly.",
        ...
    ],
    ...
),
```

**After:**
```python
"q-leakage": dict(
    ...
    prompt=(
        "Why must StandardScaler and PCA be fit only on X_train, never "
        "on the full X before the train/validation split?"
    ),
    options=[
        "Fitting them on the full dataset lets information from the validation rows leak into preprocessing, making the validation score optimistic -- even though PCA never looks at the validation target directly.",
        ...
    ],
    ...
),
```
`correct_index`, `shuffle_seed`, `feedback_correct`, and the two remaining
options are unchanged.

### Section 3 (PLS) -- deleted entirely

`_section_3_pls()` (grid/expected-literal setup, header `"## 3. Partial
Least Squares (PLS)"`, intro prose and PCR/PLS comparison table, student
task instructions, the `pls_results` blank (student + reference), the
hidden PLS check cell, the combined PCR-vs-PLS validation-MSE figure, the
`show_question("q-pcr-vs-pls")` cell, and the old "PCR or PLS?" widget
intro/code/note) is removed outright -- roughly 370 lines. Nothing from
this function survives verbatim; its two still-relevant ideas (an
interactive activity and a checked question, both now PCR-only) were
rewritten from scratch as new cells appended to `_section_2_pcr()` (next).

### Section 2 (PCR) -- new activity and question appended

Five new cells appended after the existing `wp51-208-q-leakage` cell,
replacing what used to be Section 3's activity/question:

- `wp51-209-widget-intro` (markdown): "How many principal components
  should we keep?" -- replaces the old "PCR or PLS?" framing. Same
  synthetic dataset and the same two controls (Weight on PC1; components
  to keep); describes the two-bar MSE comparison and highlight instead of
  the old PCR/PLS line-plot comparison.
- `wp51-210-widget` (code): the redesigned native widget. Renamed every
  `_pcrpls_*`/`_PCRPLS_*` identifier to `_pcexplore_*`/`_PCEXPLORE_*` (no
  "pls" substring anywhere), dropped the `PLSRegression` import and every
  PLS fit, dropped the PLS-direction arrow/label and its collinearity
  workaround comment, and replaced the two-model (`pcr_mse`, `pls_mse`)
  single-bar-pair-per-render design with a single-method, two-component
  design that always renders **both** `PCR (1 component)` and `PCR (2
  components)` bars and highlights whichever one `Components to keep:`
  currently selects (`color`/`edgecolor`/`linewidth` keyed on `n ==
  n_selected`). The fixed-ylim mechanism, the `controls_row()`/
  `description_width` label fix, the "PC2 (fixed)" axes-fraction anchor
  (kept exactly at `(0.98, 0.09)` even though there is no second label to
  keep clear of anymore), the upper-left legend placement, and the
  `axes[0].margins(0.3)` colorbar-clearance fix are all preserved exactly
  as before -- confirmed in the reference-execution test (below), not
  merely by inspection. Representative excerpt:
  ```python
  # Before (abbreviated):
  pcr2 = Pipeline([...]).fit(Xtr2, ytr2)
  pls2 = Pipeline([("scale", StandardScaler()), ("model", _PLSRegression(n_components=n_components, scale=False))]).fit(Xtr2, ytr2)
  pcr_mse = mean_squared_error(yval2, pcr2.predict(Xval2))
  pls_mse = mean_squared_error(yval2, pls2.predict(Xval2).ravel())
  ...
  axes[1].bar(["PCR", "PLS"], [pcr_mse, pls_mse], color=["tab:blue", "tab:green"])
  ...
  print(f"weight on PC1={w1:.2f}  components={n_components}  PCR val MSE={pcr_mse:.3f}  PLS val MSE={pls_mse:.3f}")

  # After (abbreviated):
  mse_by_n = {}
  for n_components in _PCEXPLORE_N_OPTIONS:
      pipe = Pipeline([("scale", StandardScaler()), ("pca", PCA(n_components=n_components, random_state=0)), ("model", LinearRegression())]).fit(Xtr2, ytr2)
      mse_by_n[n_components] = mean_squared_error(yval2, pipe.predict(Xval2))
  ...
  labels = ["PCR (1 component)", "PCR (2 components)"]
  heights = [mse_by_n[n] for n in _PCEXPLORE_N_OPTIONS]
  colors = ["tab:blue" if n == n_selected else "0.75" for n in _PCEXPLORE_N_OPTIONS]
  edgecolors = ["black" if n == n_selected else "none" for n in _PCEXPLORE_N_OPTIONS]
  linewidths = [2.0 if n == n_selected else 0.0 for n in _PCEXPLORE_N_OPTIONS]
  axes[1].bar(labels, heights, color=colors, edgecolor=edgecolors, linewidth=linewidths)
  ...
  print(f"weight on PC1={w1:.2f}  components selected={n_selected}  PCR(1) val MSE={mse_by_n[1]:.3f}  PCR(2) val MSE={mse_by_n[2]:.3f}")
  ```
- `wp51-211-widget-note` (markdown): new takeaway sentence ("The direction
  that explains the most variance in the predictors is not necessarily the
  direction that best predicts the target...") and three new exploration
  prompts (weight-on-PC1=0 and =1 edge cases; whether the highest-variance
  component is always the most useful one), replacing the old three PLS-
  comparison prompts.
- `wp51-212-question-label` (markdown): unchanged "QUESTION" banner,
  relocated here.
- `wp51-213-q-pc-selection` (code): `show_question("q-pc-selection")`,
  replacing `show_question("q-pcr-vs-pls")` at the old `wp51-308-q-pcr-pls`
  id (deleted along with the rest of Section 3).

### `q-pcr-vs-pls` -> `q-pc-selection` (hidden setup cell, `_QUESTIONS`)

**Before:**
```python
"q-pcr-vs-pls": dict(
    type="single",
    shuffle_seed=1,
    prompt=(
        "Both PCR and PLS build a small number of components from many "
        "correlated predictors. What is the key difference in how their "
        "components are built, and when might that matter?"
    ),
    options=[
        "PCR's components are chosen using X alone; PLS's components use the relationship between X and y, so PLS can prioritize a lower-variance direction that still predicts well, while PCR might discard it.",
        "There is no real difference -- both choose components identically, so one will always score at least as well as the other on any dataset.",
        "PLS also ignores y, but simply retains more components than PCR by default, which is why it sometimes scores differently.",
    ],
    correct_index=0,
    feedback_correct="Correct: PCR's components summarize variance in X only; PLS's components are built using X and y together, so PLS can keep a direction PCR would discard.",
),
```

**After:**
```python
"q-pc-selection": dict(
    type="single",
    shuffle_seed=1,
    prompt=(
        "PCR's first principal component is chosen to explain the most "
        "variance among the predictors, with no reference to the "
        "target. Why can retaining more of that explained predictor "
        "variance fail to improve -- or even worsen -- validation "
        "performance?"
    ),
    options=[
        "A component is chosen using only the predictors' own variance, so a high-variance component can carry little predictive signal, while a lower-variance component the model would otherwise discard can carry most of it.",
        "It cannot happen: a component that explains more variance in the predictors is mathematically guaranteed to explain at least as much variance in the target.",
        "Retaining more components can only ever change training performance, never validation performance, since PCA is fit on the training predictors alone.",
    ],
    correct_index=0,
    feedback_correct="Correct: PCA ranks components by variance in X alone, with no reference to y, so a component's rank by explained variance says nothing guaranteed about how useful it is for predicting the target.",
),
```
`shuffle_seed=1` kept the same value as the slot it replaces; the shuffle
mechanism itself (`show_question`) is untouched.

### Sections 4/5/6 -> 3/4/5 (headings and cross-references)

Six renumbering edits, each a single-line change, content otherwise
untouched:

| Location | Before | After |
| --- | --- | --- |
| SVM/SVR header | `"## 4. Support Vector Machines and SVR"` | `"## 3. Support Vector Machines and SVR"` |
| SVM/SVR docstring comment | `Reused below and by Section 5's Ridge/KernelRidge illustration.` | `Reused below and by Section 4's Ridge/KernelRidge illustration.` |
| Kernels-beyond-SVM header | `"## 5. Kernels Beyond SVM"` | `"## 4. Kernels Beyond SVM"` |
| Kernels-beyond-SVM comment | `exercise) so Section 6's comparison can find both.` | `exercise) so Section 5's comparison can find both.` |
| Compare-and-reflect header | `"## 6. Compare and Reflect"` | `"## 5. Compare and Reflect"` |
| `_missing` label (ridge/kernel ridge) | `f"{{name}} (Section 5)"` | `f"{{name}} (Section 4)"` |

Plus four occurrences of `"Section 4 SVR activity"`/`"Section 4) ..."` in
the compare-and-reflect cell's own prose and print statements, all changed
to `"Section 3"` (the SVM/SVR section's own new number).

### Section 6 (now 5) -- PLS removed from the comparison

**Before (compare-intro prose):**
```
...evaluated on the same
{benchmark["n_val"]} validation participants -- PCR, PLS, Ridge, and
KernelRidge from your own completed tasks above, plus a separate SVR row
computed the same way. ...
```

**After:**
```
...evaluated on the same
{benchmark["n_val"]} validation participants -- PCR, Ridge, and
KernelRidge from your own completed tasks above, plus a separate SVR row
computed the same way. ...
```

**Before (compare code, the PLS row):**
```python
if not _best_of(globals().get("pls_results"), "PLS (best n_components, full training data)"):
    _missing.append("pls_results (Section 3)")
```
**After:** block deleted outright (the PCR `_best_of` call immediately
above it is unchanged).

**Before (`comparison_df` row count, via the table itself):** 5 rows (PCR,
PLS, Ridge, KernelRidge, SVR benchmark).
**After:** 4 rows (PCR, Ridge, KernelRidge, SVR benchmark) -- confirmed by
re-executing the reference notebook (see report).

### "What should we remember?" (`wp51-605-summary`)

**Before:**
```
- PCR's components summarize `X`'s own variance; PLS's components use `X`
  and `y` together -- neither is universally better.
- `StandardScaler`/PCA/PLS must be fit on training data only; fitting them
  before a split leaks information even when the step never looks at the
  target.
```

**After:**
```
- The component that explains the most variance in the predictors is not
  guaranteed to be the most useful one for predicting the target -- PCA
  ranks components using `X` alone, with no reference to `y`.
- `StandardScaler` and PCA must be fit on training data only; fitting them
  before a split leaks information even when the step never looks at the
  target.
```
The remaining four bullets (C/gamma/epsilon trade-off, KernelRidge-equals-
Ridge-exactly, subset-vs-full-data scores, one-split-never-crowns-a-winner)
are unchanged.

### `_build_cells`

**Before:**
```python
cells += render_section(_section_2_pcr())
cells += render_section(_section_3_pls())
cells += render_section(_section_4_svm_and_svr())
cells += render_section(_section_5_kernels_beyond_svm())
cells += _section_6_compare_and_reflect(_svr_benchmark())
```
**After:**
```python
cells += render_section(_section_2_pcr())
cells += render_section(_section_4_svm_and_svr())
cells += render_section(_section_5_kernels_beyond_svm())
cells += _section_6_compare_and_reflect(_svr_benchmark())
```
(Function names themselves -- `_section_4_svm_and_svr`,
`_section_5_kernels_beyond_svm`, `_section_6_compare_and_reflect` -- were
left unrenamed: they are internal to the generator, never emitted into any
notebook, and renaming them would add diff noise with no externally
visible effect.)

### SVM-activity comment (unrelated cell, one wording fix)

**Before:** `# Self-contained imports: this activity must work even if the
PCR/PLS tasks\n# above were left blank.`
**After:** `# Self-contained imports: this activity must work even if the
PCR task\n# above was left blank.`

## Regenerated notebooks (via `--write`, never hand-edited)

`book/lite/files/exercise_09.ipynb`,
`book/lite/files/exercise_09_portable.ipynb`,
`book/downloads/chapter_09/exercise_09_portable.ipynb`, and
`scripts/reference_notebooks/exercise_09_reference.ipynb` all carry the
same structural changes described above (Section 3 removed, Section 2
extended, Sections 4/5/6 renumbered to 3/4/5, `q-pc-selection` replacing
`q-pcr-vs-pls`). Cell count: 47 (previously higher; within the existing
35-60 bound asserted by `test_cell_count_is_reasonable`). Verified with a
case-insensitive search: zero occurrences of `pls`/`partial least squares`
in any of the four files (`grep -ioc` on each, all report `0`).

## tests/test_exercise_09_lite_notebook.py

- `BLANK_TAGS`: removed `"wp51-activity-pls"` (3 tags remain: pcr, svr,
  kernelridge).
- `SINGLE_CHOICE_QUESTION_IDS`: `"q-pcr-vs-pls"` -> `"q-pc-selection"`.
- `test_your_code_here_tasks_exist`: expected blank count `4` -> `3`.
- `test_required_output_names_appear_in_instructions`: removed the
  `pls_instructions`/`"wp51-303-instructions"` assertion block (that cell
  id no longer exists).
- `test_pcr_and_pls_schemas_include_r2` renamed to
  `test_pcr_schema_includes_r2`; its PLS half deleted.
- Four `test_pcr_pls_*` methods renamed to `test_pc_selection_*` and
  rewritten against cell id `wp51-210-widget` (previously
  `wp51-310-widget`): `..._activity_is_notebook_native_and_synthetic` now
  asserts `_pcexplore_make_data` instead of `_pcrpls_make_data`;
  `..._widget_recolors_by_target_and_fixes_mse_ylim` asserts
  `_PCEXPLORE_MSE_YLIM`/`_pcexplore_global_max_mse`/`"n == n_selected"`
  instead of `_PCRPLS_MSE_YLIM`/`_pcrpls_global_max_mse`/`"pls_dir"`;
  `..._legend_and_annotations_do_not_collide_with_the_colorbar` is
  otherwise unchanged (same assertions, new cell id);
  `test_pcr_pls_direction_label_is_fixed_below_pc2_not_tied_to_its_own_arrow`
  was replaced with
  `test_pc_selection_pc2_label_is_in_a_fixed_corner_not_tied_to_its_own_arrow`,
  which drops the now-nonexistent `"PLS direction"`/`pls_dir` assertions
  and instead asserts their **absence** (`assertNotIn("pls_dir", ...)`,
  `assertNotIn("PLS direction", ...)`) alongside the unchanged `"PC2
  (fixed)"` anchor-position assertion.

## tests/test_exercise_09_reference_execution.py

- `test_pcr_pls_pc2_and_pls_labels_sit_in_a_fixed_corner_never_on_an_arrow`
  renamed to `test_pc_selection_pc2_label_sits_in_a_fixed_corner_never_on_an_arrow`;
  reads `self.ns["_pcexplore_w1_dd"]`/`"_pcexplore_n_dd"`/`"_pcexplore_render"`
  instead of the `_pcrpls_*` names, asserts only the `"PC2 (fixed)"` label
  (`assertIn`) and the absence of `"PLS direction"` (`assertNotIn`) instead
  of both labels' relative position, and checks the one remaining label
  against every arrow patch instead of two labels against four patches.
- Deleted `test_pls_results_match_directly_verified_numbers_and_peak_at_5`
  and `test_pls_beats_pcr_at_low_component_counts_but_not_at_pcrs_own_best`
  outright (no PLS results exist to assert on). PCR's own numbers are
  still covered by the untouched
  `test_pcr_results_match_directly_verified_numbers_mse_and_r2`.
- `test_comparison_table_has_r2_for_every_row`: `self.assertEqual(len(comparison_df), 5)  # PCR, PLS, Ridge, KernelRidge, SVR benchmark`
  -> `self.assertEqual(len(comparison_df), 4)  # PCR, Ridge, KernelRidge, SVR benchmark`.
- `test_every_required_blank_check_cell_shows_not_complete_yet`: removed
  `"wp51-305-pls-check"` from the `check_id` tuple (3 ids remain).
- `test_comparison_table_reports_missing_results_without_raising`: removed
  the `self.assertEqual(self.ns.get("pls_results"), [])` line and lowered
  `assertGreaterEqual(len(self.ns["_missing"]), 4)` to `..., 3)` (only
  `pcr_results`, `ridge_result`, `kernel_ridge_result` can be missing now).

All numeric assertions that remain (PCR MSE/R2 per component count, SVR
subset numbers, Ridge/KernelRidge MSE/R2, the SVR instructor benchmark,
the SVC boundary default) are **byte-identical to before this WP** --
confirmed by running the full file against the regenerated notebook (20/20
passed; see report).

## interactive/e2e-book/exercise-09-lite.spec.ts

- `PCR_VS_PLS_PROMPT`/`PCR_VS_PLS_CORRECT` -> `PC_SELECTION_PROMPT`/
  `PC_SELECTION_CORRECT`, text updated to match the new question.
- `LEAKAGE_PROMPT`: `"Why must StandardScaler and PCA (or PLSRegression) be fit only on"`
  -> `"Why must StandardScaler and PCA be fit only on"`.
- Untouched-template test: removed `"define pls_results above first"` from
  the per-blank anchor list (3 anchors remain); updated the "Section 6's
  instructor SVR benchmark" comment to "Section 5's".
- 390px-viewport test: anchor `"_pcrpls_w1_dd = widgets.Dropdown"` ->
  `"_pcexplore_w1_dd = widgets.Dropdown"`.
- Teacher-completed-path test: title `"filling in all four blanks..."` ->
  `"filling in all three blanks..."`; deleted the entire PLS `fillBlank`
  call and its `EXPECTED_PLS_MSE`/`"Looks good: your PLS validation
  MSE/R2"` follow-up (the PCR `fillBlank` is immediately followed by the
  widget re-run, since the activity now lives right after the PCR task);
  `PCRPLS_ANCHOR` -> `PCEXPLORE_ANCHOR` (`"_pcexplore_w1_dd = widgets.Dropdown"`);
  exact-text assertion `"weight on PC1=0.25  components=1"` ->
  `"weight on PC1=0.25  components selected=1"`; `"components=2"` ->
  `"components selected=2"`; `pcrplsImg`/`pcrplsWidth` locals renamed to
  `pcexploreImg`/`pcexploreWidth`; the colorbar-collision comment reworded
  to explain it originally guarded a PLS-direction arrow that no longer
  exists, while keeping the same assertions; `"Your own SVR activity
  (Section 4, 300-row training subset)"` -> `"...(Section 3, ...)"`; the
  final per-question loop's `[PCR_VS_PLS_PROMPT, PCR_VS_PLS_CORRECT]` entry
  -> `[PC_SELECTION_PROMPT, PC_SELECTION_CORRECT]`.
- Two leftover `"Section 6's own cell..."`/`"Section 6's instructor..."`
  comments corrected to `"Section 5's..."` for consistency with the
  renumbered notebook.

## No other files changed

No change to `scripts/export_pcr_pls_widget.py`,
`book/_static/widgets/{configs,data}/pcr_pls_explore.json`,
`interactive/src/components/pcr-pls-explore.ts` (or its registry/config
wiring/tests), `scripts/advanced_models_audit.py` (or its result JSON/
test), `book/chapters/chapter_09/exercise_09.ipynb` (the legacy transition
page), `book/config/exercise_manifest.json`, any other exercise, or any
shared/platform file -- see the WP's own "Scope" section for why each is
deliberately out of scope.
