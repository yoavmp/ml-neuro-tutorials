# WP74 Report: Exercise 12, Common Mistakes and Pitfalls

## Result

Exercise 12 is redesigned, deployed, and verified on the public site. All 24 audited effects met their criteria.

- **Live notebook:** https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_12.ipynb
- **Deployed commit:** `24678219748865c08b55f2fc11e5161ce7088b83` (redesign in `26612f7`, merge `2a1370a`, test fix `2467821`)

The first CI run failed on a test, and the second passed. Details are under Deployment.

## What changed

- The six neutrally named cases are replaced by eleven repairs under explicit headings (Sections 1.1.1 to 1.4, and 2). The majority-class and metrics case is gone, with its question, controls, and references. Confounding, shortcut learning, and coefficient interpretation are omitted.
- Each demonstration has a prediction question, an incorrect example with a `# ⚠ MISTAKE` comment, a stored baseline, an executable copy to repair in place, a side-by-side comparison, and a question. Ten activities run both reference workflows independently of student edits.
- The example, the starter, and the solution are generated from one source block, so a starter cannot drift from its example.
- Repairs are verified by fitted rows, columns, groups, or selection logic, never by the score. Feedback does not block, and rerunning a repair refreshes its comparison without changing the baseline.
- All data are now simulated, so Exercise 12 no longer loads the ABIDE table. The specification needs controlled shifts, known truth, and fresh samples, which ABIDE cannot give. ABIDE itself is untouched and still used by other exercises.
- Template version is 2. The student, portable, and served copies are identical; repairs exist only in the reference notebook.

| File | Role |
|---|---|
| `scripts/generate_exercise_12_notebook.py` | Notebook generator |
| `scripts/exercise_12_simulations.py` | Data and paired experiments, embedded in the setup cell |
| `scripts/exercise_12_display.py` | Checks, comparison figures, and activities, embedded in the setup cell |
| `scripts/generate_exercise_12_cache.py` | `--run` precomputes activity curves, `--check` reproduces them, `--audit` tests every effect |

## Seed policy

| Seeds | Use |
|---|---|
| 12 | The one study on screen. Fixed as the exercise number and never changed |
| 9000–9029 | Designing the simulations |
| 1000 onward | Precomputed activity curves |
| 5000 onward | Independent audit (table below) |
| 7000–7019 | Independent seeds in the unit tests |

The pass criteria were written before any audit seed was run. Every comparison is paired: both workflows see the same simulated study.

**One redesign after a first look.** In 1.3.3, a 60-row test set was so noisy that the displayed study contradicted the average result. It now has 300 rows. The seed and the criteria stayed the same, and the full audit was rerun. It passed all criteria, and a further rerun on the committed code gave the same numbers.

## Observed effects on independent seeds

Default settings, mean ± SD across simulated studies. "Optimism" is the MSE on 2,000 fresh rows minus the reported MSE, so a positive value means the report was too good.

| Demonstration | Repeats | Metric | Mistake (mean ± SD) | Repaired (mean ± SD) | Criterion | Result |
|---|---|---|---|---|---|---|
| 1.1.1 scaler rows | 200 | validation MSE (points²) | 26.141 ± 4.886 | 50.580 ± 11.213 | mistake ≥20% lower (looks better) | PASS |
| 1.1.1 neighbors | 200 | fraction of validation rows with changed neighbors | 0.935 ± 0.046 | 0.000 ± 0.000 | ≥0.5 changed | PASS |
| 1.1.1 no shift | 200 | validation MSE | 26.196 ± 5.496 | 26.160 ± 5.223 | within 5% | PASS |
| 1.1.2 PCA rows | 200 | validation reconstruction MSE (z²) | 0.216 ± 0.025 | 0.353 ± 0.046 | mistake lower in ≥95% of studies | PASS |
| 1.1.2 fresh rows | 200 | fresh reconstruction MSE (z²) | 0.319 ± 0.037 | 0.353 ± 0.043 | validation gain ≥2× fresh gain | PASS |
| 1.1.2 prediction | 200 | validation prediction MSE (points²) | 31.161 ± 10.062 | 28.011 ± 9.044 | no direction required | PASS |
| 1.1.2 fresh prediction | 200 | fresh prediction MSE (points²) | 28.508 ± 6.074 | 27.658 ± 6.212 | no direction required | PASS |
| 1.1.3 selection | 100 | CV accuracy (labels are random) | 0.902 ± 0.034 | 0.505 ± 0.064 | mistake ≥0.75; repair 0.50 ± 0.03 | PASS |
| 1.1.3 k = p | 100 | CV accuracy, 10 features | 0.491 ± 0.066 | 0.491 ± 0.066 | identical | PASS |
| 1.2.1 y in X | 200 | test R² | 1.000 ± 0.000 | 0.389 ± 0.106 | mistake >0.999; repair 0.2–0.6 | PASS |
| 1.2.2 y in PCA | 200 | test R² | 0.667 ± 0.069 | 0.420 ± 0.096 | mistake higher by ≥0.15 | PASS |
| 1.3.1 tree depth | 200 | independent-data MSE (spikes²/s²) | 70.851 ± 6.016 | 45.604 ± 3.640 | mistake ≥20% higher | PASS |
| 1.3.2 test peeking | 300 | optimism: fresh − reported MSE | 10.499 ± 32.551 | 0.432 ± 34.231 | mistake ≥5; mistake − repair ≥5; repair within ±3 SE of 0 | PASS |
| 1.3.2 one candidate | 300 | optimism: fresh − reported MSE | 1.073 ± 34.243 | 1.073 ± 34.243 | identical | PASS |
| 1.3.3 winning CV (repair = test) | 300 | optimism: fresh − reported MSE | 28.181 ± 20.645 | 0.034 ± 11.978 | mistake ≥10; test within ±3 SE of 0 | PASS |
| 1.3.3 winning CV (repair = nested) | 300 | optimism: fresh − reported MSE | 28.181 ± 20.645 | -6.197 ± 31.929 | nested gap less than half as large | PASS |
| 1.4 new participants | 30 | test RMSE (ms), random → participant split | 18.536 ± 0.901 | 44.203 ± 3.582 | participant split ≥10 ms higher | PASS |
| 1.4 new conditions | 30 | test RMSE (ms), random → condition split | 18.536 ± 0.901 | 27.707 ± 2.808 | condition split ≥5 ms higher | PASS |
| 1.4 participant effect 40→80 ms | 30 | RMSE increase (ms), condition → participant split | 1.256 ± 0.352 | 39.806 ± 3.641 | participant split ≥25; condition split <5 | PASS |
| 1.4 condition effect 20→60 ms | 30 | RMSE increase (ms), participant → condition split | 0.069 ± 0.128 | 40.323 ± 6.600 | condition split ≥25; participant split <5 | PASS |
| 1.4 zero effects | 30 | RMSE (ms), random → participant split | 17.532 ± 0.824 | 16.078 ± 0.739 | all three splits within 4 ms | PASS |
| 2 KNN | 100 | validation MSE (years²) | 169.726 ± 22.445 | 25.289 ± 4.532 | raw ≥3× standardized | PASS |
| 2 linear regression | 100 | validation MSE (years²) | 16.399 ± 1.984 | 16.399 ± 1.984 | equal within 1e-6, and to scale 1 | PASS |
| 2 decision tree | 100 | validation MSE (years²) | 23.384 ± 3.790 | 23.384 ± 3.790 | means within 1%, and to scale 1 | PASS |

In the four 1.4 effect rows the two value columns are the two splits named in the metric, not a mistake and a repair.

### Data design and the displayed study (seed 12)

| Demonstration | Data design | Mistake | Repaired |
|---|---|---|---|
| 1.1.1 Scaler | 80 training and 80 validation rows; irrelevant voltage with 4× spread in validation; KNN, k = 5 | Validation MSE 23.0 | 60.2 |
| 1.1.2 PCA rows | 40 + 40 rows, 50 regions, 10 components; 1,000 fresh rows | Reconstruction MSE 0.262; prediction MSE 40.2 | 0.479; 28.8 |
| 1.1.3 Feature selection | 100 rows, 10,000 noise voxels, 20 selected, random balanced labels | Accuracy 91% | 52% |
| 1.2.1 Outcome in X | 200 rows, 4 predictors | Test R² 1.000 | 0.410 |
| 1.2.2 Outcome in PCA | 200 rows, 4 correlated networks, 1 component | Test R² 0.666 | 0.437 |
| 1.3.1 Tree depth | 120 + 120 rows, curved noisy response; 2,000 fresh rows | Depth 15, fresh MSE 64.7 | Depth 3, fresh MSE 45.2 |
| 1.3.2 Test peeking | 40 / 20 / 20 rows, 30 features, 17 alphas; 2,000 fresh rows | Reported 48.0, fresh 99.7 | Reported 63.8, fresh 122.4 |
| 1.3.3 Winning CV score | 60 development and 300 test rows, 30 candidate sets; 2,000 fresh rows | Reported 93.8, fresh 125.7 | Reported 114.0, fresh 125.7; nested CV 150.8 |
| 1.4 New participants | 40 × 8 crossed design, 80 test cells | RMSE 19.5 ms, 37 shared participants | 39.1 ms, 0 shared |
| 1.4 New conditions | Same table | RMSE 19.5 ms, 8 shared conditions | 30.1 ms, 0 shared |
| 2 Feature scale | 150 + 150 rows, one signal, noise feature × 100 | KNN MSE 165.4 | 23.6 |

### Effects that need careful reading

- **A leak does not always flatter the model.** PCA fitted on validation rows improves their reconstruction but makes prediction slightly worse on average (31.2 against 28.0). The notebook says the direction can go either way.
- **Part of the PCA gain is real.** The leaking PCA learns from twice as many rows, so about a quarter of its reconstruction gain also appears on fresh rows.
- **Peeking damages the report more than the choice.** In the displayed study the peeked alpha even generalizes better (99.7 against 122.4), but its reported MSE is about half its fresh MSE. The notebook states this.
- **Single studies are noisy for 1.3.2 and 1.3.3.** The SD of one study's optimism is larger than, or close to, the average effect. Those activities therefore show averages over 300 studies.
- **Nested CV is somewhat pessimistic** (−6.2), because its models train on fewer rows.

## Checks run

| Check | Where | Result |
|---|---|---|
| Python unit tests | CI, one process | 1,434 run, 35 skipped, no failures |
| Frontend unit tests | CI and local | 481 passed |
| Generator freshness, all 12 exercises | CI and local | Passed |
| Standalone widget browser tests | CI and local | 299 passed |
| Book and JupyterLite browser tests | CI | 141 passed, including 4 for Exercise 12 |
| Exercise 12 browser tests | Public site | 4 passed |
| Student notebook, all 57 code cells | Local Jupyter kernel | No errors; 11 starters unverified, as intended |
| Reference notebook, all 57 code cells | Local Jupyter kernel | No errors; 11 repairs verified |
| Both notebooks with older libraries | Local, NumPy 2.0.2, pandas 2.2.2, scikit-learn 1.6.1, Matplotlib 3.10.0, ipywidgets 7.7.1 | No errors |

The kernel and older-library runs started in folders without the course data, so the notebook needs no data files.

### Local failures that CI did not reproduce

- Tests for Exercises 10 and 11 fail on this machine. The Exercise 11 errors (`Could not infer dtype of numpy.uint8`) point to an incompatible local torch and NumPy pair.
- Five Exercise 1 kernel-startup browser tests timed out in a parallel run. Run one at a time, four passed. The fifth, which adds a 9-second download delay, still exceeded its 30-second limit on this busy machine. All five passed in CI.

### Runtime

| Run All | Time |
|---|---|
| Local Jupyter kernel | 21 s |
| Browser, local build, nothing else running in it | 45 s |
| Browser, public site, while two other test browsers ran | 96 s |
| Full audit | 57 s |

## Deployment

| Run | Result |
|---|---|
| [52498350300](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52498350300), `2a1370a` | Failed after 23 min; nothing published |
| [52502666788](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52502666788), `2467821` | Passed in 1 h 42 min and published |
| [52519214955](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52519214955), GitHub Pages | Passed |

**The failure** was in a test, not the notebook. The figure-leak check expected no open figures, but CI runs every test file in one process and earlier exercises had left 125 open. The check now compares against the figures open at the start. It was confirmed with 125 figures already open.

**Verified on the public site, in fresh browser profiles:**

- The served student and portable notebooks are byte-identical to the deployed commit (SHA-256 `0bfcf19d…2bc9f0c`).
- Run All finishes with no errors, and no untouched starter is reported as repaired.
- All section headings are present, and the trials table shows P01 in conditions A to H, then P02 in A and B.
- Activities respond at both ends of every control without accumulating plots. Sliders are at least 160 px wide on a desktop screen, and the page works at 390 px.
- All 11 repairs verify when typed in, and questions grade.
- The download keeps student edits, and the reset restores the starter.
- The majority-class case, balanced accuracy, confounding, shortcut learning, and ABIDE do not appear.

## Loading the new version safely

JupyterLite keeps each student's own copy in the browser, so a student who opened the old Exercise 12 still sees it. Nothing overwrites that copy automatically. To get the new version, click **Download my notebook** to keep the old work, then **Reset from course template**. The Exercise 12 page now explains this.

## Limitations

- **No real Colab session was run.** Compatibility was checked locally with the older library versions listed above.
- Browser tests used Chromium only.
- The effects are properties of these simulations. They show the direction of each mistake, not its size in real studies.
- Averages across repeated studies are precomputed for all ten activities (30 to 300 studies per setting), because repeating them in the browser would be too slow. `--check` confirms that the stored values reproduce.
- The unrelated untracked `exploratory/` folder was left alone and is not in any commit.
