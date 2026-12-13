# WP68 Report — Exercise 9: remove PLS, redesign the PCR activity and question

## Overall result: SUCCESS

PLS is removed entirely from Exercise 9. Section 3 (PLS task, hidden check,
and the combined PCR-vs-PLS comparison figure/activity/question) is gone.
Section 2 (PCR) keeps its existing task, check, and PCR-only validation-MSE
figure untouched, and now also hosts a redesigned interactive activity
("How many principal components should we keep?") and a new checked
question, both PCR-only. Sections 4/5/6 (SVM/SVR, kernels beyond SVM,
compare-and-reflect) are renumbered to 3/4/5 throughout. PCR, Ridge,
KernelRidge, and the instructor SVR benchmark numbers are byte-identical to
before this WP — re-verified by executing the reference notebook, not
assumed. A case-insensitive search confirms zero "pls"/"partial least
squares" occurrences in any of the four generated notebooks. All focused
local tests pass, a real local-browser run against a built JupyterLite site
passes, and the change was pushed, deployed, and verified live.

## What was removed and why

The course author decided not to teach PLS. Removed:

- The overview's "partial least squares (PLS)" mention.
- Section 3 in its entirety: intro/comparison-table prose, the student
  `pls_results` coding task (starter + reference solution), its hidden
  check cell, the combined PCR-vs-PLS validation-MSE line plot, the old
  "PCR or PLS?" native widget (including its `PLSRegression` import, the
  `_pcrpls_*`/`_PCRPLS_*` helper functions/constants, the PLS-direction
  arrow and its collinearity-avoidance comment), and the
  `show_question("q-pcr-vs-pls")` cell.
- `EXPECTED_PLS_MSE`/`EXPECTED_PLS_R2` generator constants and the PLS
  headline-results bullet in the module docstring.
- The `q-leakage` question's `"(or PLSRegression)"` aside (PCA is the only
  preprocessing step left that this question's leakage warning applies to).
- The PLS row and its "what should we remember" bullet from the former
  Section 6 (now Section 5) comparison table/bullets; `comparison_df` now
  has 4 rows (PCR, Ridge, KernelRidge, SVR benchmark) instead of 5.

See `WPs/reports/WP68_EXACT_CHANGELOG.md` for every changed line.

## Section 2 (PCR): what was kept, what was added

Kept exactly as before (confirmed byte-identical by diff): the student
task instructions, the `pcr_results` starter/reference blank, the hidden
check cell (`EXPECTED_PCR_MSE`/`EXPECTED_PCR_R2`, both unchanged), and the
PCR-only validation-MSE-vs-component-count figure — this figure was
**already** PCR-only (never PCR-vs-PLS), so the "replace the comparison
figure" instruction in the task required no change here; the figure that
actually needed replacing was Section 3's combined PCR-vs-PLS line plot,
which no longer exists.

Added, directly after the existing `q-leakage` question: a redesigned
interactive activity, "How many principal components should we keep?",
replacing the old "PCR or PLS?" activity, followed by a new checked
question, `q-pc-selection`, replacing `q-pcr-vs-pls`.

### The redesigned activity

Retains the same synthetic 2-D dataset and both original controls:
**Weight on PC1** (the same six-value grid as before) and **Components to
keep** (1 or 2). On every control change it:

- draws the data scatter plot, colored by the generated target `y`, with
  train/validation distinguished by marker shape (unchanged from before);
- draws the fixed PC1/PC2 direction arrows and the true-signal direction
  arrow, which rotates with Weight on PC1 (unchanged from before, minus the
  now-deleted PLS-direction arrow and its label);
- fits PCR with 1 component and PCR with 2 components (both, every render
  — not just whichever the dropdown currently says), and plots **both**
  bars side by side, highlighting whichever one `Components to keep:`
  currently selects with a distinct color (`tab:blue` vs. light gray) and
  a bold black outline.

The y-axis range is fixed across every Weight-on-PC1 setting (computed
once, from the worst case across that whole grid, exactly the same
mechanism as before — just no longer taking the PLS score into account,
since there is no PLS score anymore). The existing label-overflow fix
(`description_width: "initial"` + the `widget-controls-row` wrapping CSS),
the upper-left legend placement, and the `axes[0].margins(0.3)`
colorbar-clearance fix (both established by WP53 for the old activity) are
preserved unchanged — re-verified live, not just left alone by assumption
(see Verification below).

**Takeaway, stated in the activity's own markdown:** "The direction that
explains the most variance in the predictors is not necessarily the
direction that best predicts the target — PCR with only one component can
only use whichever direction PCA ranked first, no matter how well (or
poorly) that direction actually relates to `y`." This is the exact
educational point the task specified, and it is now demonstrated with a
real, executed number rather than asserted in prose: at Weight on PC1 = 0
(the true signal lies entirely along PC2, the direction PCA ranks
*second*), PCR(1) val MSE = 1.315 while PCR(2) val MSE = 0.143 — a
roughly 9x difference from keeping the "wrong" one component. At the
opposite extreme, Weight on PC1 = 1 (the signal lies entirely along PC1,
the top-ranked direction), PCR(1) val MSE = 0.126 is actually *better*
than PCR(2) val MSE = 0.143 — adding a second, non-predictive component
can cost a little, not just fail to help. Both facts are real, executed
values from the reference notebook (see Verification), not asserted
without running the code, and both directly motivate the three exploration
prompts added under the activity:

- At Weight on PC1 = 0, why does keeping only PC1 (one component) perform
  so much worse than keeping both?
- At Weight on PC1 = 1, does keeping a second component ever make
  validation MSE *worse* at this setting?
- Does the component that explains the most variance in the predictors
  always turn out to be the most useful one for predicting the target?

### The new question, `q-pc-selection`

Replaces `q-pcr-vs-pls`. Tests the conceptual point the task asked for —
why retaining more explained predictor variance does not guarantee better
prediction — with three single-choice options (the correct one first, in
source, then reproducibly shuffled by the existing `show_question()`
mechanism with `shuffle_seed=1`, the same seed the slot it replaces used):
the correct answer explains that a component is ranked by `X`'s own
variance alone, so a high-variance component can carry little signal while
a lower-variance one carries most of it; the two distractors are plausible
but wrong — one claims an (false) mathematical guarantee that
higher-variance implies higher relevance to `y`, the other wrongly claims
retaining more components can only affect training performance. Goes
through the same hidden-answer-key (`_QUESTIONS` dict in the setup cell),
`show_question()`, and deterministic-shuffle mechanism as every other
question in this notebook — no new infrastructure.

## Section renumbering

Former Sections 4 ("Support Vector Machines and SVR"), 5 ("Kernels Beyond
SVM"), and 6 ("Compare and Reflect") are renumbered to 3, 4, 5
respectively, in every markdown heading and every "Section N" prose
cross-reference (six such spots; see the exact changelog's table). Cell
ids were left unchanged — an established convention in this generator
(WP52-54 all left `wp51-*` ids in place across content changes; ids are
opaque identifiers, not numbering).

## Deliberately out of scope

`scripts/export_pcr_pls_widget.py`,
`book/_static/widgets/{configs,data}/pcr_pls_explore.json`,
`interactive/src/components/pcr-pls-explore.ts` (plus its registry/config
wiring and tests), and `scripts/advanced_models_audit.py` (plus its result
JSON/test) were **not** touched. These all belong to the pre-WP51
standalone-iframe "PCR or PLS?" widget and the historical nested-CV audit,
both embedded only in the legacy, excluded-from-the-Sphinx-build
`book/chapters/chapter_09/exercise_09.ipynb` — dead, unbuilt content per
WP51's own stated boundary (confirmed: `exercise_manifest.json`'s Exercise
9 entry has `migrationState: "migrated"` and points students at the
generator-built `book/lite/files/exercise_09.ipynb`, not the legacy file;
`interactive/playwright.book.config.ts` already excludes
`iframe-height-contract.spec.ts`, the one spec that would have exercised
that legacy iframe, because every migrated exercise's transition page,
1-9, has no iframes left to check). Confirmed this is a pre-existing,
unrelated TypeScript/Vite build, not shared infrastructure this task
touches. `book/config/exercise_manifest.json` and every other exercise
were also left untouched.

## Numbers re-verified unchanged

Re-executed the completed reference notebook end to end (see
Verification below) and confirmed every surviving model's numbers are
numerically identical to before this WP:

| Model | Validation MSE | Validation R2 |
| --- | --- | --- |
| PCR, n_components=50 (best) | 29.610 | 0.683 |
| Ridge(alpha=100) | 31.813 | 0.659 |
| KernelRidge(kernel=rbf, alpha=0.1, gamma=0.001) | 21.924 | 0.765 |
| SVR instructor benchmark (full training data) | 54.083 | 0.421 |
| SVR, best subset config (kernel=rbf, C=100) | 29.535 | 0.684 |

`comparison_df` now has 4 rows instead of 5 (PLS's row is gone); every
other row's `val_mse`/`val_r2` is unchanged. Nothing about how these
numbers are computed changed — only PLS's removal and the resulting row
count.

## Verification

### Focused local checks (as scoped; broader CI left to the release gate)

- `scripts/generate_exercise_09_notebook.py --check`: **OK**, all four
  outputs up to date with the edited generator.
- `tests/test_exercise_09_lite_notebook.py`: **49/49 passed** (offline
  structural checks; blank count now 3, question-id set updated, four
  `test_pcr_pls_*` methods renamed/rewritten to `test_pc_selection_*`).
- `tests/test_exercise_09_reference_execution.py`: **20/20 passed** (real
  kernel execution of both the completed reference notebook and the
  untouched student template). Printed live from the actual executed
  notebook: `weight on PC1=0.00  components selected=1  PCR(1) val
  MSE=1.315  PCR(2) val MSE=0.143` and `weight on PC1=1.00  components
  selected=1  PCR(1) val MSE=0.126  PCR(2) val MSE=0.143` across all five
  checked weights and both component selections (the label-overlap test's
  own sweep); the full comparison table (`KernelRidge` 21.924/0.765, `PCR`
  29.610/0.683, `Ridge` 31.813/0.659, `SVR benchmark` 54.083/0.421, in that
  sorted order); and `Your own SVR activity (Section 3, 300-row training
  subset) best result: kernel=rbf, C=100, val_mse=29.53`.
- `tests/test_exercise_09_transition_page.py`: **8/8 passed** (unaffected,
  confirmed still green — this page never duplicated PLS content).
- `tests/test_exercise_09_svr_benchmark.py`: **7/7 passed** (unaffected,
  confirmed still green).
- Case-insensitive search for `pls`/`partial least squares` across all
  four generated notebooks (`book/lite/files/exercise_09.ipynb`,
  `book/lite/files/exercise_09_portable.ipynb`,
  `book/downloads/chapter_09/exercise_09_portable.ipynb`,
  `scripts/reference_notebooks/exercise_09_reference.ipynb`): **zero**
  occurrences in every file.
- Not run here (left to the required release gate per the task's scope):
  the full project-wide suite and other exercises' own suites.

### Real local JupyterLite browser check

Built `jupyter-book build book` (succeeded, no change to any Sphinx
source this WP touched, confirmed "no targets are out of date"), then
`jupyter lite build --config book/lite/jupyter_lite_config.json --lite-dir
book/lite --output-dir book/_build/html/lite` (succeeded; confirmed the
bundled `book/_build/html/lite/files/exercise_09.ipynb` is byte-identical
to the committed `book/lite/files/exercise_09.ipynb` and contains zero
"pls" occurrences). Served via `interactive/e2e-book/serve-book.mjs` and
ran `interactive/e2e-book/exercise-09-lite.spec.ts --workers=1` (matching
CI's serialized setting) against it in real headless Chromium:

**4/4 passed in 6.4 minutes:**
- "Run All Cells: no error cells, data loads, both widgets render, and
  every blank's check cell shows guidance" (1.5m) — zero `.jp-mod-error`
  cells on the untouched template; the "how many components" widget's live
  summary line and the SVM widget's live summary line both render; the
  instructor SVR benchmark row always shows.
- "stays usable at a 390px viewport, and every widget control label stays
  fully readable" (2.5m) — no horizontal page overflow; every control
  label (including "Weight on PC1:" and the renamed "Components to keep:")
  fully readable and non-overlapping at a narrow viewport.
- "reset restores the template and Back returns to Contents" (7.7s) —
  unaffected by this WP, still green.
- "filling in all three blanks reproduces the established results, both
  widgets respond live, every checked question grades correctly after
  shuffling, and download contains the edits" (2.2m) — filled the PCR
  blank live in Pyodide WASM and got "Looks good: your PCR validation
  MSE/R2 match the expected values within tolerance"; re-ran the
  redesigned activity and confirmed both controls update the live summary
  line (`"weight on PC1=0.25  components selected=1"` ->
  `"weight on PC1=0.90"` -> `"components selected=2"`); confirmed the
  activity's own rendered image is present, wide enough, and the page
  stays free of horizontal overflow at the Weight-on-PC1=0.9 setting that
  previously risked colliding with the colorbar (WP53's fix, re-verified
  here with PLS gone); filled the SVR and Ridge/KernelRidge blanks live and
  got "Looks good" for both; re-ran the SVM widget and confirmed its
  dataset dropdown updates live; confirmed the full comparison table
  includes `KernelRidge (RBF, full training data)` and
  `SVR (instructor reference, full training data)`, and the separate
  "Your own SVR activity (Section 3, 300-row training subset)" line;
  answered every one of the five checked questions correctly by clicking
  on option **text** (never position, since every question's displayed
  order is reproducibly shuffled) — including the new `q-pc-selection`
  question — with correct positive feedback and no visible answer key
  (`correct_index`/`correct_indices` never appeared in any question's
  rendered text); answered one question wrong and one multiselect
  question partially wrong and got the expected "Not quite"/partial
  feedback; downloaded the completed notebook and confirmed it no longer
  contains the PCR blank's placeholder comment and does contain the
  completed `kernel_ridge_result = {` line.

## Push, deploy, and live verification

- Branch `feature/wp68-exercise9-remove-pls-redesign-pcr` merged into
  `main` with a merge commit (`--no-ff`), then pushed.
- GitHub Actions deploy workflow run
  [`49098208862`](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/49098208862):
  `classify` selected the **exercise** gate (`affected exercise IDs: [9]`,
  `reason: exercise(s) 9 have a non-prose change (code, metadata, outputs,
  or structure)` — this WP's cell-count change, `55 -> 47`, correctly
  escalated past the cheaper prose-only gate); `build-and-deploy`
  **succeeded** — every required step green, including "Run change-aware
  pretest checks (prose/exercise gate only)", "Build Jupyter Book", "Fail
  on notebook execution errors", "Build JupyterLite (Exercises 1-9)", "Run
  change-aware browser + route smoke checks (prose/exercise gate only)"
  (the exercise-scoped Playwright run, covering
  `exercise-09-lite.spec.ts`), and "Publish website". The full-gate-only
  steps (project-wide Python suite, full combined-book Playwright suite,
  portable-notebook execution, frontend unit tests/build) were correctly
  skipped for this narrower gate, per `.github/workflows/deploy.yml`'s own
  classification — matching this WP's own scope (Exercise 9 only, no
  shared file touched).
- Deployed `gh-pages` commit: `46196525a7fb1a693bb2ac2e2a3555edfa21e4ca`
  (`deploy: f08bf2e964b9ff587348a90c2630544830a24ec0`), confirmed via `git
  fetch origin gh-pages && git log origin/gh-pages -1` — matches the
  pushed merge commit exactly.
- Fetched the live notebook directly
  (`https://yoavmp.github.io/ml-neuro-tutorials/lite/files/exercise_09.ipynb`)
  and diffed it byte-for-byte against the locally committed
  `book/lite/files/exercise_09.ipynb`: **identical**. Case-insensitive
  search on the fetched file for "pls": **zero** occurrences. Parsed the
  fetched JSON directly and confirmed every section header reads `## 1.
  Load the ABIDE-II Data and Make One Split`, `## 2. Principal Component
  Regression (PCR)`, `## 3. Support Vector Machines and SVR`, `## 4.
  Kernels Beyond SVM`, `## 5. Compare and Reflect` — the renumbered
  sequence, live.
- Live browser verification (headless Chromium via `playwright-core`,
  driven from the terminal against the live URL
  `https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_09.ipynb`):
  "Run All Cells" on the live, untouched template completed with **zero**
  `.jp-mod-error` cells. Scrolling through the full windowed notebook and
  collecting rendered text confirmed: the redesigned activity's live
  summary line appears (`"components selected=1"`, `"PCR(1) val MSE"`),
  its `"Components to keep:"` control label renders, the new
  `q-pc-selection` question's prompt text appears
  (`"PCR's first principal component is chosen to explain the most"`), and
  a whole-page case-insensitive search for the word "pls" found **zero**
  matches anywhere in the rendered notebook. This is the direct live
  confirmation that the redesigned activity and question actually render
  and run correctly in production, corroborated by (not a substitute for)
  the deploy run's own green "Run change-aware browser + route smoke
  checks" step, which exercised `exercise-09-lite.spec.ts` against this
  exact built artifact before it was published, and by this WP's own local
  4/4 pass of the identical spec before pushing.

## Deployed SHA

`f08bf2e964b9ff587348a90c2630544830a24ec0` (gh-pages:
`46196525a7fb1a693bb2ac2e2a3555edfa21e4ca`).

Live notebook:
`https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_09.ipynb`
