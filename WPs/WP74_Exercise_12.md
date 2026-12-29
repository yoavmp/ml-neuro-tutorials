# WP74 | Exercise 12 — Common Mistakes and Pitfalls

Claude Code, implement this entire work package in yoavmp/ml-neuro-tutorials, run the checks, commit, push, deploy through the course's existing release workflow, and verify the public result. Continue through deployment and live verification. Report any real blocker and the exact remaining step. Planning alone is insufficient.

[Live Exercise 12](https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_12.ipynb)

## Scope and teaching format

Inspect repository instructions, current branch, working tree, latest WP number, canonical notebook source, generators, activity helpers, build targets and CI first. Renumber WP74 if taken. Preserve unrelated edits. Update Exercise 12, its dependent assets, tests, course descriptions and all maintained variants together. Keep its existing delivery route and download/reset behavior. Follow the course conventions for JupyterLite, Colab and solved copies. Keep solutions out of student-facing outputs.

Remove the majority-class and misleading metrics case, including orphaned questions, controls and references. Omit confounding, shortcut learning and coefficient interpretation. Keep useful existing interactions, expanding and moving them with their examples. Replace mystery headings with the explicit headings below. Update the contents, transitions and closing prompts.

Open with a prominent callout.

> **Every mistake in this notebook runs without an error and can produce a plausible result.** Before trusting a score, ask what information the model used and which future observations the score represents.

Use this repeatable classroom format for each demonstration.

1. State the prediction question and the expected effect. Show a short runnable incorrect example. Mark the offending line with a conspicuous inline comment such as `# ⚠ MISTAKE — validation rows influence the fitted mean`. Bold the exact offending expression in nearby Markdown. Explain its consequence.
2. Use meaningful names such as X_train_val, selected_depth_by_train, held_out_conditions and noise_multiplier. Remove opaque case numbers from teaching code. Preserve stable internal IDs where needed by course tooling.
3. Put **YOUR CODE HERE — repair the marked line(s)** above an executable copy of the incorrect code. Students should overwrite the mistake in place. No blanks, ellipses, pre-corrected lines or mandatory rewrites. Preserve baseline outputs separately before the editable cell. Keep shared setup outside the duplicated block. Give procedural cases a short editable selection or split step too.
4. Show a side-by-side comparison and a conceptual question using the course's existing question mechanism. Label the editable result “Your version” until verified. Initially both versions must agree. Provide nonblocking feedback on unchanged code. Check actual fitted rows, predictors, groups or selection logic independently of the score. Rerunning a repair must refresh comparisons without altering the baseline. Let the activity demonstrate both reference workflows independently of student edits. Provide complete working repairs in the teacher version.
5. Keep defaults fast, use shared random draws for paired comparisons and label simulated data. Use compact plots with units, legends, consistent colors and text labels. Cache expensive repeated simulations or precompute them reproducibly for browser use. Controls must update relevant outputs without accumulating plots.

## 1. Leaky Pipelines

### 1.1 Preprocessing leakage

**1.1.1 Fitting a scaler on training and validation rows.** Concatenate both sets for the incorrect fit. Repair by fitting on training rows alone and applying the fitted transform to both sets. Retain the learned-statistics comparison. Use a distance-sensitive estimator such as KNN, with a meaningful feature-specific spread shift. Vary shift strength and show fitted scales, changed neighbors and validation error. Ordinary least squares with an intercept can conceal the mistake through scale invariance. Explain why this is leakage even without labels.

**1.1.2 Fitting PCA on training and validation rows.** Keep scaling training-only in both paths. Vary only the PCA fit rows. Apply the same fitted basis to both partitions, with identical component count and downstream estimator. Compare projection directions or subspaces, validation reconstruction MSE and prediction error. Vary retained components or training size. Include independent evaluation data to illustrate whether apparent gains transfer. Clearly distinguish reconstruction from prediction.

**1.1.3 Selecting features before cross-validation.** Use approximately 100 independent observations, balanced random labels and independent noise features. Compare SelectKBest(f_classif) fitted globally before CV with selection inside a Pipeline refitted in every fold. Use identical stratified folds and classifier. Vary available features from 10 to 10,000 on a log grid and selected count with k capped at p. Default to 20 of a large pool. Plot paired mean accuracy, variability and the 50% chance line. Demonstrate inflated global selection accuracy and near-chance proper CV. Include the k = p sanity check. Explain circular analysis in voxel selection and distinguish this supervised leak from the two unsupervised examples.

### 1.2 Target leakage

**1.2.1 Including y directly in X.** Append the measured outcome to predictors before splitting. Show the offending column, implausibly good held-out performance and why prediction would require knowing the answer. Repair the original feature list for both partitions. Compare against predictors alone using the same rows. Use a regression target with a realistic noisy signal.

**1.2.2 Including y before PCA.** Preserve the existing contaminated PCA demonstration and deployment question. Fit scaling and PCA only on training rows in both paths. Include y in the contaminated input to both transforms, then remove it before fitting and transforming in the repair. Show component loadings, held-out performance and which raw inputs a future prediction needs. Use correlated noisy predictors so the retained projection carries target information. Keep the number of components explicit. Explain why training-only fitting cannot fix an invalid feature list.

### 1.3 Model selection mistakes

**1.3.1 Selecting tree depth by training MSE.** Keep the existing depth sweep. Compute and store both training and validation MSE inside the same loop. Initially choose the index minimizing training MSE even though validation MSE is available. Repair only the selection criterion. Plot both curves and mark both chosen depths. Use noisy nonlinear data and sufficient depth to show overfitting. Compare the frozen choices on independent data. Keep existing selection and deployment questions.

**1.3.2 Test-set peeking.** Move the existing alpha search here. Replace the words-only repair with a duplicated runnable search. Initially select alpha using test MSE. Repair by using validation MSE, freezing alpha, then evaluating once on untouched test rows. Keep an extra independent simulation audit sample to measure optimism after peeking. Vary search breadth. Compare the winning reported MSE with fresh-sample MSE across repetitions. Explain why changing a decision after viewing a final score requires fresh evaluation data.

**1.3.3 Reporting the winning CV score as final performance.** Keep this brief. Show how selecting and reporting the same best inner CV score introduces optimism. Compare with independent testing and nested CV, with all tuning inside each outer training fold. Vary candidate count on a fixed candidate sequence and plot repeated mean score gaps. State the score direction and use consistent units. Explain the distinction from repeatedly consulting a test set.

### 1.4 Participant leakage and the wrong split for the question

Simulate a complete crossed design with 40 participants, eight conditions A–H and one observation per combination. Sort by participant then condition. Display the first ten rows including IDs, condition, example neural features and continuous reaction time in ms. Verify eight P01 rows followed by P02 A and B. Use plausible units and keep identifiers out of the predictor matrix.

Generate stable multivariate participant and condition signatures, independent participant and condition effects on reaction time, a transferable signal and trial noise. For example, concatenate separate noisy fingerprint vectors for each factor and a signal feature. An additive kernel over the two signature blocks plus a linear signal term can learn effects for familiar levels. Choose a simple effective model and explain it. Avoid encoding the outcome itself. Keep data generation and complex plotting helpers outside student repair cells.

Ask students to match each prediction question to a split before revealing scores.

| Question | Appropriate holdout | Check |
|---|---|---|
| New participants doing familiar conditions | Entire participant rows | Zero shared participants, all conditions represented in training |
| Familiar participants doing new conditions | Entire condition columns across everyone | Zero shared conditions, all participants represented in training |
| Missing observations from familiar participants and conditions | Random cells | Both levels of each test cell occur in training |

Show three aligned participant × condition grids with training in blue and test in orange. Use equal test counts, e.g. 10 participants, two conditions or 80 random cells. Ensure every random test cell has familiar levels. Display overlap counts and paired test errors. Add question selection, immediate explanatory feedback and independent participant-effect and condition-effect sliders. Freeze the draws while changing strengths. Include one editable random-split starter for each of the two grouped repairs. Explain that random splitting can be valid for the third question. Scores across different questions estimate different quantities.

Show how stronger participant effects primarily widen the gap for unseen participants and stronger condition effects widen it for unseen conditions. Include a zero-effect comparison. Connect to HW4's 30-second EEG epochs, 12 training and three held-out people, and participant-grouped inner CV. Clarify that this example holds out a predictor context while predicting reaction time. Holding out an entire target class in standard sleep-stage classification asks a different question.

## 2. Ignoring Feature Scale

Use one **regression** dataset and identical splits, targets and MSE units for all models. Combine a strong continuous predictor with independent irrelevant noise. Multiply only the noise feature by a positive scale factor from 1 to 1,000 on a logarithmic slider. Hold samples, noise draws and model settings fixed. Choose a default showing clear KNN deterioration.

Compare at least KNN regression, ordinary LinearRegression with intercept, and a decision tree regressor with fixed seed. Optionally include fixed-alpha Ridge or fixed-gamma RBF SVR if responsive. Display raw and training-standardized performance for every model together. Use model selection for a detailed plot of fitted predictions or nearest neighbors for a fixed query. Show how distances change for KNN. Keep plot coordinates comparable across scale changes. Include a copied unscaled starter with a minimal pipeline repair.

Explain why ordinary least-squares predictions remain stable under invertible rescaling of full-rank inputs, while its coefficients change units. Tree splits generally preserve order. Standardization should stabilize KNN. Avoid claims that all linear models are scale-invariant. Tie this back to fitting the scaler on training rows only.

## Closing callout

> **Every incorrect example ran successfully and could produce a convincing result.** Before trusting your next analysis, check what was available at prediction time, where each transformation was fitted, how the model was chosen, who or what was held out, and whether feature units affected the fit.

End with one short reflection asking students to identify a check they will add to their own workflow.

## Verification and release gates

- Execute the unchanged student notebook and the fully repaired version from clean kernels. Exercise every repair in place and rerun its dependent cells. Check copied starters against the incorrect examples, including repeat execution. Verify unchanged starters do not falsely pass. Confirm removed activities are gone and no stale section counts remain.
- Record a row per demonstration in the WP report with data design, seed policy, repetitions, metric, observed baseline and repaired values, expected direction and pass/fail. Use paired repeated draws for statistical claims, report variability and check independent seeds. Set reasonable tolerances before checking results. Avoid selecting favorable seeds or hardcoding scores.
- Require visible differences at default settings where expected. Verify near-chance honest noise classification, target contamination gains, tree generalization gap, selection optimism, both grouped holdout effects and KNN degradation. Verify stable OLS predictions numerically and tree stability within tolerance. For scaler and PCA leakage verify contamination directly and show a measurable consequence. If predictive direction varies, show that honestly. Redesign a weak demonstration using a justified simulation and document it. Never require every leak to improve prediction.
- Run repository content checks, relevant unit and browser tests, and the normal full release checks. Test the actual interactive controls at defaults and extremes, reset behavior, downloaded notebook and supported Colab workflow. Inspect layouts at classroom screen size. Record runtime and evidence. Distinguish local compatibility checks from a real Colab run.
- Commit only intended changes, push and deploy using the established branch and Pages workflow. Monitor CI through completion. Resolve failures within scope and rerun. Verify the public URL in a fresh browser profile against the deployed revision, including headings, first-ten-row table, controls, student starter, downloaded contents and absence of removed topics. Preserve existing users' local edits. Explain how to load a fresh template safely if necessary.
- Save the report following repository conventions. Return commit SHA, CI and deployment URLs, live link, observed effect table, checks run and any limitations. Distinguish an implemented change from a verified live deployment.
