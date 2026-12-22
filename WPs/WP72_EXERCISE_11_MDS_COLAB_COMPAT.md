# WP72 — Exercise 11: MDS compatibility across scikit-learn APIs (Colab + JupyterLite)

## Status and scope

Fixes a reported Colab failure in the live, migrated Exercise 11
("Embeddings and Representational Similarity Analysis") notebook:

```
TypeError: MDS.__init__() got an unexpected keyword argument 'init'
```

JupyterLite (this build's pinned pyodide `scikit-learn==1.8.0` wheel, per
WP64's own live confirmation) runs the notebook's existing
`MDS(n_components=2, metric="precomputed", random_state=0, n_init=4,
init="random")` calls (added by WP61R item 9, specifically to fix MDS
`FutureWarning`s) without error. Google Colab's preinstalled scikit-learn
is evidently older than 1.8 and has no `init` constructor parameter at
all, so the identical call raises a `TypeError` there. The goal is one
`MDS` construction path that works, unmodified by the student, on
whichever scikit-learn version the student's environment (Colab,
JupyterLite, or local Jupyter) happens to provide — including future
scikit-learn releases — without requiring any manual install/upgrade
step.

Built directly on `main` (on top of WP69–WP71, already deployed).

## Root cause

Read directly from the installed scikit-learn 1.9.0 source
(`sklearn/manifold/_mds.py`) and its own version-history docstrings,
not inferred from the error message alone:

- **Before scikit-learn 1.8:** `MDS.__init__` has `dissimilarity` (string,
  `"euclidean"`/`"precomputed"`) and `metric` (**bool** — `True`/`False`,
  selecting metric vs. non-metric MDS). There is **no `init` parameter at
  all** — passing `init=` to `MDS(...)` is an unrecognized keyword and
  raises exactly the reported `TypeError`.
- **scikit-learn 1.8 renamed** the old boolean `metric` to `metric_mds`,
  repurposed `metric` into the *dissimilarity* selector (string,
  replacing `dissimilarity`, which became deprecated and is slated for
  removal in 1.10), and **added `init`** (`'random'`/`'classical_mds'`,
  default `'random'`) as a genuinely new constructor parameter.

Both of the notebook's two `MDS(...)` call sites were written against
the post-1.8 API only (`metric="precomputed", init="random"`), which is
what JupyterLite's pinned `scikit-learn==1.8.0` wheel accepts, but is
rejected outright by any Colab session whose preinstalled scikit-learn
predates 1.8. This is a real, version-dependent constructor signature
change, not a bug in the notebook's intended statistics: both the old
`dissimilarity="precomputed"` and new `metric="precomputed"` paths select
the same metric MDS over a precomputed dissimilarity matrix; only the
keyword spelling (and the availability of explicit `init` control)
differs.

## Fix

Add one small, version-detecting helper, `make_mds()`, to the hidden
setup cell (`scripts/generate_exercise_11_notebook.py`'s
`SETUP_SOURCE_TEMPLATE` — the single generator source of truth for every
distributed copy of this notebook; never hand-edit a generated `.ipynb`):

```python
import inspect
from sklearn.manifold import MDS


def make_mds():
    """2-D metric MDS over a precomputed dissimilarity matrix, built for
    whichever scikit-learn constructor API is installed (Colab and
    JupyterLite can run different scikit-learn versions, and the
    constructor signature changed in 1.8). Detected via
    inspect.signature rather than a version-string comparison, so this
    keeps working across future scikit-learn releases too.
    """
    if "init" in inspect.signature(MDS.__init__).parameters:
        # scikit-learn >= 1.8.
        return MDS(n_components=2, metric="precomputed", random_state=0, n_init=4, init="random")
    # scikit-learn < 1.8: no `init` parameter exists; `metric` meant
    # metric-vs-non-metric MDS (default True is what we want) and the
    # dissimilarity selector was spelled `dissimilarity`, not `metric`.
    return MDS(n_components=2, dissimilarity="precomputed", random_state=0, n_init=4)
```

Replace both existing `MDS(...)` instantiations with calls to this one
helper:

1. Section 3's illustrative embedding (`wp61-303-mds`):
   `mds = MDS(n_components=2, metric="precomputed", random_state=0, n_init=4, init="random")`
   → `mds = make_mds()`.
2. Section 5's "Correlation vs. Euclidean distance" interactive activity
   (`wp61-506-widget`), inside the `_DISTANCE_EMBEDDINGS` dict
   comprehension that precomputes both variants' embeddings up front:
   `_MDS(n_components=2, metric="precomputed", random_state=0, n_init=4, init="random").fit_transform(rdm)`
   → `make_mds().fit_transform(rdm)`.

Both call sites' now-redundant local `from sklearn.manifold import MDS
[as _MDS]` imports are removed (the setup cell already imports `MDS` once,
for `make_mds()` to use). `n_components=2`, `random_state=0`, and
`n_init=4` are preserved exactly, unconditionally, in both API branches,
as required. No change to `pairwise_distances`, the RDM construction, the
category-hypothesis correlations, or any other numeric or statistical
content.

### Audit for other version-dependent compatibility issues

`scripts/generate_exercise_11_notebook.py` imports from scikit-learn in
exactly two places: `sklearn.manifold.MDS` (fixed above) and
`sklearn.metrics.pairwise_distances` (stable signature since well before
scikit-learn 1.0; not version-sensitive). No other scikit-learn, numpy,
pandas, or matplotlib call in this notebook uses a parameter known to have
changed name, type, or default across supported versions. No further
compatibility fix is needed elsewhere in this notebook.

## Distributed copies to regenerate

Per `scripts/generate_exercise_11_notebook.py`'s own path constants — the
single generator producing every copy, run with `--write`:

- `book/lite/files/exercise_11.ipynb` — the interactive JupyterLite
  student notebook.
- `book/downloads/chapter_11/exercise_11_portable.ipynb` — the
  downloadable `.ipynb` linked from the course website (and from Colab's
  "Open in Colab" `github.com/.../blob/main/...` route).
- `book/lite/files/exercise_11_portable.ipynb` — the same portable copy,
  served alongside the Lite files (the transition page's own "Download"
  link target).
- `scripts/reference_notebooks/exercise_11_reference.ipynb` — the
  teacher-only completed copy used for execution testing (never
  distributed to students).

`book/chapters/chapter_11/exercise_11.ipynb` (the rendered book page) is a
short transition page generated by
`scripts/generate_exercise_11_transition_page.py` that only links to the
Lite and download routes above — it carries no `MDS` code and needs no
regeneration for this fix, but its own `--check` is still run to confirm
that remains true.

## Validation and acceptance criteria

- **Both scikit-learn API eras**, tested for real:
  - *Actual environment test, new API:* this repo's own `.venv`
    (scikit-learn 1.9.0, same post-1.8 constructor shape as JupyterLite's
    pinned 1.8.0) — `make_mds()` takes the `metric=`/`init=` branch.
  - *Actual environment test, old API:* a separate, freshly built virtual
    environment with `scikit-learn==1.7.2` installed (the last pre-1.8
    release) — confirms the **unmodified pre-fix code** reproduces the
    exact reported `TypeError`, then confirms `make_mds()` takes the
    `dissimilarity=` branch and succeeds.
  - This is **real interpreter-level environment testing** (two actually
    different installed scikit-learn versions, real constructor calls,
    real exceptions), not a simulation. It is explicitly **not** a live
    Google Colab session — no authenticated browser/Colab access is
    available to this work package's tooling. A **separate, clearly
    labeled simulated check** (monkeypatching `inspect.signature` to fake
    an `init`-less constructor against whatever scikit-learn is actually
    installed) is added only as a fast, dependency-free unit test for
    ordinary CI runs, and is never presented as proof of real old-version
    behavior — that proof comes from the dedicated old-sklearn venv above.
- Both MDS sections exercised: the Section 3 illustrative embedding and
  the Section 5 interactive correlation-vs-Euclidean-distance activity
  (dropdown-driven, both precomputed embeddings).
- Full notebook executed end to end (reference/teacher-completed copy, via
  the existing in-process `tests/test_exercise_11_reference_execution.py`
  kernel-semantics runner) under both the new-API venv and the old-API
  venv.
- Distributed student notebooks (`book/lite/files/exercise_11.ipynb`,
  both portable copies) remain unsolved: no `YOUR CODE HERE` blank is
  filled in, no answer key leaks.
- Mathematical behavior preserved: same RDM, same category-pattern
  correlations, same metric MDS over the same precomputed dissimilarity
  matrix, `n_components=2`/`random_state=0`/`n_init=4` identical in both
  branches — only the constructor keyword spelling differs by version.
- No unrelated changes: no edits to Exercises 1–10 or 12, no edits to
  `book/lite/overrides.json` or `requirements-lite.txt` (this is a
  notebook-code fix, not a platform/package-pinning change), no content,
  wording, formatting, or cell-metadata changes beyond the `MDS`
  construction and its now-redundant imports.

## Tests

- Update `tests/test_exercise_11_lite_notebook.py`'s
  `test_mds_warnings_fixed_via_explicit_parameters_not_suppression` (its
  old assertion that `dissimilarity="precomputed"` never appears is now
  intentionally false — that string is the correct, intended pre-1.8
  fallback branch, not a reintroduced warning source) and add coverage
  that `make_mds` is defined once in the hidden setup cell and called
  (not re-instantiated) at both call sites.
- Add a new focused test module exercising `make_mds()`'s branch logic
  directly (both the real-signature path, for whatever scikit-learn is
  actually installed, and the monkeypatched simulated path described
  above), clearly distinguishing the two in its own docstring/naming.
- Run existing `tests/test_exercise_11_lite_notebook.py`,
  `tests/test_exercise_11_reference_execution.py`,
  `tests/test_exercise_11_transition_page.py`, and the generator's own
  `--check`, plus `scripts/check_all_generators.py` for the
  cross-exercise staleness gate WP70 built. Do not run or wait on the
  full project-wide suite here beyond one final confirmation pass before
  pushing — the required release gate (`.github/workflows/deploy.yml`)
  covers that on push.

## Commit, deployment, and verification

Commit the WP doc and the implementation with descriptive messages, push
to `main` (directly, or via a short-lived feature branch merged with
`--no-ff`, matching WP71's pattern), and let `.github/workflows/deploy.yml`
build and publish. Monitor the run to completion. After deploy, fetch the
live downloadable notebook and the live JupyterLite template directly
(not from a local build) and confirm both contain `make_mds()` and no
longer contain either hard-coded `MDS(...)` call — guarding against a
stale CDN/Pages cache by checking the served content's actual bytes, not
just the workflow's own success status.

## Required report

Write `WPs/reports/WP72_REPORT.md` (and an `_EXACT_CHANGELOG.md` if the
diff is large enough to warrant one) with: the root-cause analysis above
confirmed against the actual installed source; the exact fix diff; the
full compatibility test matrix (package versions actually used, which
tests are real-environment vs. simulated, stated explicitly); focused and
full-suite results; commit hashes; the deploy workflow run link and
outcome; direct links to both live notebook copies with confirmation of
their served content; any further compatibility issues found during the
audit (expected: none beyond the two fixed call sites); and remaining
limitations — explicitly including that no live, authenticated Google
Colab session was exercised, and what independent evidence stands in for
it.
