# WP76 Report: Exercise 12, sample size and reliable sliders

## Result

The new Exercise 12 is [live](https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_12.ipynb). CI passed, and on the live site all four sliders redraw their graphs, both in the untouched notebook and after all eight repairs.

**The Colab sliders are not verified.** I couldn't open a signed-in Colab session, so the fix is tested in Jupyter and JupyterLite only. Please try the solved copy in Colab before class (see [Colab check](#colab-check)).

## What changed

- The three preprocessing examples share one experiment: 100 random splits of 20 to 1,004 ABIDE participants, with a **Total participants** slider in each section. The component and feature-percentage sliders are gone.
- Their mistakes are now written the way people make them: preprocess everything, then split. The repair is to split first.
- "Reporting the winning CV score" is removed, with its searches, stored results, question, tests, and text. Eight repairs, eight questions, and one graph per repair remain.
- All four sliders use a new drawing method (see [Slider diagnosis](#slider-diagnosis)).
- Repairs in Section 1.1 are checked by recording what each scikit-learn step receives, never by the score. Other correct ways to write a repair, such as a pipeline, also pass.
- The introduction, instructions, questions, closing, course page, and manifest are updated. The template version is 4.

Target leakage, tree depth, test-set peeking, and feature scales keep their previous design and give the same numbers as in WP75.

## Data and rows

- ABIDE only: 1,004 participants, 360 cortical-thickness features in mm, target `AGE_AT_SCAN` (5.1 to 64.0 years). The source is the public ABIDE II tables in `neurohackademy/nh2020-curriculum`, commit `e4eed3c4`. No data file changed.
- For seeds 12 to 111, `default_rng(seed)` permutes the cohort, the first *n* participants are kept, and the first `floor(0.8 n)` of them are for training. Examples: 16/4 at n = 20, 64/16 at n = 80, 803/201 at n = 1,004.
- Tests confirm the exact rows, and that both versions and all three examples use them in the same order.
- A separate plain-NumPy calculation that shares no code with the notebook reproduces the paired results. It covers all 100 splits at n = 20, 80, and 200, and 10 splits at n = 1,004.

## Section 1.1: paired results

Mean validation MSE in years². The gap is the mean absolute difference within a split, also shown as a percentage of the correct MSE. The last column counts splits where the mistake looked better / worse.

| Example | n | Mistake | Correct | Gap | Gap % | Better / worse |
|---|---:|---:|---:|---:|---:|---:|
| Scaler | 20 | 73.94 | 74.76 | 3.87 | 5.2% | 30 / 26 |
| Scaler | 40 | 58.76 | 58.33 | 1.97 | 3.4% | 34 / 49 |
| Scaler | 60 | 50.61 | 50.98 | 2.13 | 4.2% | 42 / 42 |
| Scaler | 80 | 53.85 | 53.79 | 2.67 | 5.0% | 47 / 42 |
| Scaler | 100 | 49.93 | 49.66 | 2.65 | 5.3% | 50 / 45 |
| Scaler | 200 | 43.93 | 43.69 | 1.56 | 3.6% | 37 / 62 |
| Scaler | 500 | 36.52 | 36.36 | 0.59 | 1.6% | 42 / 56 |
| Scaler | 1,004 | 33.46 | 33.37 | 0.46 | 1.4% | 49 / 51 |
| PCA | 20 | 118.17 | 68.59 | 66.99 | 97.7% | 33 / 67 |
| PCA | 40 | 67.23 | 52.12 | 23.92 | 45.9% | 37 / 63 |
| PCA | 60 | 48.02 | 46.73 | 7.60 | 16.3% | 50 / 50 |
| PCA | 80 | 52.20 | 50.23 | 6.61 | 13.2% | 46 / 54 |
| PCA | 100 | 53.54 | 50.68 | 7.65 | 15.1% | 45 / 55 |
| PCA | 200 | 46.91 | 47.00 | 1.70 | 3.6% | 51 / 47 |
| PCA | 500 | 41.52 | 41.56 | 0.64 | 1.5% | 56 / 44 |
| PCA | 1,004 | 41.66 | 41.71 | 0.34 | 0.8% | 47 / 53 |
| Selection | 20 | 49.87 | 76.95 | 28.77 | 37.4% | 81 / 19 |
| Selection | 40 | 53.15 | 64.86 | 16.87 | 26.0% | 71 / 29 |
| Selection | 60 | 53.26 | 59.66 | 11.76 | 19.7% | 64 / 36 |
| Selection | 80 | 57.86 | 61.97 | 10.17 | 16.4% | 62 / 38 |
| Selection | 100 | 54.98 | 58.22 | 8.63 | 14.8% | 60 / 40 |
| Selection | 200 | 49.41 | 50.45 | 3.84 | 7.6% | 51 / 49 |
| Selection | 500 | 41.34 | 41.32 | 1.60 | 3.9% | 43 / 57 |
| Selection | 1,004 | 40.16 | 40.06 | 0.53 | 1.3% | 45 / 54 |

These match the pilot figures in the specification at every size it lists.

**What students can see**

- **Scaler:** small, two-sided changes at every size. No systematic optimism.
- **PCA:** very large changes at n = 20, but mostly **against** the mistake (mean 118.17 vs 68.59). One split reaches an MSE of 1,490. The spread is wide, but the mistake is not optimistic.
- **Feature selection:** the only one with clear optimism. At n = 20 the mistake looks better in 81 of 100 splits (49.87 vs 76.95). The advantage is gone by n = 500.
- With the full cohort, all three gaps are below 1.5% of the MSE.

**Why a strip plot:** I compared it with the paired scatterplot on the real results. In the scatterplot, a few extreme splits squeezed the full cohort into a small blob, and the gaps were hard to see. I therefore used the strip plot that the specification allows, in all three examples. The vertical axis rescales with *n*, and the notebook says so.

## Other examples

| Example | Mistake | Corrected |
|---|---:|---:|
| 1.2.1 Age in X | 0.00 | 48.14 |
| 1.2.2 Age in PCA | 25.50 | 40.39 |
| 1.3.1 Tree depth, test MSE | 60.90 (depth 15) | 32.12 (depth 3) |
| 1.3.2 Ridge alpha, reported test MSE | 33.13 (audit 36.19) | 34.17 (audit 35.83) |
| 2 KNN, 20 cortical features | 62.57 | 39.37 |
| 2 Linear regression | 49.52 | 49.52 |
| 2 Decision tree | 64.38 | 65.00 |

## Slider diagnosis

**The cause of the frozen figures in Colab is not confirmed.** I ran WP75's solved notebook and moved its four sliders after Run All:

| Setup | Result |
|---|---|
| JupyterLab 4, ipywidgets 8 | All four redrew |
| JupyterLab 3, ipywidgets 7.7.1, the version I used to stand in for Colab | All four redrew |
| The same, with two browser pages sharing one kernel | Selection and Section 2 froze or lagged once, while the slider itself moved. A repeat did not freeze |

The code gave no reason for PCA to work and the others to freeze: all four used the same function, and I found no overwritten variables. Two weak points remain as possible causes:

1. **Captured output.** Each redraw depended on Jupyter sending a new Matplotlib figure to the right output area. The one freeze I saw fits this.
2. **Colab's widget manager.** Exercise 11 turns it on, but Exercise 12 did not.

The new version removes both:

- Each slider writes new PNG bytes into one persistent image, with a text line above it. Captured output and `pyplot` are not used.
- Colab's widget manager is turned on, in Colab only.
- Each slider keeps its own data, so later cells cannot change it.
- If drawing fails, the old graph is removed and the error is shown.
- As a fallback, students can add `start=200` to a `compare_...` line and rerun the cell. The notebook explains this.

## Slider checks

Each check ran after the last notebook cell. "Pass" means that the displayed pixels changed at each new setting, the default brought back exactly the original image, and one graph remained.

| Setup | Untouched notebook | Solved notebook |
|---|---|---|
| Python tests, every setting of every slider | Pass; plotted values match the stored results, other graphs unchanged | Pass |
| JupyterLab 4, ipywidgets 8 | Pass, after rerunning each section | Pass, keyboard and mouse |
| JupyterLab 3, ipywidgets 7.7.1 | Pass, after rerunning each section | Pass, keyboard and mouse |
| JupyterLite, local build | Pass, also when alternating two sliders | Pass, also after rerunning a section |
| JupyterLite, live site | Pass, keyboard and mouse | Pass, also after rerunning a section |
| **Google Colab** | **Not tested** | **Not tested** |

Before/after images for each slider are in `WPs/reports/wp76_screenshots/`.

## Other checks

- **CI:** 1,446 Python tests, 481 frontend tests, 299 widget browser tests, and 142 book browser tests passed.
- **Exercise 12 browser tests:** 5 of 5 pass on a local build and on the live site. They cover Run All, sliders before and after the repairs, a 390 px screen, all eight repairs, the questions, download, and reset.
- **Clean kernels:** both notebooks run from an empty folder with the public download and no errors, with current libraries and with the older set that stands in for Colab. The solved copy shows 8 verified repairs, and the untouched one shows 8 unrepaired.
- **Saved work (live):** an edit survives a page reload, and **Reset from course template** removes it.

## Runtime

| Step | Time |
|---|---|
| Run All in a local kernel, including the download | About 20 s untouched, 30 to 35 s solved |
| Run All in the browser, untouched | About 60 s |
| Repaired cell in the browser | Scaler 4 s, PCA 23 s, selection 14 s, with a progress message |
| Slider in the browser, stored or already computed | Under 1 s |
| Slider in the browser, first use of a size after a repair | Up to 11 s (PCA, n = 500) |

The slider results of the unedited mistakes and the correct reference are stored in advance. If a student edits the mistake, the notebook computes its results instead of using the stored ones. After a repair, everything shown for the student comes from their own code.

## Deployment

- Commits: `44259a3` (implementation) and `6ade9ee` (merge to `main`).
- [CI run 52763467181](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52763467181): passed in 1 h 52 min, with no fixes needed.
- [Pages run 52783318841](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52783318841): passed. `gh-pages` was built from `6ade9ee`.
- Both served notebooks (JupyterLite and portable) are byte-identical to the committed files.
- This report and its screenshots were committed afterwards and do not change the site.

## Solved copy

`~/Downloads/Exercise_12_ABIDE_Solved_WP76.ipynb` has all eight repairs filled in, all questions unanswered, and no saved outputs. It is not linked from the course site. The repository is public, though, and it contains the same solutions in `scripts/reference_notebooks/`, as it does for the other exercises.

### Colab check

1. Open Colab, choose **File > Upload notebook**, and select the solved copy.
2. Choose **Runtime > Run all** and wait for the last cell.
3. Move the sliders in 1.1.1, 1.1.2, 1.1.3, and Section 2. The text line and the graph should both change.
4. If a graph stays frozen, note whether the text line changed. That shows whether the slider or only the image failed.

## Getting the new version

JupyterLite keeps each student's own copy. To update it, click **Download my notebook** to keep the old work, then **Reset from course template**. The Exercise 12 page explains this.

## Limitations

- Colab is unverified, and the cause of the original freeze is unconfirmed.
- Browser tests used Chromium only.
- At small *n*, very few validation participants score each split, so part of the spread is noise and not leakage. The notebook says so.
- **Run All** can be ignored if it is clicked in the first few seconds of loading. Clicking again works.
