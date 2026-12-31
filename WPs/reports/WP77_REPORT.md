# WP77 Report: Exercise 12, static graphs for preprocessing leakage

## Result

WP77 is live. The first three examples of [Exercise 12](https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_12.ipynb) now show static bar graphs, and a repaired cell in those sections finishes in under a second in the browser. The full CI run and all five live browser tests passed.

**Google Colab was not tested.** I ran both notebooks in a clean kernel with older libraries that stand in for Colab, and they worked. The three changed sections no longer use widgets for their graphs, so a frozen slider can't affect them there.

## What changed

- Sections 1.1.1, 1.1.2, and 1.1.3 each show one static bar graph: red for the incorrect pipeline and green for the correct one, at 20, 40, 60, 80, 100, 200, and 500 participants.
- Their sliders, split points, full-cohort comparison, gap readouts, and progress messages are gone.
- Every graph is titled "Precomputed reference results: mean of 100 random splits per bar". The graphs are the same before and after a repair, and the text says that they do not come from the student's code.
- Student code runs in one visible split of 80 participants and in up to four splits that check the repair (n = 80 twice, 20, and 200).
- The incorrect functions and the repairs themselves are unchanged. The lines below them are simpler: they score one split and call `compare_...`.
- The opening, the Section 1.1 text, and the PCA and feature selection questions now refer to the bars. They ask students to compare at the same sample size, and explain that leakage can lower or raise the MSE and that similar scores do not validate a pipeline.
- The other five examples are unchanged, including the Section 2 slider. Their graphs are pixel-identical to WP76, before and after the repairs.
- The template version is 5. The Exercise 12 page tells returning students how to get the new version.

WP76 had a tip in the Section 1.1 introduction for graphs that don't follow their slider (`start=200`). I removed it with those sliders. The option still works in Section 2, but the notebook no longer mentions it.

## Plotted values

Mean validation MSE in years², incorrect / correct pipeline. The graphs show one decimal.

| Participants | Scaler | PCA | Feature selection |
|---:|---:|---:|---:|
| 20 | 73.94 / 74.76 | 118.17 / 68.59 | 49.87 / 76.95 |
| 40 | 58.76 / 58.33 | 67.23 / 52.12 | 53.15 / 64.86 |
| 60 | 50.61 / 50.98 | 48.02 / 46.73 | 53.26 / 59.66 |
| 80 | 53.85 / 53.79 | 52.20 / 50.23 | 57.86 / 61.97 |
| 100 | 49.93 / 49.66 | 53.54 / 50.68 | 54.98 / 58.22 |
| 200 | 43.93 / 43.69 | 46.91 / 47.00 | 49.41 / 50.45 |
| 500 | 36.52 / 36.36 | 41.52 / 41.56 | 41.34 / 41.32 |

- All 42 means match the WP76 report. I recomputed all 4,200 split scores with the new code, and each equals its stored WP76 value (three decimals).
- The graph shows 76.9 for feature selection at n = 20, because the unrounded mean is 76.9497. Rounding the reported 76.95 again would give 77.0.
- The repository keeps every split's score in `scripts/exercise_12_reference_results.json`. The notebook contains only the means, and shrank from 129 to 93 KB.

## Execution time

| What | WP76 | WP77 |
|---|---:|---:|
| Section 1.1, solved notebook, local kernel | 11.8 s | 1.0 s |
| Section 1.1, untouched notebook, local kernel | 3.3 s | 0.9 s |
| Whole solved notebook, local kernel, including the download | 25.1 s | 13.7 s |
| Whole untouched notebook, local kernel, excluding the download | 16.2 s | 13.2 s |
| Repaired scaler cell in the browser | 3.6 s | 0.6 s |
| Repaired PCA cell in the browser | 22.5 s | 0.6 s |
| Repaired feature selection cell in the browser | 13.4 s | 0.7 s |
| Run All in the browser, untouched (two runs each) | 39.3, 42.4 s | 35.3, 37.9 s |

Run All improves less because most of its time goes to loading Python and fitting the models of Section 1.3.2, which did not change. The browser repair times come from the live site, and the Run All times from local copies of both versions.

## Checks

- Full CI on `b2342e1` ([run 52931749660](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52931749660)): 1,449 Python tests, 481 frontend unit tests, 299 widget browser tests, and 142 book browser tests passed.
- Live site, after deployment: the served student and portable notebooks are identical to the repository's, the Exercise 12 page shows the new text, and the five Exercise 12 browser tests pass. The three repaired graphs were also inspected there.
- The three graphs were inspected at full size and in the notebook: no clipped or overlapping labels. They are 1,050 px wide and shrink to fit a narrow screen. Copies are in `WPs/reports/wp77_screenshots/`.
- Clean kernels, starting in an empty folder with the public download: both notebooks run without errors with current libraries and with the older set. The solved notebook shows 8 verified repairs, and the untouched one shows 8 unrepaired.
- The tests also confirm that wrong repairs are still rejected, that other correct ways to write a repair pass, and that each repair cell fits at most five models.

## Deployment

- The first CI run ([52930284822](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/52930284822), merge `20bbbaf`) failed before deploying, so the live site stayed on WP76. One embedded mean was a rounding tie at four decimals, and Python 3.11 (CI) and 3.12 (local) summed it differently, so the notebook looked out of date.
- The fix, `b2342e1`, uses an exact sum and embeds the means with five decimals. The failure was reproduced on Python 3.11, and the generator check now passes on both versions. No displayed value changed.
- The second run passed in 1 h 29 min and deployed `b2342e1` on 2026-12-31.

## Solved copy

`~/Downloads/Exercise_12_ABIDE_Solved_WP77.ipynb` has all eight repairs filled in, all questions unanswered, and no saved outputs. In Colab, choose **File > Upload notebook** and then **Runtime > Run all**. It is not linked from the course site, but the public repository contains the same solutions in `scripts/reference_notebooks/`.
