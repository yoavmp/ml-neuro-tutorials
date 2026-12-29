"""Executes Exercise 12 (student and repaired) on the course ABIDE data.

Each notebook runs in one shared namespace, cell by cell, like a kernel.
(nbclient hangs on ipywidgets.Output with no frontend; see WP41/WP44.)
No test requires a mistake to look better than its repair: weak and reversed
effects are part of the lesson. Repairs are judged by rows, columns, and logic.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_exercise_12_reference_execution.py'
"""

from __future__ import annotations

import ast
import asyncio
import contextlib
import inspect
import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

import nbformat
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_12_reference.ipynb"
STUDENT_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_12.ipynb"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

NAMES = ["scaler", "pca", "selection", "target_column", "target_pca", "tree", "alpha", "winning_cv", "scaling"]
CONTROLLED = {"scaler": 5, "pca": 5, "selection": 6, "scaling": 5}  # number of slider settings


def run(source: str, ns: dict, name: str = "cell") -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = eval(compile(source, name, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), ns)
        if inspect.iscoroutine(result):
            asyncio.run(result)
    return out.getvalue()


class Executed:
    def __init__(self, path: Path):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        self.figures: dict[str, list] = {}
        current = [""]
        plt.show = lambda *a, **k: self.figures.setdefault(current[0], []).append(_describe(plt.gcf()))
        self.ns: dict = {}
        self.output: dict[str, str] = {}
        self.editable: dict[str, str] = {}
        self.source = {c["id"]: c["source"] for c in nbformat.read(path, as_version=4).cells if c["cell_type"] == "code"}
        old = os.getcwd()
        os.chdir(REPO_ROOT / "book" / "lite" / "files")
        try:
            for cell_id, source in self.source.items():
                current[0] = cell_id
                self.output[cell_id] = run(source, self.ns, cell_id)
                for n in NAMES:
                    if f"\nyour_{n} = freeze(" in source:
                        self.editable[n] = source
        finally:
            os.chdir(old)

    def state(self, name: str, ns: dict | None = None) -> str:
        """The state that the comparison itself reports for the student's results."""
        ns = ns or self.ns
        seen = []
        # Functions look names up where they were defined, also when ``ns`` is a copy.
        defined_in = ns[f"compare_{name}"].__globals__
        with mock.patch.dict(defined_in, {"_status": lambda state, message: seen.append(state)}):
            run(f"compare_{name}(mistake_{name}, your_{name})", ns)
        return seen[0]


def _describe(fig) -> dict:
    ax = fig.axes[0]
    legend = ax.get_legend()
    return {
        "axes": len(fig.axes),
        "labels": (ax.get_xlabel(), ax.get_ylabel()),
        "legend": [t.get_text() for t in legend.get_texts()] if legend else [],
        "equal": ax.get_aspect() == 1.0 and ax.get_xlim() == ax.get_ylim(),
    }


STUDENT = REFERENCE = None


def setUpModule():
    global STUDENT, REFERENCE
    STUDENT, REFERENCE = Executed(STUDENT_PATH), Executed(REFERENCE_PATH)


def _mse(truth, predicted):
    return float(np.mean((np.asarray(truth) - np.asarray(predicted)) ** 2))


class Repairs(unittest.TestCase):
    def test_all_nine_found(self):
        self.assertEqual(list(STUDENT.editable), NAMES)

    def test_unchanged_starters_repeat_the_mistake(self):
        for n in NAMES:
            with self.subTest(n):
                self.assertEqual(STUDENT.state(n), "mistake")

    def test_reference_repairs_verify(self):
        for n in NAMES:
            with self.subTest(n):
                self.assertEqual(REFERENCE.state(n), "verified")

    def test_repair_and_undo_in_the_student_kernel_without_touching_the_mistake(self):
        ns = dict(STUDENT.ns)
        for n in reversed(NAMES):
            with self.subTest(n):
                frozen = ns[f"mistake_{n}"]
                before = repr(frozen)
                run(REFERENCE.editable[n], ns)
                run(REFERENCE.editable[n], ns)
                self.assertEqual(STUDENT.state(n, ns), "verified")
                self.assertIs(ns[f"mistake_{n}"], frozen)
                self.assertEqual(repr(frozen), before)
                run(STUDENT.editable[n], ns)
                self.assertEqual(STUDENT.state(n, ns), "mistake")

    def test_plausible_but_wrong_repairs_do_not_verify(self):
        wrong = {
            "scaler": ("np.vstack([X_train, X_validation])", "X_validation"),
            "pca": ("pca.fit_transform(X_train_val)", "pca.fit(X_validation).transform(X_train_val)"),
            "selection": ("X_train_val.corrwith(y_train_val)", "X_validation.corrwith(y_validation)"),
            "target_column": ('cortical_columns + ["AGE_AT_SCAN"]', "cortical_columns[:100]"),
            "target_pca": ('cortical_subset + ["AGE_AT_SCAN"]', "cortical_columns"),
            "tree": ("int(np.argmin(training_mse))", "4"),
            "alpha": ("deciding_rows = test", "deciding_rows = audit"),
            "winning_cv": ('min(search["cv_mse"])', 'np.mean(search["cv_mse"])'),
            "scaling": ("make_pipeline(model)", "make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=50))"),
        }
        self.assertEqual(set(wrong), set(NAMES))
        for n, (old, new) in wrong.items():
            self.assertIn(old, STUDENT.editable[n])
            ns = dict(STUDENT.ns)
            run(STUDENT.editable[n].replace(old, new), ns)
            with self.subTest(n):
                self.assertEqual(STUDENT.state(n, ns), "changed")


class DataAndRows(unittest.TestCase):
    def test_table(self):
        ns = STUDENT.ns
        self.assertEqual(ns["X"].shape, (1004, 360))
        self.assertTrue(all(c.startswith("fsCT_") for c in ns["cortical_columns"]))
        self.assertFalse(np.isnan(ns["X"]).any() or np.isnan(ns["y"]).any())
        self.assertEqual((len(ns["scale_train"]), len(ns["scale_validation"])), (681, 227))
        self.assertEqual(set(ns["abide"]["SEX"]), {1, 2})

    def test_public_source_gives_the_same_table(self):
        """Colab has no local data files; the raw source has another column order."""
        import pandas as pd

        ns = STUDENT.ns
        course = ns["abide"]
        raw = course[ns["cortical_columns"][::-1]].copy()
        raw.insert(0, "subject", np.arange(len(raw)) + 1000)
        raw.insert(1, "age", course["AGE_AT_SCAN"] + 1e-9)
        raw.insert(2, "sex", course["SEX"].astype(float))
        people = pd.DataFrame({"SUB_ID ": raw["subject"], "FIQ": course["FIQ"].fillna(-9999)}).sample(frac=1, random_state=0)
        with mock.patch.object(pd, "read_csv", side_effect=lambda url, **k: raw if url.endswith("abide2.tsv") else people):
            old = os.getcwd()
            os.chdir(REPO_ROOT / "tests")
            try:
                loaded = ns["load_abide_table"]()
            finally:
                os.chdir(old)
        pd.testing.assert_frame_equal(loaded, course)

    def test_splits_never_share_participants(self):
        ns = STUDENT.ns
        partitions = [p for s in ns["splits_by_size"].values() for p in s] + ns["ridge_partitions"]
        partitions += [(ns["train_rows"], ns["validation_rows"]), (ns["tree_train_rows"], ns["tree_validation_rows"], ns["tree_test_rows"])]
        for partition in partitions:
            rows = np.concatenate(partition)
            self.assertEqual(len(rows), len(set(rows)))
        self.assertEqual({k: (len(v), len(v[0][0]), len(v[0][1])) for k, v in ns["splits_by_size"].items()}, {k: (100, k, k // 4) for k in (20, 50, 100, 200, 500)})
        self.assertEqual([len(r) for r in ns["ridge_partitions"][0]], [200, 100, 100, 604])

    def test_pca_rows_stay_aligned(self):
        ns = REFERENCE.ns
        for which, fitted_on in (("mistake_pca", 1004), ("your_pca", 753)):
            pca, model, predicted = ns[which][10]
            self.assertEqual(pca.n_samples_, fitted_on)
            np.testing.assert_allclose(predicted, model.predict(pca.transform(ns["X_validation"])), atol=1e-8)
            self.assertLess(_mse(ns["y_validation"], predicted), 0.5 * np.var(ns["y_validation"]))

    def test_selecting_everything_makes_both_versions_identical(self):
        ns = REFERENCE.ns
        np.testing.assert_array_equal(ns["mistake_selection"][100][-1], ns["your_selection"][100][-1])
        self.assertEqual([len(ns["your_selection"][k][1]) for k in (1, 5, 10, 20, 50, 100)], [4, 18, 36, 72, 180, 360])

    def test_audit_rows_never_affect_a_choice(self):
        ns = dict(REFERENCE.ns)
        audit = ns["ridge_partitions"][0][3]
        ns["y"] = ns["y"].copy()
        ns["y"][audit] += 1000
        ns["ridge_partitions"], ns["fitted_ridge_models"] = ns["ridge_partitions"][:1], ns["fitted_ridge_models"][:1]
        for source, original in ((REFERENCE.editable["alpha"], "your_alpha"), (STUDENT.editable["alpha"], "mistake_alpha")):
            run(source.split("\ncompare_")[0], ns)
            self.assertEqual(ns["your_alpha"]["chosen"][0], REFERENCE.ns[original]["chosen"][0])

    def test_linear_regression_and_trees_ignore_units(self):
        ns = REFERENCE.ns
        for count in ns["cortical_counts"]:
            raw, scaled = ns["mistake_scaling"][count], ns["your_scaling"][count]
            self.assertAlmostEqual(raw["Linear regression"][1], scaled["Linear regression"][1], places=5)
            self.assertLess(abs(raw["Decision tree"][1] / scaled["Decision tree"][1] - 1), 0.1)
            self.assertNotAlmostEqual(raw["KNN"][1], scaled["KNN"][1], places=1)


class Graphs(unittest.TestCase):
    def test_one_labeled_graph_per_example(self):
        for nb, label in ((STUDENT, "correct reference"), (REFERENCE, "your repaired code")):
            shown = {k: v for k, v in nb.figures.items()}
            self.assertEqual(len(shown), 9)
            for cell_id, figures in shown.items():
                with self.subTest(cell_id):
                    self.assertTrue(cell_id.endswith("-repair"))
                    self.assertEqual((len(figures), figures[0]["axes"]), (1, 1))
                    text = " ".join([*figures[0]["labels"], *figures[0]["legend"]]).lower()
                    self.assertIn("years", text)
                    if "-132-" not in cell_id:  # its groups are named on the x axis
                        self.assertIn(label, text)
                    if not cell_id.startswith(("wp75-132", "wp75-200")):
                        self.assertTrue(figures[0]["equal"])

    def test_every_slider_setting_redraws_one_graph(self):
        import matplotlib.pyplot as plt

        # CI runs every test module in one process, so other exercises may have left figures open.
        already_open = plt.get_fignums()
        for nb in (STUDENT, REFERENCE):
            for n, n_settings in CONTROLLED.items():
                drawn, captured = [], []
                with mock.patch.dict(nb.ns, {"_with_control": lambda label, options, value, draw: captured.append((options, value, draw))}):
                    run(f"compare_{n}(mistake_{n}, your_{n})", nb.ns)
                options, value, draw = captured[0]
                self.assertEqual(len(options), n_settings)
                self.assertIn(value, options)
                with mock.patch.object(plt, "show", lambda *a, **k: drawn.append(1)), contextlib.redirect_stdout(io.StringIO()):
                    for option in options:
                        draw(option)
                self.assertEqual(len(drawn), n_settings, n)
        self.assertEqual(plt.get_fignums(), already_open)


class StoredReference(unittest.TestCase):
    def test_stored_results_match_the_repaired_code(self):
        import generate_exercise_12_reference_results as results
        import json

        stored = json.loads((REPO_ROOT / "scripts" / "exercise_12_reference_results.json").read_text())
        for key, value in results.fingerprint().items():
            self.assertEqual(stored[key], value, key)
        ns = REFERENCE.ns
        correct = {
            "scaler": {str(k): v for k, v in ns["your_scaler"]["mse"].items()},
            "pca": {str(k): list(v[-1]) for k, v in ns["your_pca"].items()},
            "selection": {str(k): list(v[-1]) for k, v in ns["your_selection"].items()},
            "winning_cv": ns["your_winning_cv"]["reported_mse"],
            "tree": {k: ns["your_tree"][k] for k in ("selected_depth", "predicted_age")},
        }
        for name, value in correct.items():
            self.assertEqual(results.differences(stored["results"][name], value), [], name)


class Questions(unittest.TestCase):
    def test_correct_and_incorrect_feedback(self):
        ns, shown, positions = STUDENT.ns, [], set()
        original = ns["make_single_choice_question"]
        with mock.patch.dict(ns, {"make_single_choice_question": lambda *a: shown.append(original(*a)) or shown[-1]}):
            for qid, q in ns["_QUESTIONS"].items():
                run(f'show_question("{qid}")', ns)
                radio = next(c for c in shown[-1].children if type(c).__name__ == "RadioButtons")
                button = next(c for c in shown[-1].children if type(c).__name__ == "Button")
                right = radio.options.index(q["options"][q["correct_index"]])
                positions.add(right)
                with self.subTest(qid):
                    for index, expected in ((right, "Correct"), ((right + 1) % 3, "Not quite")):
                        radio.index = index
                        out = io.StringIO()
                        with contextlib.redirect_stdout(out):
                            button.click()
                        self.assertIn(expected, out.getvalue())
        self.assertEqual(positions, {0, 1, 2})  # the answer is not always in one place


if __name__ == "__main__":
    unittest.main()
