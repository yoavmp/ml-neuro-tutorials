# WP72 Report — Exercise 11: MDS compatibility across scikit-learn APIs (Colab + JupyterLite)

## Overall result: SUCCESS

Root cause confirmed by reading scikit-learn's own source/version history and
reproduced for real in a dedicated old-scikit-learn virtual environment. Fix
written once (`make_mds()`, hidden setup cell) and regenerated into every
distributed copy of Exercise 11. Deployed to `main`, built and published by
the repository's release workflow, and confirmed on the live site by fetching
the actual served notebook bytes. One real regression surfaced during
deployment (a stale Playwright test anchor, not a notebook bug) — found,
fixed, reverified locally against a real rebuilt browser build, and
redeployed successfully.

## WP identifier and objective

`WPs/WP72_EXERCISE_11_MDS_COLAB_COMPAT.md`. Objective: make Exercise 11's two
`MDS(...)` constructions work, unmodified by the student, on whichever
scikit-learn version the student's environment (Colab, JupyterLite, or local
Jupyter) provides — including future scikit-learn releases — without any
manual install/upgrade step, after a reported Colab failure:
`TypeError: MDS.__init__() got an unexpected keyword argument 'init'`.

## Root cause analysis

Read directly from the scikit-learn 1.9.0 source
(`sklearn/manifold/_mds.py`) and its own version-history docstrings, not
inferred from the error message alone:

- **Before scikit-learn 1.8:** `MDS.__init__` has `dissimilarity` (string,
  `"euclidean"`/`"precomputed"`) and `metric` (**bool**, selecting metric vs.
  non-metric MDS). There is **no `init` parameter at all** — passing `init=`
  is an unrecognized keyword and raises exactly the reported `TypeError`.
- **scikit-learn 1.8** renamed the old boolean `metric` to `metric_mds`,
  repurposed `metric` into the dissimilarity selector (replacing
  `dissimilarity`, now deprecated, removal scheduled for 1.10), and **added
  `init`** (`'random'`/`'classical_mds'`, default `'random'`) as a genuinely
  new constructor parameter.

Both of the notebook's existing `MDS(...)` call sites were written against
the post-1.8 API only (`metric="precomputed", init="random"` — added in
WP61R specifically to silence MDS `FutureWarning`s under JupyterLite's pinned
`scikit-learn==1.8.0`). That call unconditionally rejects on any environment
whose preinstalled scikit-learn predates 1.8 — evidently Colab's. This is a
real constructor-signature change between versions, not a bug in the
notebook's intended statistics: both the pre- and post-1.8 paths select
metric MDS over a precomputed dissimilarity matrix; only the keyword spelling
(and `init`'s existence) differs.

## Implementation

Added `make_mds()` to the hidden setup cell
(`scripts/generate_exercise_11_notebook.py`'s `SETUP_SOURCE_TEMPLATE` — the
single generator source of truth):

```python
def make_mds():
    if "init" in inspect.signature(MDS.__init__).parameters:
        return MDS(n_components=2, metric="precomputed", random_state=0, n_init=4, init="random")
    return MDS(n_components=2, dissimilarity="precomputed", random_state=0, n_init=4)
```

Detection is via `inspect.signature`, not a version-string comparison, so it
keeps working across future scikit-learn releases without another edit.
Both existing `MDS(...)` call sites now call `make_mds()`:

1. Section 3's illustrative embedding (`wp61-303-mds`): `mds = make_mds()`.
2. Section 5's "Correlation vs. Euclidean distance" activity
   (`wp61-506-widget`): `make_mds().fit_transform(rdm)` inside the
   `_DISTANCE_EMBEDDINGS` precompute.

Both call sites' now-redundant local `from sklearn.manifold import MDS [as
_MDS]` imports were removed (the setup cell imports `MDS` once, for
`make_mds()`). `n_components=2`, `random_state=0`, and `n_init=4` are
preserved exactly, unconditionally, in both branches.

**Audit for other version-dependent issues:** the generator imports from
scikit-learn in exactly two places — `MDS` (fixed) and
`sklearn.metrics.pairwise_distances` (stable signature, not version-
sensitive). No other compatibility fix was needed.

## Modified files

- `WPs/WP72_EXERCISE_11_MDS_COLAB_COMPAT.md` (new) — this WP's plan.
- `scripts/generate_exercise_11_notebook.py` — `make_mds()` added; both call
  sites updated; redundant imports removed.
- `book/lite/files/exercise_11.ipynb`, `book/lite/files/exercise_11_portable.ipynb`,
  `book/downloads/chapter_11/exercise_11_portable.ipynb`,
  `scripts/reference_notebooks/exercise_11_reference.ipynb` — regenerated via
  the generator's own `--write` (never hand-edited).
- `tests/test_exercise_11_lite_notebook.py` — updated
  `test_mds_warnings_fixed_via_explicit_parameters_not_suppression` for the
  new single-definition-site shape; its old blanket ban on
  `dissimilarity="precomputed"` is now intentionally false (that string is
  the correct pre-1.8 fallback, not a reintroduced warning).
- `tests/test_exercise_11_mds_compat.py` (new) — real-environment and
  clearly separate simulated coverage of `make_mds()`'s branch logic.
- `interactive/e2e-book/exercise-11-lite.spec.ts` — fixed after the first
  deploy attempt (see "Issue discovered during deployment" below).
- `book/chapters/chapter_11/exercise_11.ipynb` (the transition page) —
  **not modified**; confirmed via its own generator's `--check` that it
  carries no `MDS` code and needed no regeneration.

No change to `book/lite/overrides.json`, `requirements-lite.txt`, any other
exercise, or any build/deploy config.

## Compatibility testing matrix

| Test | Kind | Package versions | Result |
|---|---|---|---|
| Reproduce the exact reported `TypeError` against the **unmodified pre-fix** `MDS(metric="precomputed", ..., init="random")` call | **Real environment** | scikit-learn 1.7.2 (last pre-1.8 release), dedicated venv | `TypeError: MDS.__init__() got an unexpected keyword argument 'init'` — byte-for-byte match to the reported error |
| `make_mds()` constructs/fits correctly, pre-1.8 branch | **Real environment** | scikit-learn 1.7.2, same dedicated venv | Takes `dissimilarity="precomputed"` branch; `fit_transform` on a sample 8-point and a 4-point dissimilarity matrix succeeds; `stress_` matches the 1.9.0 result below exactly (`3.9615829004430605`) |
| `make_mds()` constructs/fits correctly, post-1.8 branch | **Real environment** | scikit-learn 1.9.0 (this repo's own `.venv`; JupyterLite is pinned to 1.8.0, same API era) | Takes `metric="precomputed", init="random"` branch; same `stress_` as above — confirms the MDS mathematics is unchanged across the branch, only the keyword spelling differs |
| `tests/test_exercise_11_mds_compat.py::RealInstalledSklearnAPI` (3 tests) | **Real environment**, no mocking | Run under both venvs above | 3/3 pass in each venv |
| `tests/test_exercise_11_mds_compat.py::SimulatedBothBranchesWithAStubMDS` (2 tests) | **Simulated** — a stub class stands in for `sklearn.manifold.MDS`, independent of whatever scikit-learn is actually installed | Run under both venvs above | 2/2 pass in each venv; exercises both branches deterministically regardless of host scikit-learn, but is never presented as evidence of real old-scikit-learn behavior — that evidence is the real-venv rows above |
| Full reference-notebook execution (both MDS sections, both widgets) | **Real environment**, in-process kernel-semantics execution (`tests/test_exercise_11_reference_execution.py`, 9 tests) | scikit-learn 1.9.0 and, separately, 1.7.2 | 9/9 pass in **both** venvs; identical `face_match_r = 0.247`, `animacy_match_r = 0.446`, no `FutureWarning` in either |
| `tests/test_exercise_11_lite_notebook.py` (46 tests, structural) | Offline, no kernel | — | 46/46 pass |
| `tests/test_exercise_11_transition_page.py` (9 tests) | Offline | — | 9/9 pass |
| Generator `--check` / `scripts/check_all_generators.py` | Offline | — | All 12 registered exercises' generators up to date; no staleness |
| **Real headless-Chromium Playwright run**, `exercise-11-lite.spec.ts` (4 tests), against a locally rebuilt combined `jupyter-book build` + `jupyter lite build` | **Real browser, real JupyterLite/Pyodide kernel** | JupyterLite's pinned `scikit-learn==1.8.0` | First local run (pre-fix spec) would have failed — see "Issue discovered" below; after fixing the spec's anchor, 4/4 pass, including the teacher-completed path re-running the Section 3 MDS cell live and confirming no warning |
| `launch-buttons.spec.ts` (13 tests) + Exercise 11 case of `warning-sweep.spec.ts` | Real browser | — | 13/13 and 1/1 pass; confirms no other e2e coverage depended on the old literal `MDS(...)` source text |
| **Live, authenticated Google Colab session** | **Not performed** | — | No authenticated browser/Colab access is available to this work package's tooling in this environment (see Limitations) |

The scikit-learn 1.7.2 venv is explicitly a stand-in for "whatever pre-1.8
scikit-learn Colab happened to have preinstalled when the bug was reported" —
real interpreter-level evidence that the old branch exists, is reachable, and
produces the same mathematics, but **not** a live Colab session. The
distinction above is deliberate per the WP's own acceptance criteria.

## Validation against acceptance criteria

- **Both scikit-learn API eras tested for real:** yes — real 1.7.2 and real
  1.9.0 venvs, both branches exercised, both reproduce the identical
  `stress_` value on identical input.
- **Both MDS sections exercised:** yes — Section 3's illustrative embedding
  and Section 5's correlation-vs-Euclidean-distance activity both run inside
  every full-notebook execution (Python and real-browser) listed above.
- **Full notebook executed with temporary solutions where necessary:** yes —
  `tests/test_exercise_11_reference_execution.py` executes the completed
  teacher/reference notebook end to end (both blanks filled); the real-
  browser `exercise-11-lite.spec.ts` teacher-completed-path test does the
  same inside an actual JupyterLite kernel.
- **Distributed student notebooks remain unsolved:** confirmed —
  `tests/test_exercise_11_lite_notebook.py`'s existing
  `test_your_code_here_tasks_exist`, `test_no_raise_not_implemented`, and
  `test_blanks_contain_no_executable_solution_even_commented` all still pass
  unchanged; no answer-key content was touched.
- **Intended mathematical behavior preserved:** confirmed — identical RDM,
  identical `face_match_r`/`animacy_match_r`, identical MDS `stress_` across
  both scikit-learn eras, `n_components=2`/`random_state=0`/`n_init=4`
  unconditional in both branches.
- **No unrelated changes:** confirmed — `git diff --stat` for this work
  touches only Exercise 11's generator/notebooks/tests and the one
  Exercise-11 Playwright spec; no edits to Exercises 1–10 or 12,
  `book/lite/overrides.json`, or `requirements-lite.txt`.
- **Real vs. simulated testing clearly distinguished:** yes — see the table
  above and each test class's own docstring
  (`RealInstalledSklearnAPI`/`SimulatedBothBranchesWithAStubMDS` in
  `tests/test_exercise_11_mds_compat.py`).

## Issue discovered during deployment, and its resolution

The **first** deploy run ([`51129761066`](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/51129761066))
selected the **full** CI gate (adding the new `tests/test_exercise_11_mds_compat.py`
file counts as an "unknown path" to `classify_release_change.py`, which
forces the full gate by design — the same mechanism WP71 hit when it
registered a new test file) and **failed** at "End-to-end test the combined
book + JupyterLite build (full gate)": 2 of 146 Playwright tests failed,
both in `interactive/e2e-book/exercise-11-lite.spec.ts`:

```
Error: cell containing "mds = MDS(n_components=2" never became visible while scrolling
```

This was **not a notebook regression** — every Python test, every other
Playwright test, and the real-kernel-semantics execution all passed in the
same run. The spec locates the Section 3 MDS cell by matching a literal
substring of its rendered source text, and that literal text
(`"mds = MDS(n_components=2"`) no longer exists once the cell reads `mds =
make_mds()`. Fixed by updating the spec's three anchors
(`interactive/e2e-book/exercise-11-lite.spec.ts`) to `"mds = make_mds()"`.
Verified locally before redeploying: ran `jupyter-book build book` (no-op;
confirmed the transition page's doctree was already current) and `jupyter
lite build --config book/lite/jupyter_lite_config.json --lite-dir book/lite
--output-dir book/_build/html/lite` to regenerate the served Lite files from
the fixed source, then a real headless-Chromium Playwright run against that
rebuilt output: `exercise-11-lite.spec.ts` 4/4 pass, `launch-buttons.spec.ts`
13/13 pass, and the Exercise 11 case of `warning-sweep.spec.ts` passes.

## Commit hashes

- `6ec3103` — WP72: add work package for Exercise 11 MDS Colab/JupyterLite compatibility (WP doc).
- `ad6cfe1` — WP72: Exercise 11 - make_mds() helper for cross-sklearn-API compatibility (implementation, regenerated notebooks, tests).
- `0a2e317` — Merge feature/wp72-exercise11-mds-colab-compat into main (WP72).
- `aff2fd5` — WP72 fix: update exercise-11-lite.spec.ts's MDS cell anchor for make_mds() (post-deploy-failure fix).

## Deployment workflow status

- **First run**: [`51129761066`](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/51129761066)
  — `classify` selected `GATE: full` (new, previously-unregistered test file).
  `build-and-deploy` **failed** after 1h43m41s at the combined book+Lite
  Playwright step (2/146 failed — see above); no deploy to `gh-pages`
  occurred for this run.
- **Second run**: [`51168763072`](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/51168763072)
  — `classify` again selected `GATE: full`. `build-and-deploy` **succeeded**
  in 1h33m55s: 481 Python unit tests passed (38 files), the standalone
  widget-app Playwright suite (299 tests) passed, `jupyter-book build` and
  the "fail on notebook execution errors" check passed, `jupyter lite build`
  succeeded, and the combined book+Lite Playwright suite passed **146/146**
  (every test, including both now-fixed `exercise-11-lite.spec.ts` cases).
- gh-pages marker commit `51a51f7240c3a6c4ffc2f1b14b17ee0e60e1c19f`
  (`deploy: aff2fd57fcd07c5f2adb133079c0376349aaabed`), confirmed via
  `git log origin/gh-pages -1`.

## Direct links to both deployed notebook versions

- **JupyterLite (interactive) student copy**:
  https://yoavmp.github.io/ml-neuro-tutorials/lite/notebooks/index.html?path=exercise_11.ipynb
  — underlying file
  https://yoavmp.github.io/ml-neuro-tutorials/lite/files/exercise_11.ipynb
- **Downloadable portable copy** (the transition page's own "Download" link
  target, same file JupyterLite serves for local-Jupyter/Colab use):
  https://yoavmp.github.io/ml-neuro-tutorials/lite/files/exercise_11_portable.ipynb
- **Raw-GitHub copy** (Colab's "Open in Colab" `.../blob/main/...` route and
  a stable fallback if the repo ever goes private):
  https://raw.githubusercontent.com/yoavmp/ml-neuro-tutorials/main/book/downloads/chapter_11/exercise_11_portable.ipynb
  — Colab launch URL: https://colab.research.google.com/github/yoavmp/ml-neuro-tutorials/blob/main/book/downloads/chapter_11/exercise_11_portable.ipynb
  (HTTP 200; opening and running it was not performed — see Limitations).
- **Book transition page**:
  https://yoavmp.github.io/ml-neuro-tutorials/chapters/chapter_11/exercise_11.html
  (HTTP 200; links the fixed portable notebook by its `lite/files/` path, as
  before — confirmed unchanged by this WP).

Note: `book/downloads/chapter_11/exercise_11_portable.ipynb` is **not**
served directly under the Pages site's own `/downloads/...` path (confirmed
404) — only via `raw.githubusercontent.com`, same as WP71's own precedent for
Exercise 10's portable copy. The Pages-served copy lives under `lite/files/`.

## Post-deployment verification

Fetched the live bytes directly (not from a local build) after the second
deploy:

```
$ curl -s https://yoavmp.github.io/ml-neuro-tutorials/lite/files/exercise_11.ipynb | grep -c make_mds
3
$ curl -s https://yoavmp.github.io/ml-neuro-tutorials/lite/files/exercise_11.ipynb | grep -c 'MDS(n_components=2, metric='
1
$ curl -s https://yoavmp.github.io/ml-neuro-tutorials/lite/files/exercise_11_portable.ipynb | grep -c make_mds
3
$ curl -s https://raw.githubusercontent.com/yoavmp/ml-neuro-tutorials/main/book/downloads/chapter_11/exercise_11_portable.ipynb | grep -c make_mds
3
```

All three distributed copies contain exactly 3 occurrences of `make_mds`
(its definition plus its two call sites) and exactly 1 occurrence of the
`metric="precomputed"` construction line (inside `make_mds()`'s own body,
the >=1.8 branch) — no leftover bare, duplicated `MDS(...)` call site
outside the helper. File sizes (50,883 bytes) match the locally regenerated
files exactly, ruling out a stale CDN/Pages cache serving pre-fix content.

## Remaining limitations or unresolved issues

- **No live, authenticated Google Colab session was exercised.** This
  work package's tooling has no authenticated browser/Colab access in this
  environment. The stand-in evidence is a real, dedicated
  `scikit-learn==1.7.2` virtual environment (the last pre-1.8 release) that
  (a) reproduces the exact reported `TypeError` against the unmodified
  pre-fix code, and (b) confirms `make_mds()` resolves it there, with
  mathematics identical to the post-1.8 branch. This is real interpreter-
  level evidence, not a simulation, but it is not proof of Colab's specific
  runtime (its exact preinstalled scikit-learn version, its own package
  resolution, or any Colab-specific UI behavior). A human with Colab access
  should do one confirming run of the live downloadable notebook before
  this is considered fully closed from the student's point of view — this
  mirrors WP44's own established "mark Colab acceptance unverified" fallback
  for exactly this situation.
- The full project-wide local Python/Playwright suites were not re-run in
  this environment beyond the Exercise-11-scoped tests and the two targeted
  Exercise-11 Playwright specs; the required release gate
  (`.github/workflows/deploy.yml`, full gate, 481 Python tests + 146
  Playwright tests) covered that on push, per this repo's own established
  convention (WP64, WP71) of not duplicating that gate locally.

## Final WP status: COMPLETE AND DEPLOYED

Fix implemented, tested (real old/new scikit-learn environments plus
clearly-labeled simulated coverage), committed, deployed, and verified live
on both distributed notebook copies. One deployment-time issue (a stale
Playwright test anchor, unrelated to the notebook's own correctness) was
found and fixed within this same work package. Open item: live Colab
confirmation by a human with Colab access, as noted above.
