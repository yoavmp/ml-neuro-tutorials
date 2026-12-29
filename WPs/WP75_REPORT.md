# WP75 Report: Exercise 12 with ABIDE

## Result

Exercise 12 is live with real ABIDE data throughout, and the public notebook passed its browser tests.

- Notebook: https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_12.ipynb
- Chapter page: https://yoavmp.github.io/ml-neuro-tutorials/chapters/chapter_12/exercise_12.html
- Deployed commit: [`f60d20f`](https://github.com/yoavmp/ml-neuro-tutorials/commit/f60d20f6e3fefbb65acbf30dd38c98e0380e46d1). The main change is [`75550a4`](https://github.com/yoavmp/ml-neuro-tutorials/commit/75550a4).

## What changed

- Every example now predicts `AGE_AT_SCAN` from the course ABIDE data. All simulations, generated labels, and their caches are gone, together with participant and condition leakage (both repairs, controls, questions, and tests).
- There are nine repairs, nine graphs, and nine questions. Each graph has one axes and appears only in the editable cell. The slider, where there is one, redraws the same graph.
- Until a repair is verified, the graph compares the stored mistake with a labeled **correct reference**. After that, it shows the student's own results.
- The correct references are stored numbers, so the student copy contains no solution code. They come from running the reference notebook's own cells. A check fails if the code, the data, or the numbers change.
- Repairs are verified by fitted rows, input columns, and selection logic, never by the score. The checks also reject plausible but wrong repairs.
- Template version is 3.

## Data

| Item | Value |
|---|---|
| Source | ABIDE II tables from `neurohackademy/nh2020-curriculum`, commit `e4eed3c4`, the same source as earlier exercises |
| Participants | 1,004, all with a valid age (5.1 to 64.0 years) and complete thickness |
| Predictors | 360 `fsCT_` cortical-thickness columns in mm, in the course's column order |
| Target | `AGE_AT_SCAN` in years. The course brain table calls it `age`; the two were compared for all 1,004 participants and agree |
| Demographics | Used in Section 2 only. `SEX`: 765 coded 1 (male), 239 coded 2 (female). `FIQ`: 908 known, 96 missing |
| New file | `book/lite/files/data/abide_age_brain_fiq.csv` adds FIQ in the same row order. No existing data file was changed |

The browser version reads the course files. Elsewhere, such as in Colab, the notebook downloads the public tables. That source has another column order, so the loader applies the course order and rounding. Both routes gave identical printed scores.

## Settings

All splits use seed 12, the exercise number. Seeds, sizes, candidates, and column subsets were fixed before any result was seen, and none was changed afterwards.

| Example | Rows | Model and default | Control |
|---|---|---|---|
| 1.1.1 | 100 random splits per size, with one validation participant per four training participants | KNN, k = 5; 50 training | 20, 50, 100, 200, 500 training |
| 1.1.2 | 753 training, 251 validation | PCA on raw mm, then linear regression; 10 components | 2, 5, 10, 20, 50 |
| 1.1.3 | Same split | Standardized Ridge, alpha 10; top 10% | 1, 5, 10, 20, 50, 100% |
| 1.2.1 | Same split | Linear regression, 360 features (full rank) | None |
| 1.2.2 | Same split | Standardize, PCA (5), linear regression; 20 evenly spaced regions | None |
| 1.3.1 | 602 training, 201 validation, 201 test | Tree, depths 1 to 15 | None |
| 1.3.2 | 50 partitions: 200 training, 100 validation, 100 test, 604 audit | Standardized Ridge, 13 alphas from 0.1 to 100,000 | None |
| 1.3.3 | 50 splits: 200 training, 804 test | 5-fold CV over 4 Ridge and 4 KNN models | None |
| 2 | 681 training, 227 validation, all with known FIQ | KNN (k = 5), linear regression, tree (depth 5); `SEX`, `FIQ`, and 20 regions | 10, 20, 50, 100, 360 regions |

All training sizes in 1.1.1 were feasible, so none was reduced. The 20 regions are evenly spaced along the course's column order, which does not depend on any outcome.

## Observed MSE (years², lower is better)

| Example | Mistake | Corrected | Reading |
|---|---|---|---|
| 1.1.1 Scaler, 50 training | 56.45 | 56.05 | No systematic optimism. The mistake was lower in 36 of 100 splits and higher in 51 |
| 1.1.2 PCA, 10 components | 28.42 | 28.10 | Reversed and very small |
| 1.1.3 Selection, top 10% | 31.58 | 31.48 | Reversed and very small |
| 1.2.1 Age in X | 0.00 | 48.14 | Very large |
| 1.2.2 Age in PCA | 25.50 | 40.39 | Large |
| 1.3.1 Tree depth, test MSE | 60.90 (depth 15) | 32.12 (depth 3) | The mistake chooses a much worse model |
| 1.3.2 Alpha, reported test MSE | 33.13 (audit 36.19) | 34.17 (audit 35.83) | Peeking widens the gap to the audit from 1.66 to 3.06 |
| 1.3.3 Winning CV score | 37.10 | 36.92 | No optimism on average; 25 of 50 splits on each side |
| 2 KNN | 62.57 | 39.37 | Standardizing helps |
| 2 Linear regression | 49.52 | 49.52 | Unchanged |
| 2 Decision tree | 64.38 | 65.00 | Almost unchanged |

### Other slider settings

| Example | Setting: mistake / corrected |
|---|---|
| 1.1.1 | 20: 54.78 / 54.06; 100: 46.01 / 46.03; 200: 37.67 / 37.74; 500: 37.84 / 37.83 |
| 1.1.2 | 2: 41.47 / 41.07; 5: 30.99 / 31.27; 20: 27.81 / 27.74; 50: 25.70 / 25.46 |
| 1.1.3 | 1%: 40.93 / 37.80; 5%: 31.41 / 32.88; 20%: 30.05 / 30.92; 50%: 37.04 / 36.01; 100%: 42.27 / 42.27 |
| 2, KNN | 10: 74.40 / 54.27; 50: 55.20 / 40.86; 100: 49.86 / 30.14; 360: 46.29 / 27.83 |

### Weak and reversed effects

- **The three preprocessing leaks barely matter in these data.** With hundreds of participants, the validation rows change the fitted scaler, components, and ranking very little. The direction of the difference varies with the setting.
- **The scaler example does show the effect of sample size.** The average absolute difference per split falls from 3.02 with 20 training participants to 0.59 with 500. Part of the early spread is noise from tiny validation sets.
- **The alpha result is modest.** The audit gap is 3.06 when peeking (standard error 1.40) and 1.66 without (standard error 1.28). The fair report also misses somewhat, so the notebook asks students to compare the two gaps.
- **The winning CV score is not optimistic here.** Choosing the best of eight scores lowers it, but each CV model trains on 160 instead of 200 participants, which raises it. The notebook explains both.

The notebook text says that a correct pipeline can score the same or worse, and promises no direction for these examples.

## Checks

### CI, on the deployed commit

| Check | Result |
|---|---|
| Python tests | 1,436 passed |
| Frontend unit tests | 481 passed |
| Widget app browser tests | 299 passed |
| Book and JupyterLite browser tests, including Exercise 12 | 141 passed |
| Generated notebooks up to date, data exports valid | Passed |

### Public site, in a clean Chromium browser

| Check | Result |
|---|---|
| Student notebook, portable notebook, and FIQ file | Byte-identical to the deployed commit |
| Untouched notebook, Run All | No errors; all nine examples say the mistake is still there; one graph each |
| Sliders at both ends | The same graph is redrawn, with no extra plots |
| 390 px wide screen | No page overflow; control labels readable |
| All nine repairs typed in | All verified |
| Question feedback, **Download my notebook**, **Reset from course template** | Work; the download contains the repairs and the written answer |
| Saved edit after a page reload | Kept; removed only by the reset |

### Local kernels

| Check | Result |
|---|---|
| Student copy in an empty folder with the public download | 37 code cells, no errors, 9 unrepaired |
| Reference copy, same conditions | 37 code cells, no errors, 9 verified |
| Older libraries similar to Colab's (NumPy 2.0.2, pandas 2.2.2, scikit-learn 1.6.1, Matplotlib 3.10.0, ipywidgets 7.7.1) | No errors, identical printed scores |

### Runtime

Run All takes about 60 to 70 seconds on the public site (two runs, side by side), after about 14 seconds of kernel startup. It takes about 21 seconds in a local kernel, plus the data download.

## Deployment

| Step | Run | Result |
|---|---|---|
| Full CI and publish for `f60d20f` | [52614547921](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52614547921) | Success, 1 h 58 min |
| GitHub Pages for `f60d20f` | [52633875865](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52633875865) | Success |
| Earlier merge `dbc7854`, now superseded | [52614442313](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52614442313) | Success |

The first live browser run failed. The test clicked **Run All** while the page was still initializing, and JupyterLab dropped the click. The test now waits until the kernel is ready, and all four tests then passed on the public site. The notebook itself did not change. This test fix is committed with this report, after the deployed commit.

## Returning students

JupyterLite keeps each student's own copy in the browser, and nothing overwrites it automatically. To get this version, click **Download my notebook** to keep the old work, then **Reset from course template**. The Exercise 12 page explains this.

## Limitations

- **No real Colab session was run**, because it needs a signed-in Google account. The Colab evidence is the local run with older libraries and the public download.
- Browser tests used Chromium only, not Safari or Firefox.
- **Run All** can be ignored if a student clicks it in the first few seconds, while the page is still initializing. This happened in 2 of 4 deliberately early clicks on this notebook. Nothing is damaged, and clicking again works.
- The observed numbers describe these splits and settings. They are not general estimates of how much each mistake matters.
