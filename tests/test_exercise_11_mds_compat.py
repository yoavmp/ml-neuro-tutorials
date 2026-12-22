"""Focused tests for Exercise 11's make_mds() cross-scikit-learn-version
compatibility helper (WP72 -- fixes a reported Colab
``TypeError: MDS.__init__() got an unexpected keyword argument 'init'``,
caused by scikit-learn < 1.8 lacking the ``init`` constructor parameter
that scikit-learn >= 1.8 both added and requires for the notebook's
explicit ``init="random"``).

Exercises the function exec'd straight out of
scripts/generate_exercise_11_notebook.py's SETUP_SOURCE_TEMPLATE (the
single generator source of truth), never a hand-copied reimplementation
that could silently drift from it.

Two distinct kinds of coverage, clearly separated by class:

- ``RealInstalledSklearnAPI``: real constructor/fit calls against
  whatever scikit-learn is actually installed in the interpreter running
  this test -- no mocking or stubbing anywhere. This alone only proves
  *one* era's branch for a given interpreter (this repo's own .venv is
  scikit-learn >= 1.8). The *other* era was separately proven for real,
  not simulated, in a dedicated scikit-learn==1.7.2 virtual environment
  -- see WPs/reports/WP72_REPORT.md for that evidence and its exact
  reproduction of the originally reported TypeError.
- ``SimulatedBothBranchesWithAStubMDS``: SIMULATED. Substitutes a stub
  class in place of ``sklearn.manifold.MDS`` (one shaped like the
  pre-1.8 constructor, one like the post-1.8 constructor) so both of
  make_mds()'s branches are exercised deterministically in a single
  ordinary CI run, regardless of whatever scikit-learn happens to be
  installed. This is a simulation of the *branch-selection logic only*
  and is never presented as evidence that a real old scikit-learn
  install behaves this way -- that evidence is the dedicated venv above.

Run:
    python3 -m unittest discover -s tests -p 'test_exercise_11_mds_compat.py'
"""

from __future__ import annotations

import ast
import asyncio
import inspect
import sys
import unittest
from pathlib import Path

import numpy as np

_TOP_LEVEL_AWAIT = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import generate_exercise_11_notebook as gen  # noqa: E402

_SAMPLE_DISSIMILARITY = np.array([
    [0.0, 1.0, 2.0, 3.0],
    [1.0, 0.0, 1.5, 2.5],
    [2.0, 1.5, 0.0, 1.0],
    [3.0, 2.5, 1.0, 0.0],
])


def _setup_cell_source() -> str:
    return gen.SETUP_SOURCE_TEMPLATE.replace("{categories_literal}", "[]")


def _load_real_make_mds():
    """exec the real generated setup-cell source (imports the real
    sklearn.manifold.MDS) and return its make_mds function. The source
    contains a top-level `await` under an `if sys.platform ==
    "emscripten":` guard (never true in this test's own interpreter), so
    it is compiled/run the same way
    tests/test_exercise_11_reference_execution.py runs every notebook
    cell: with PyCF_ALLOW_TOP_LEVEL_AWAIT, via asyncio.run."""
    ns: dict = {}
    code = compile(_setup_cell_source(), "setup_cell", "exec", flags=_TOP_LEVEL_AWAIT)
    result = eval(code, ns)
    if inspect.iscoroutine(result):
        asyncio.run(result)
    return ns["make_mds"]


def _load_make_mds_with_stub_mds(stub_cls):
    """exec only the make_mds()-defining snippet of the setup-cell source,
    with sklearn.manifold.MDS replaced by a stub class -- isolates
    make_mds()'s own branch-selection logic from whatever scikit-learn is
    actually installed."""
    source = _setup_cell_source()
    start = source.index("def make_mds():")
    end = source.index("\n\n_HAXBY_RSA_FALLBACK_URL")
    ns: dict = {"MDS": stub_cls, "inspect": inspect}
    exec(compile(source[start:end], "make_mds_snippet", "exec"), ns)
    return ns["make_mds"]


class RealInstalledSklearnAPI(unittest.TestCase):
    """Real constructor/fit calls against whatever scikit-learn is
    actually installed -- not a simulation."""

    def test_make_mds_constructs_and_fits_without_error(self):
        make_mds = _load_real_make_mds()
        mds = make_mds()
        coords = mds.fit_transform(_SAMPLE_DISSIMILARITY)
        self.assertEqual(coords.shape, (4, 2))
        self.assertTrue(np.all(np.isfinite(coords)))

    def test_make_mds_preserves_n_components_random_state_n_init(self):
        make_mds = _load_real_make_mds()
        mds = make_mds()
        self.assertEqual(mds.n_components, 2)
        self.assertEqual(mds.random_state, 0)
        self.assertEqual(mds.n_init, 4)

    def test_branch_taken_matches_the_actually_installed_signature(self):
        from sklearn.manifold import MDS

        make_mds = _load_real_make_mds()
        mds = make_mds()
        has_init = "init" in inspect.signature(MDS.__init__).parameters
        params = mds.get_params()
        if has_init:
            self.assertEqual(params["metric"], "precomputed")
            self.assertEqual(params["init"], "random")
        else:
            self.assertEqual(params["dissimilarity"], "precomputed")
            self.assertNotIn("init", params)


class SimulatedBothBranchesWithAStubMDS(unittest.TestCase):
    """SIMULATED: a stub MDS class stands in for sklearn.manifold.MDS so
    both of make_mds()'s branches run deterministically in one CI pass,
    independent of the actually installed scikit-learn version. Not
    evidence about real old-scikit-learn behavior -- see
    WPs/reports/WP72_REPORT.md for that."""

    class _StubMDSPost18:
        """Shaped like scikit-learn >= 1.8's MDS.__init__."""

        def __init__(self, n_components=2, metric="euclidean", random_state=None, n_init=1, init="warn"):
            self.kwargs = dict(
                n_components=n_components, metric=metric,
                random_state=random_state, n_init=n_init, init=init,
            )

    class _StubMDSPre18:
        """Shaped like scikit-learn < 1.8's MDS.__init__: no `init` kwarg."""

        def __init__(self, n_components=2, dissimilarity="euclidean", random_state=None, n_init=1):
            self.kwargs = dict(
                n_components=n_components, dissimilarity=dissimilarity,
                random_state=random_state, n_init=n_init,
            )

    def test_simulated_post_1_8_signature_takes_metric_init_branch(self):
        make_mds = _load_make_mds_with_stub_mds(self._StubMDSPost18)
        mds = make_mds()
        self.assertEqual(mds.kwargs["metric"], "precomputed")
        self.assertEqual(mds.kwargs["init"], "random")
        self.assertEqual(mds.kwargs["n_components"], 2)
        self.assertEqual(mds.kwargs["random_state"], 0)
        self.assertEqual(mds.kwargs["n_init"], 4)

    def test_simulated_pre_1_8_signature_takes_dissimilarity_branch(self):
        make_mds = _load_make_mds_with_stub_mds(self._StubMDSPre18)
        mds = make_mds()
        self.assertEqual(mds.kwargs["dissimilarity"], "precomputed")
        self.assertNotIn("init", mds.kwargs)
        self.assertEqual(mds.kwargs["n_components"], 2)
        self.assertEqual(mds.kwargs["random_state"], 0)
        self.assertEqual(mds.kwargs["n_init"], 4)


if __name__ == "__main__":
    unittest.main()
