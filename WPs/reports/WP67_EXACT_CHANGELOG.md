# WP67 — Exact changelog

Source-level diffs only (the four regenerated notebooks per exercise and the
rebuilt `interactive/` bundle are mechanical outputs of these edits, not
independently authored). Every change is a wording substitution; no number,
control-flow, or test assertion unrelated to the changed wording was
touched.

## `scripts/generate_exercise_06_notebook.py`

```diff
@@ module docstring -- Section 2 classification-depth contrast @@
-  Section 2 classification-depth contrast (development-only, 753 of 1004,
+  Section 2 classification-depth contrast (train-val-only, 753 of 1004,

@@ wp46-308-refit-note markdown cell @@
-final test evaluation -- using every available development participant for
+final test evaluation -- using every available train-val participant for

@@ wp46-309-classification-intro markdown cell @@
-ROC AUC, higher is better) -- using only the 753 development participants
+ROC AUC, higher is better) -- using only the 753 train-val participants
```

## `scripts/generate_exercise_07_notebook.py`

```diff
@@ module docstring -- Section 1 data load @@
-  Section 1 data load: n_fit=564, n_val=189, n_train (development)=753,
+  Section 1 data load: n_fit=564, n_val=189, n_train (train-val)=753,

@@ module docstring -- Section 6 pipeline @@
-    KFold(5, shuffle=True, random_state=13) on the 753-row development
+    KFold(5, shuffle=True, random_state=13) on the 753-row train-val
     partition): selected (learning_rate=0.1, n_estimators=200,

@@ "What this notebook covers" overview list, item 4 @@
-4. select settings using development data and evaluate the locked test set
+4. select settings using training-and-validation data and evaluate the locked test set

@@ wp46-104-load code cell -- print label @@
-print(f"n_fit = {len(y_fit)}   n_val = {len(y_val)}   n_train (development) = {len(y_train)}   n_test = {len(y_test)} (locked; read once, in Section 6)")
+print(f"n_fit = {len(y_fit)}   n_val = {len(y_val)}   n_train (train-val) = {len(y_train)}   n_test = {len(y_test)} (locked; read once, in Section 6)")

@@ Section 6 pipeline intro markdown, item 2 @@
 2. perform cross-validation only within the training-and-validation
-   (development) data;
+   data;

@@ wp46-604-blank hint comment @@
-# 4. fit boosting_search on X_train, y_train ONLY (development data only)
+# 4. fit boosting_search on X_train, y_train ONLY (training-and-validation data only)

@@ wp46-604-blank code cell -- fit comment @@
-boosting_search.fit(X_train, y_train)  # development data only
+boosting_search.fit(X_train, y_train)  # training-and-validation data only

@@ Key Takeaways markdown (_section_8_conclusion) @@
 - A complete pipeline selects settings using cross-validation on
-  development data only, then evaluates the locked test set exactly once.
+  training-and-validation data only, then evaluates the locked test set
+  exactly once.
```

## `scripts/generate_exercise_08_notebook.py`

```diff
@@ module docstring -- Section 5 supervised pipeline @@
   Section 5 supervised pipeline (test_size=0.25, random_state=42,
     stratify=group; KFold(5, shuffle=True, random_state=13) on the 753-row
-    development partition; component_grid=[5,10,20,50,100], k_grid=[5,10,20,40]):
+    train-val partition; component_grid=[5,10,20,50,100], k_grid=[5,10,20,40]):

@@ wp47-504-split code cell -- print label @@
-print(f"n_train (development) = {len(y_train)}   n_test = {len(y_test)} (locked; read once, below)")
+print(f"n_train (train-val) = {len(y_train)}   n_test = {len(y_test)} (locked; read once, below)")
```

Left unchanged (legitimate, non-split use -- WP35 §3 style preserved):
`wp47-404-activity-note` markdown cell, "...may be discretizing a continuous
**developmental** pattern into a small number of bins..." (the
neurodevelopmental/age sense, not a data partition).

## `interactive/src/components/boosting-parameter-explorer.ts`

```diff
   cohortLine.textContent =
-    `Development data only: ${data.split.devSplit.nFit}-participant fitting set, ` +
+    `Training-and-validation data only: ${data.split.devSplit.nFit}-participant fitting set, ` +
     `${data.split.devSplit.nVal}-participant validation set. Feature recipe: ` +
```

## `interactive/src/components/validation-lock-test.ts`

```diff
   sizesLine.textContent =
-    `Training-and-validation development set: ${data.nFit} participants to fit, ` +
+    `Training-and-validation set: ${data.nFit} participants to fit, ` +
     `${data.nVal} to validate. The test set (${data.nTest} participants) stays hidden until you lock a choice. ` +
```

## `book/_static/widgets/configs/boosting_parameter_explorer.json`

```diff
-  "description": "Course activity for Exercise 7: examine learning rate, tree depth, and number of trees for gradient boosting on the ABIDE development data, including a Play control that adds trees sequentially.",
+  "description": "Course activity for Exercise 7: examine learning rate, tree depth, and number of trees for gradient boosting on the ABIDE training-and-validation data, including a Play control that adds trees sequentially.",
@@ -- unchanged "instructions" field in between --
-  "testSetNote": "This activity uses development data only (the fitting and validation subsets). The locked test set remains unavailable while these settings are explored, and lower training MSE does not automatically mean better validation performance.",
+  "testSetNote": "This activity uses training-and-validation data only (the fitting and validation subsets). The locked test set remains unavailable while these settings are explored, and lower training MSE does not automatically mean better validation performance.",
```

## `interactive/e2e/boosting-parameter-explorer.spec.ts`

```diff
     const bodyText = await page.locator("#app").innerText();
-    expect(bodyText).toContain("development data only");
+    expect(bodyText).toContain("training-and-validation data only");
```

## `interactive/e2e-book/exercise-07-lite.spec.ts`

```diff
-    await expect(page.locator("body")).toContainText("n_train (development) = 753", { timeout: 5_000 });
+    await expect(page.locator("body")).toContainText("n_train (train-val) = 753", { timeout: 5_000 });
```

## `interactive/e2e-book/exercise-08-lite.spec.ts`

```diff
-    await expect(page.locator("body")).toContainText("n_train (development) = 753");
+    await expect(page.locator("body")).toContainText("n_train (train-val) = 753");
```

## Regenerated (mechanical, via each generator's `--write`; not hand-edited)

- `book/lite/files/exercise_06.ipynb`, `exercise_06_portable.ipynb`
- `book/lite/files/exercise_07.ipynb`, `exercise_07_portable.ipynb`
- `book/lite/files/exercise_08.ipynb`, `exercise_08_portable.ipynb`
- `book/downloads/chapter_06/exercise_06_portable.ipynb`
- `book/downloads/chapter_07/exercise_07_portable.ipynb`
- `book/downloads/chapter_08/exercise_08_portable.ipynb`
- `scripts/reference_notebooks/exercise_06_reference.ipynb`
- `scripts/reference_notebooks/exercise_07_reference.ipynb`
- `scripts/reference_notebooks/exercise_08_reference.ipynb`

## Rebuilt (mechanical, via `npm run build` in `interactive/`; gitignored, not committed)

- `book/_static/widgets/app/` (picks up the two `.ts` label changes above)

## Addendum: `scripts/generate_exercise_08_notebook.py` (unrelated follow-up, same commit)

```diff
@@ wp47-602-summary markdown cell -- "Questions to take away" @@
 5. Why does fitting PCA outside a cross-validation loop leak information,
    even though PCA does not use the target?
-6. Why are PCA and K-means invariant to the order the original 360 features
-   are stored in, while a decision tree's chosen splits are not?
```

Regenerated (mechanical, via `--write`): `book/lite/files/exercise_08.ipynb`,
`exercise_08_portable.ipynb`,
`book/downloads/chapter_08/exercise_08_portable.ipynb`,
`scripts/reference_notebooks/exercise_08_reference.ipynb`.

## Not changed (see WP67 spec, "Explicit scope exclusions")

- `scripts/decision_tree_model_audit.py`, `scripts/gradient_boosting_model_audit.py`,
  `scripts/pca_kmeans_audit.py`, their `*_result.json` outputs, and
  `tests/test_decision_tree_model_audit.py`,
  `tests/test_gradient_boosting_model_audit.py`,
  `tests/test_pca_kmeans_audit.py`.
- `scripts/build_portable_notebook.py` (`CHAPTER_06`/`07`/`08`, dead code).
- `book/config/abide_modeling.json` (internal `note`/`cv`/`cv_note`/
  `standardization` documentation fields).
