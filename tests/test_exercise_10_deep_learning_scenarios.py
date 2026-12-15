"""Executes the Exercise 10 (Deep Learning) notebooks end to end in three
scenarios -- all assignments unfinished, partially completed, and fully
completed -- and asserts no cell raises an uncaught error in any of them
(WP71).

Root cause this guards against: two of this notebook's ILLUSTRATE/CHECK
cells (the dropout illustration, the parameter-count table, and the model-
definition check) read `X_train_t.shape` -- a tensor that only exists once
Section 2's YOUR CODE HERE blank is completed. Before WP71, an unfinished
or partially-completed run hit a raw, uncaught `AttributeError: 'ellipsis'
object has no attribute 'shape'` in the dropout illustration and parameter-
count cells (no guard at all), and a confusing version of the same message
in the model-check cell (caught by a try/except, but the except branch
never actually ran -- the error came from the try/except's own `else:`
clause, which Python does not protect). A second, subtler case: a
partially-completed notebook (tensors and the network class finished, but
the training-loop blank still unfinished) passed every name-existence
check -- `train_one_epoch`/`evaluate` are defined, just with an unfinished
body -- and only failed once actually *called*, inside the main training
cell and Section 5's comparison cell, neither of which had a safety net.

Modeled on tests/test_exercise_09_reference_execution.py: runs every code
cell's source in one shared namespace, in execution order -- the same
semantics a notebook kernel uses -- rather than nbclient/`jupyter execute`
(no real kernel needed, so this runs anywhere Python + the project's
dependencies do, including CI).

Network: yes (downloads the pinned ABIDE-II table the way the notebook
itself does) -- cached once per test run and served to every scenario via
a monkeypatched urllib.request.urlopen, so three executions only pay for
one real download. SHA-256 validation inside the notebook's own loader
still runs against the real, correctly pinned bytes.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_exercise_10_deep_learning_scenarios.py'
"""

from __future__ import annotations

import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

import nbformat

REPO_ROOT = Path(__file__).resolve().parents[1]
STUDENT_PATH = REPO_ROOT / "book" / "downloads" / "chapter_10" / "exercise_10_deep_learning_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_10_deep_learning_reference.ipynb"

try:
    import torch as _torch_probe  # noqa: F401

    _TORCH_AVAILABLE = True
except ImportError:
    _TORCH_AVAILABLE = False

# PyTorch is deliberately not in requirements.txt (Exercise 10 is Colab/
# local-Jupyter-only, installed by the notebook's own %pip cell there --
# see scripts/generate_exercise_10_deep_learning_notebook.py's module
# docstring). This test executes cell source directly (no kernel, no
# %pip), so it needs torch already importable in whatever environment
# runs it; skip cleanly rather than fail when it is not, so this test
# never blocks a CI environment that does not install it.
_SKIP_REASON = "PyTorch is not installed in this environment (not a project requirement -- see module docstring)"


def _src(cell) -> str:
    s = cell["source"]
    return "".join(s) if isinstance(s, list) else s


# wp58-103-install-torch's source has a `%pip install torch` IPython
# magic line in its except-ImportError branch -- valid in a real Colab/
# Jupyter kernel, not valid Python for exec(). This test environment is
# expected to already have torch importable (same requirement the rest of
# the notebook has); substitute the plain-Python equivalent for exactly
# this one cell rather than touching the magic line.
_TORCH_CELL_ID = "wp58-103-install-torch"
_TORCH_CELL_REPLACEMENT = (
    "import torch\n"
    "import torch.nn as nn\n"
    "torch.set_num_threads(1)\n"
    'print("PyTorch version:", torch.__version__)\n'
)


def _execute_notebook(nb) -> tuple[dict, list[tuple[int, str, str]], dict[str, str]]:
    """Runs every code cell's source in one shared namespace, in order.
    Returns (namespace, [(index, cell_id, 'ExcType: message'), ...],
    {cell_id: captured stdout text}) -- errors are collected, never
    swallowed, so a genuine bug still fails the test (via test_no_errors),
    it just doesn't stop the whole run partway through. Unlike a real
    notebook kernel, plain exec() sends print() straight to this process's
    real stdout rather than populating the cell's own `outputs` -- each
    cell's stdout is captured here explicitly so tests can assert on the
    friendly messages those cells print, the same way inspecting a real
    kernel's cell output would."""
    import contextlib
    import io

    import matplotlib

    matplotlib.use("Agg")  # headless: no display, no GUI event loop

    ns: dict = {}
    errors: list[tuple[int, str, str]] = []
    stdout_by_id: dict[str, str] = {}
    for i, cell in enumerate(nb.cells):
        if cell["cell_type"] != "code":
            continue
        source = _TORCH_CELL_REPLACEMENT if cell.get("id") == _TORCH_CELL_ID else _src(cell)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(source, f"cell_{i}_{cell.get('id')}", "exec"), ns)
        except Exception as exc:  # noqa: BLE001 -- collected, not swallowed
            errors.append((i, cell.get("id"), f"{type(exc).__name__}: {exc}"))
        finally:
            if cell.get("id"):
                stdout_by_id[cell["id"]] = buf.getvalue()
    return ns, errors, stdout_by_id


# Captured before any patching so _CachedDownload's own real download
# never recurses into _patched_urlopen (patch() replaces
# urllib.request.urlopen globally for the duration of its `with` block,
# which includes this module-level reference's *call site* if it were
# looked up fresh each time -- capturing the function object itself up
# front sidesteps that entirely).
_REAL_URLOPEN = urllib.request.urlopen


class _CachedDownload:
    """Downloads the pinned ABIDE-II table once per test *process*, then
    serves those exact bytes to every urllib.request.urlopen call made
    during these tests -- the notebook's own SHA-256 check still runs
    against the real, correctly pinned content, so this never masks a
    genuinely corrupt download; it only avoids paying for the ~10MB
    download three times in one test run."""

    _bytes: bytes | None = None

    @classmethod
    def get(cls) -> bytes:
        if cls._bytes is None:
            with _REAL_URLOPEN(
                "https://raw.githubusercontent.com/neurohackademy/nh2020-curriculum/"
                "e4eed3c4daa7f40b0ba931182a8c7e5e691dba6b/tu-machine-learning-yarkoni/data/abide2.tsv",
                timeout=180,
            ) as response:
                cls._bytes = response.read()
        return cls._bytes


def _patched_urlopen(url, timeout=180):
    class _Resp:
        def __enter__(self_inner):
            return self_inner

        def __exit__(self_inner, *exc):
            return False

        def read(self_inner):
            return _CachedDownload.get()

    return _Resp()


def _execute_with_cached_download(path: Path) -> tuple[dict, list[tuple[int, str, str]], dict[str, str]]:
    nb = nbformat.read(path, as_version=4)
    with patch("urllib.request.urlopen", side_effect=_patched_urlopen):
        return _execute_notebook(nb)


def fill_blank(nb, cell_id: str, reference_nb) -> None:
    ref_cell = next(c for c in reference_nb.cells if c["id"] == cell_id)
    for c in nb.cells:
        if c["id"] == cell_id:
            c["source"] = _src(ref_cell)
            return
    raise KeyError(cell_id)


@unittest.skipUnless(_TORCH_AVAILABLE, _SKIP_REASON)
class ReferenceNotebookFullyCompleted(unittest.TestCase):
    """Scenario 3: all assignments correctly completed (the solved
    instructor notebook, as distributed)."""

    @classmethod
    def setUpClass(cls):
        cls.ns, cls.errors, cls.stdout = _execute_with_cached_download(REFERENCE_PATH)

    def test_no_errors(self):
        self.assertEqual(self.errors, [])

    def test_model_actually_trained(self):
        self.assertIsNotNone(self.ns.get("model"))
        self.assertIsInstance(self.ns.get("best_epoch"), int)
        self.assertGreaterEqual(self.ns["best_epoch"], 0)

    def test_comparison_section_produced_all_three_architectures(self):
        results = self.ns.get("comparison_results")
        self.assertIsNotNone(results)
        self.assertEqual(set(results.keys()), {"small", "medium", "large"})

    def test_final_comparison_table_has_three_rows(self):
        table = self.ns.get("comparison_table")
        self.assertIsNotNone(table)
        self.assertEqual(len(table), 3)


@unittest.skipUnless(_TORCH_AVAILABLE, _SKIP_REASON)
class StudentNotebookAllUnfinished(unittest.TestCase):
    """Scenario 1: every YOUR CODE HERE assignment left exactly as
    distributed. Must complete with zero uncaught errors -- every
    dependent cell should print a friendly "not ready yet" message
    instead."""

    @classmethod
    def setUpClass(cls):
        nb = nbformat.read(STUDENT_PATH, as_version=4)
        cls.nb = nb
        with patch("urllib.request.urlopen", side_effect=_patched_urlopen):
            cls.ns, cls.errors, cls.stdout = _execute_notebook(nb)

    def test_no_errors(self):
        self.assertEqual(self.errors, [])

    def test_dropout_illustration_runs_independently_of_section_2(self):
        # No print of its own (it's a bare figure) -- test_no_errors above
        # is the real assertion; this just confirms it produced no
        # unexpected text either (e.g. a caught-but-printed exception).
        self.assertEqual(self.stdout.get("wp58-304d-dropout-figure", ""), "")

    def test_parameter_count_table_renders_independently_of_section_2(self):
        self.assertIn("94,337", self.stdout.get("wp58-306-paramcount-table", ""))

    def test_every_dependent_cell_prints_a_friendly_message_not_a_blank_output(self):
        expected_substrings = {
            "wp58-304-model-check": "placeholder",
            "wp58-404-loop-check": "Not ready yet",
            "wp58-406-train-run": "Not ready yet",
            "wp58-407-plot-curves": "Nothing to plot yet",
            "wp58-408-train-check": "Not finished yet",
            "wp58-506-run-comparison": "Not ready yet",
            "wp58-507-fig1": "Nothing to show yet",
            "wp58-511-table": "Nothing to show yet",
            "wp58-603-compare": "Not ready yet",
            "wp58-604-compare-plot": "Nothing to show yet",
        }
        for cell_id, substring in expected_substrings.items():
            text = self.stdout.get(cell_id, "")
            self.assertIn(substring, text, f"{cell_id}: expected {substring!r} in {text!r}")


@unittest.skipUnless(_TORCH_AVAILABLE, _SKIP_REASON)
class StudentNotebookPartiallyCompleted(unittest.TestCase):
    """Scenario 2: tensors and the network class finished, but the
    training-loop blank (Section 4) left unfinished -- the case that only
    surfaces once an "unfinished" function is actually called, not merely
    checked for existence."""

    @classmethod
    def setUpClass(cls):
        reference_nb = nbformat.read(REFERENCE_PATH, as_version=4)
        nb = nbformat.read(STUDENT_PATH, as_version=4)
        fill_blank(nb, "wp58-207-tensors-blank", reference_nb)
        fill_blank(nb, "wp58-303-model-blank", reference_nb)
        cls.nb = nb
        with patch("urllib.request.urlopen", side_effect=_patched_urlopen):
            cls.ns, cls.errors, cls.stdout = _execute_notebook(nb)

    def test_no_errors(self):
        self.assertEqual(self.errors, [])

    def test_model_check_now_passes(self):
        self.assertIn("Looks good", self.stdout.get("wp58-304-model-check", ""))

    def test_loop_check_reports_the_real_underlying_error_not_suppressed(self):
        text = self.stdout.get("wp58-404-loop-check", "")
        self.assertIn("Not quite", text)
        self.assertIn("ellipsis", text)

    def test_training_cell_reports_a_friendly_message_with_the_real_error_preserved(self):
        text = self.stdout.get("wp58-406-train-run", "")
        self.assertIn("Training did not complete", text)
        self.assertIn("AttributeError", text)  # the real error, not suppressed

    def test_downstream_cells_degrade_gracefully(self):
        for cell_id, substring in [
            ("wp58-407-plot-curves", "Nothing to plot yet"),
            ("wp58-603-compare", "Not ready yet"),
        ]:
            self.assertIn(substring, self.stdout.get(cell_id, ""))


if __name__ == "__main__":
    unittest.main()
