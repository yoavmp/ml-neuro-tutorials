# WP76 | Exercise 12 — sample size, leakage and reliable Colab controls

Claude Code, implement the changes in yoavmp/ml-neuro-tutorials, run the numerical and browser checks, commit, push, deploy through the established workflow and verify the public result. Follow repository instructions, inspect the latest generator and working tree first, and preserve unrelated work. Use the next available WP number if necessary. This supersedes conflicting WP75 instructions. Deliver a report and a fresh downloadable solved Colab notebook.

[Current Exercise 12](https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_12.ipynb)

## Scope

Keep ABIDE as the only dataset. Eight repairs, eight conceptual questions, one main performance figure per repair. Keep 1.1.1 scaler leakage, 1.1.2 PCA leakage, 1.1.3 correlation-based selection leakage, 1.2.1 age in X, 1.2.2 age in PCA, 1.3.1 tree depth, 1.3.2 test-set peeking and 2 ignoring feature scales. Remove 1.3.3 Reporting the winning CV score completely, including its setup, searches, stored results, questions, navigation, tests, timing claims and references. Preserve unrelated CV teaching elsewhere in the course. Keep previously removed topics out.

Update the introduction, objectives, contents, setup, dataset descriptions, headings, instructions, feedback, questions, captions, transitions, summary, course page, manifest and maintained copies. Explain that all eight examples predict age using real ABIDE data. Update template version and browser reset guidance. Suggested opening:

> **Every mistake here runs successfully and can produce a plausible score.** We’ll predict age from ABIDE and see how three preprocessing mistakes affect smaller samples of the same cohort. Move the participant slider to see how much the result changes across splits.

Close with the rule to split before learning transformations or selecting predictors, and a reminder that the size or sign of the score difference cannot determine whether leakage occurred.

## 1.1 | One shared experiment for the three preprocessing mistakes

Use only the existing ABIDE data and AGE_AT_SCAN target. Do not add new datasets, generated labels or simulated features.

Keep all 1,004 ABIDE participants and 360 cortical thickness predictors. Use a shared **Total participants** slider in the design of each activity, with independent widget state per section. Values 20, 40, 60, 80, 100, 200, 500, 1004. Default 80. Replace the old component and K% selectors. Clarify that n counts training plus validation participants.

For each of 100 splits, use a fresh NumPy default_rng(seed) for seeds 12 through 111. Permute the cohort, take the first n, train on the first floor(0.8 n), validate on the rest. Use the same ordered rows for both methods and across the three examples. For n=80 this is 64/16. For n=1004 this is 803/201. Keep the full ABIDE comparison fixed. The slider changes the ABIDE subset only. At n=1004 label the full ABIDE group as selected and omit its duplicate. Explain that reducing n also reduces the validation size and can make MSE more variable.

### One comparison figure per subsection

Use a single paired scatterplot overlaying the full cohort (1,004, fixed) and the selected subset (slider). Each point is one split. Plot correct validation MSE on x and leaky validation MSE on y, both in years². Use distinct colors and marker shapes, transparency, equal axis units, a thin equality line, and a legend showing the two sample sizes. Keep all points visible. Explain that points below the line favor the leaky workflow, while distance from the line indicates how much the score changed in either direction. At full n show only one series. If extreme points compress the plot, use a single paired-difference strip plot by sample size in years² with a horizontal zero line instead. Use the same design across all three examples.

Include the selected n and actual train/validation counts in the title. Add a compact inline readout for the selected ABIDE sample with both mean MSEs in years² and the mean absolute paired gap. No SD, loading, neighbor, reconstruction or secondary diagnostic panels. The plot itself must change visibly with n. Ask students to distinguish a wider spread from systematic optimism.

### Realistic code students can repair

Show one simple split in the visible function, taking the current sample X, y in the same shuffled order and a cut index. Keep orchestration, repeated splits and plotting out of the core example. The incorrect code should read like a plausible analysis. Never split then concatenate for preprocessing. Use each subsection's own correctly aligned X and y. The starter copies its incorrect example verbatim apart from the repair heading. Allow more than one line to change and give a brief hint. Keep the mistake comment on the actual offending operation. Freeze baseline outputs before redefinition. Do not let later cells overwrite arrays or model state needed by callbacks.

**1.1.1 Scaling.** The wrong version should look like this:

```python
def knn_on_one_split(X, y, cut):
    X_scaled = StandardScaler().fit_transform(X)  # ⚠ MISTAKE — before the split
    X_train, X_val = X_scaled[:cut], X_scaled[cut:]
    y_train, y_val = y[:cut], y[cut:]
    model = KNeighborsRegressor(n_neighbors=5).fit(X_train, y_train)
    return mean_squared_error(y_val, model.predict(X_val))
```

The solution slices raw X and y first, calls scaler.fit_transform(X_train) and scaler.transform(X_val), then fits and scores the same KNN. Keep this order even if the checker needs rewriting. The function must see only the current n rows.

**1.1.2 PCA.** Fix five PCs. Use identical training-only standardization in both arms to match the ABIDE pilot. In the shared setup fit the scaler on X[:cut] and transform X in its original order. Explain this one line. In the incorrect example run PCA(n_components=5, svd_solver="full").fit_transform(X_scaled) before splitting the resulting scores. In the solution split X_scaled first, fit PCA on training rows alone and transform validation with that fitted PCA. Fit ordinary LinearRegression on training component scores and evaluate validation MSE in both. Only the PCA fit population changes. Remove the component slider.

**1.1.3 Feature selection.** Keep top 10% by absolute Pearson correlation, rounded up (36 of 360 cortical predictors). Wrong version ranks columns against all current y, subsets X, then splits. Repair splits first, computes correlations on training X and y only and applies those same columns to both sets. Handle constants and ties deterministically. Fit StandardScaler and Ridge(alpha=10) inside the training pipeline in both arms. Replace the K% slider with participant count. Keep percentages editable in teaching code if useful, without an extra widget.

### Pilot evidence for the implementer

A local pilot with this sampling scheme produced the following approximate gaps. Each value is 100 × mean of the absolute within-split MSE differences divided by mean correct MSE. These are sanity checks, never hardcode them or require a particular direction.

| Cohort | Scaler | PCA | Selection |
|---|---:|---:|---:|
| ABIDE 1004 | 1.4% | 0.8% | 1.3% |
| ABIDE 80 | 5.0% | 13.2% | 16.4% |
| ABIDE 20 | 5.2% | 97.7% | 37.4% |

Distinguish magnitude from bias. Small n also makes validation error noisy. Verify on the actual committed data.

## Preserve the rest and repair the controls

Keep both target leakage examples, tree selection and test peeking on ABIDE with their existing evaluation design. Keep Section 2 comparing KNN, OLS and tree regression using SEX, FIQ and 10/20/50/100/360 cortical columns. Fix the cortical feature count slider, default 20. Match the raw and standardized feature sets exactly.

The user observed frozen scaler, feature selection and Section 2 figures in the solved notebook. PCA responded. Inspect WP75's shared _with_control, compare_scaler, compare_pca, compare_selection and compare_scaling. Reproduce in the downloaded solved notebook after Run All and after rerunning individual cells. Check for stale globals, widget output capture, overwritten names, backend errors and lifecycle issues. The symptom does not establish the cause.

- Bind each callback to its own data and controls. Use one persistent figure output per activity. Prefer assigning fresh PNG bytes to a displayed widgets.Image with an adjacent widget label if output capture proves unreliable. Close Matplotlib figures. Surface exceptions visibly. Ensure changes redraw after slider release and keyboard changes. Use a portable explicit redraw fallback if needed.
- Keep repeated PCA work out of slider callbacks. Reuse fixed ABIDE results across activities where valid. Benchmark cold runtime before deciding on caching. Cache reproducible baseline/reference arrays if needed. For verified student work use actual repaired results, with expensive fits computed lazily per selected n and reused. Invalidate on code or data changes. A short progress indicator is preferable to a silent delay.
- Test the actual rendered figure, not just the slider value. For every control move minimum → middle → maximum → default after the last notebook cell has run. Assert the image changes, numeric results match independent recomputation, default restores the original, neighboring outputs stay unchanged and one plot remains. Repeat in untouched and solved versions, after repair and after rerunning the section. Include regression coverage for the three reported failures. Ensure two different controls can be alternated.
- Verify all eight unchanged starters remain unverified and all eight solutions pass. Check actual fit inputs and selection rows, not score direction. Preserve wrong examples. Leave all written and multiple-choice questions unanswered in the solved copy. Test deterministic repeat execution, portable data loading, saved edits, download and reset.
- Run clean local kernels, browser tests and repository CI. Test the actual downloaded solved notebook in a live Colab session if available. Report Colab separately and explicitly mark it unverified if unavailable. Local ipywidgets tests do not establish Colab rendering. Provide screenshots or before/after rendered evidence for each control in tested environments.

## Delivery

Update generators, student, portable and teacher variants together. Keep answers out of published student assets. Provide Exercise_12_ABIDE_Solved_WP76.ipynb privately for inspection with all code repairs filled, including Colab widget setup. Commit and deploy scoped course changes, monitor CI and Pages, fix failures and verify the live notebook in a clean browser. Write WPs/WP76_REPORT.md with commit and run links, source and row checks, paired results, actual diagnosis or unresolved hypotheses, before/after slider checks by environment, runtime, remaining limitations and safe template refresh instructions. Include the path to the solved copy. Do not claim Colab was fixed unless verified there.
