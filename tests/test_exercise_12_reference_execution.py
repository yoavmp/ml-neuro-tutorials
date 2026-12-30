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
import json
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

NAMES = ["scaler", "pca", "selection", "target_column", "target_pca", "tree", "alpha", "scaling"]
COUNTS = (20, 40, 60, 80, 100, 200, 500, 1004)
CONTROLLED = {"scaler": COUNTS, "pca": COUNTS, "selection": COUNTS, "scaling": (10, 20, 50, 100, 360)}


def run(source: str, ns: dict, name: str = "cell") -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = eval(compile(source, name, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT), ns)
        if inspect.iscoroutine(result):
            asyncio.run(result)
    return out.getvalue()


class Executed:
    def __init__(self, path: Path):
        self.figures: dict[str, list] = {}
        self.sliders: dict[str, object] = {}
        current = [""]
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
                if cell_id == "wp76-000-setup":
                    self._watch(current)
                for n in NAMES:
                    if f"\nyour_{n} = freeze(" in source:
                        self.editable[n] = source
        finally:
            os.chdir(old)

    def _watch(self, current):
        """Keep a description of every finished graph, and every slider with its image."""
        finish, control = self.ns["_finish"], self.ns["_with_control"]

        def watched_finish(ax, *args):
            png = finish(ax, *args)
            self.figures.setdefault(current[0], []).append(_describe(ax.figure))
            return png

        def watched_control(*args):
            shown = []
            with mock.patch.dict(self.ns, {"display": shown.append}):
                control(*args)
            (box,) = shown
            row, note, image = box.children
            slider = next(w for w in row.children if type(w).__name__ == "SelectionSlider")
            self.sliders[current[0].removesuffix("-repair")] = (slider, note, image)

        watched_control._original = control
        self.ns["_finish"], self.ns["_with_control"] = watched_finish, watched_control

    def state(self, name: str, ns: dict | None = None) -> str:
        """The state that the comparison itself reports for the student's results."""
        ns = ns or self.ns
        seen = []
        # Functions look names up where they were defined, also when ``ns`` is a copy.
        defined_in = ns[f"compare_{name}"].__globals__
        with mock.patch.dict(defined_in, {"_status": lambda state, message: seen.append(state), "_with_control": lambda *a: None}):
            run(f"compare_{name}(mistake_{name}, your_{name})", ns)
        return seen[0]


def _describe(fig) -> dict:
    ax = fig.axes[0]
    legend = ax.get_legend()
    points = [np.asarray(c.get_offsets()) for c in ax.collections]
    return {
        "axes": len(fig.axes),
        "title": ax.get_title(),
        "points": points,
        "bars": [float(b.get_height()) for b in ax.patches],
        "limits": ax.get_ylim(),
        "labels": (ax.get_xlabel(), ax.get_ylabel()),
        "legend": [t.get_text() for t in legend.get_texts()] if legend else [],
        "equal": ax.get_aspect() == 1.0 and ax.get_xlim() == ax.get_ylim(),
    }


STUDENT = REFERENCE = None
STORED: dict = {}
FIGURES_BEFORE: list = []


def setUpModule():
    global STUDENT, REFERENCE
    import matplotlib.pyplot as plt

    # CI runs every test module in one process, so other exercises may have left figures open.
    FIGURES_BEFORE.extend(plt.get_fignums())
    STORED.update(json.loads((REPO_ROOT / "scripts" / "exercise_12_reference_results.json").read_text()))
    STUDENT, REFERENCE = Executed(STUDENT_PATH), Executed(REFERENCE_PATH)
    for nb in (STUDENT, REFERENCE):
        nb.first_figures = {k: list(v) for k, v in nb.figures.items()}


def _mse(truth, predicted):
    return float(np.mean((np.asarray(truth) - np.asarray(predicted)) ** 2))


class Repairs(unittest.TestCase):
    def test_all_eight_found(self):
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
            "scaler": ("StandardScaler().fit_transform(X)", "np.vstack([StandardScaler().fit_transform(X[:cut]), StandardScaler().fit_transform(X[cut:])])"),
            "pca": ('PCA(n_components=5, svd_solver="full").fit_transform(X_scaled)', 'PCA(n_components=5, svd_solver="full").fit(X_scaled[cut:]).transform(X_scaled)'),
            "selection": ("top_features(X, y, percent=10)", "top_features(X[cut:], y[cut:], percent=10)"),
            "target_column": ('cortical_columns + ["AGE_AT_SCAN"]', "cortical_columns[:100]"),
            "target_pca": ('cortical_subset + ["AGE_AT_SCAN"]', "cortical_columns"),
            "tree": ("int(np.argmin(training_mse))", "4"),
            "alpha": ("deciding_rows = test", "deciding_rows = audit"),
            "scaling": ("make_pipeline(model)", "make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=50))"),
        }
        self.assertEqual(set(wrong), set(NAMES))
        for n, (old, new) in wrong.items():
            self.assertIn(old, STUDENT.editable[n])
            ns = dict(STUDENT.ns)
            run(STUDENT.editable[n].replace(old, new), ns)
            with self.subTest(n):
                self.assertEqual(STUDENT.state(n, ns), "changed")


    def test_other_correct_ways_to_write_the_repair_verify(self):
        header = "from sklearn.base import clone\n"
        other = {
            "scaler": "def f(X, y, cut):\n    m = make_pipeline(StandardScaler(), KNeighborsRegressor(5)).fit(X[:cut], y[:cut])\n    return mean_squared_error(y[cut:], m.predict(X[cut:]))",
            "pca": "def f(X, y, cut):\n    m = make_pipeline(PCA(5, svd_solver='full'), LinearRegression()).fit(X[:cut], y[:cut])\n    return np.mean((y[cut:] - m.predict(X[cut:])) ** 2)",
            "selection": "def f(X, y, cut):\n    k = sorted(top_features(X[:cut], y[:cut], 10))\n    m = make_pipeline(StandardScaler(), Ridge(alpha=10)).fit(X[:cut][:, k], y[:cut])\n    return mean_squared_error(y[cut:], m.predict(X[cut:][:, k]))",
        }
        for n, source in other.items():
            ns = dict(STUDENT.ns)
            prepare = ", prepare=standardize" if n == "pca" else ""
            run(f"{header}{source}\nyour_{n} = freeze(run_100_splits(f{prepare}))", ns)
            with self.subTest(n):
                self.assertEqual(STUDENT.state(n, ns), "verified")

    def test_checks_leave_scikit_learn_unchanged(self):
        from sklearn.decomposition import PCA
        from sklearn.preprocessing import StandardScaler

        before = {cls: dict(vars(cls)) for cls in (PCA, StandardScaler)}
        self.assertEqual(STUDENT.state("scaler"), "mistake")
        for cls, attributes in before.items():
            self.assertEqual(dict(vars(cls)), attributes)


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
        partitions = list(ns["ridge_partitions"])
        partitions += [(ns["train_rows"], ns["validation_rows"]), (ns["tree_train_rows"], ns["tree_validation_rows"], ns["tree_test_rows"])]
        for partition in partitions:
            rows = np.concatenate(partition)
            self.assertEqual(len(rows), len(set(rows)))
        self.assertEqual([len(r) for r in ns["ridge_partitions"][0]], [200, 100, 100, 604])

    def test_samples_are_the_specified_rows(self):
        ns = STUDENT.ns
        self.assertEqual((tuple(ns["PARTICIPANT_COUNTS"]), list(ns["SPLIT_SEEDS"])), (COUNTS, list(range(12, 112))))
        for n, sizes in ((20, (16, 4)), (80, (64, 16)), (500, (400, 100)), (1004, (803, 201))):
            for seed in (12, 60, 111):
                rows = np.random.default_rng(seed).permutation(1004)[:n]
                X, y, cut = ns["sample_participants"](n, seed)
                self.assertEqual((cut, n - cut), sizes)
                np.testing.assert_array_equal(X, ns["abide"].loc[rows, ns["cortical_columns"]])
                np.testing.assert_array_equal(y, ns["abide"].loc[rows, "AGE_AT_SCAN"])

    def test_paired_results_match_an_independent_computation(self):
        """Plain NumPy, sharing no code with the notebook. Every split at 20, 80 and 200; ten at 1,004."""
        course = STUDENT.ns["abide"]
        cohort, ages = course[STUDENT.ns["cortical_columns"]].to_numpy(), course["AGE_AT_SCAN"].to_numpy()

        def z(rows, a):
            sd = rows.std(axis=0)
            return (a - rows.mean(axis=0)) / sd

        def knn(X, y, c, leak):
            Z = z(X if leak else X[:c], X)
            d = ((Z[c:, None] - Z[None, :c]) ** 2).sum(axis=2)
            return y[:c][np.argsort(d, axis=1, kind="stable")[:, :5]].mean(axis=1)

        def pca(X, y, c, leak):
            Z = z(X[:c], X)
            fitted = Z if leak else Z[:c]
            center = fitted.mean(axis=0)
            scores = (Z - center) @ np.linalg.svd(fitted - center, full_matrices=False)[2][:5].T
            A = np.column_stack([np.ones(len(X)), scores])
            return A[c:] @ np.linalg.lstsq(A[:c], y[:c], rcond=None)[0]

        def ridge(X, y, c, leak):
            A, b = (X, y) if leak else (X[:c], y[:c])
            r = z(A, A).T @ ((b - b.mean()) / b.std()) / len(b)
            keep = np.argsort(-np.abs(r), kind="stable")[:36]
            Z = z(X[:c][:, keep], X[:, keep])
            w = np.linalg.solve(Z[:c].T @ Z[:c] + 10 * np.eye(36), Z[:c].T @ (y[:c] - y[:c].mean()))
            return Z[c:] @ w + y[:c].mean()

        for name, predict in (("scaler", knn), ("pca", pca), ("selection", ridge)):
            for n, seeds in ((20, range(12, 112)), (80, range(12, 112)), (200, range(12, 112)), (1004, range(12, 112, 10))):
                for which, leak in (("mistake", True), ("your", False)):
                    with self.subTest(name, n=n, which=which):
                        expected = []
                        for seed in seeds:
                            rows = np.random.default_rng(seed).permutation(1004)[:n]
                            X, y, c = cohort[rows], ages[rows], n * 4 // 5
                            expected.append(_mse(y[c:], predict(X, y, c, leak)))
                        got = np.array(STORED["mistake_baseline" if leak else "correct_reference"][name][str(n)])[[s - 12 for s in seeds]]
                        np.testing.assert_allclose(got, expected, atol=0.002)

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
            self.assertEqual(len(nb.first_figures), 8)
            for cell_id, figures in nb.first_figures.items():
                with self.subTest(cell_id):
                    self.assertTrue(cell_id.endswith("-repair"))
                    self.assertEqual((len(figures), figures[0]["axes"]), (1, 1))
                    text = " ".join([*figures[0]["labels"], *figures[0]["legend"]]).lower()
                    self.assertIn("years", text)
                    if "-132-" not in cell_id:  # its groups are named on the x axis
                        self.assertIn(label, text)
                    if cell_id.startswith(("wp76-12", "wp76-131")):
                        self.assertTrue(figures[0]["equal"])

    def test_no_pyplot_figure_is_ever_opened(self):
        import matplotlib.pyplot as plt

        self.assertEqual(plt.get_fignums(), FIGURES_BEFORE)


SECTIONS = {"scaler": "wp76-111", "pca": "wp76-112", "selection": "wp76-113", "scaling": "wp76-200"}


class Sliders(unittest.TestCase):
    """After the whole notebook has run, every slider must redraw its own graph."""

    def expected(self, nb, name, value):
        if name == "scaling":
            models = ("KNN", "Linear regression", "Decision tree")
            return [nb.ns["mistake_scaling"][value][m][1] for m in models] + [REFERENCE.ns["your_scaling"][value][m][1] for m in models]
        wrong, right = (np.array(STORED[k][name][str(value)]) for k in ("mistake_baseline", "correct_reference"))
        return wrong - right

    def move(self, nb, name, value):
        slider, note, image = nb.sliders[SECTIONS[name]]
        for figures in nb.figures.values():
            figures.clear()
        slider.value = value
        drawn = [f for figures in nb.figures.values() for f in figures]
        return bytes(image.value), note.value, drawn

    def test_every_setting_changes_the_rendered_graph(self):
        for nb, label in ((STUDENT, "student"), (REFERENCE, "solved")):
            for name, options in CONTROLLED.items():
                slider, note, image = nb.sliders[SECTIONS[name]]
                self.assertEqual(tuple(slider.options), options)
                default = slider.value
                self.assertEqual(default, 20 if name == "scaling" else 80)
                original = bytes(image.value), note.value
                others = {k: bytes(v[2].value) for k, v in nb.sliders.items() if k != SECTIONS[name]}
                seen = {original[0]}
                # Minimum, middle, maximum, the rest, and back to the default.
                order = [options[0], options[len(options) // 2], options[-1], *options[1:-1]]
                previous = default
                for value in [*dict.fromkeys(order), default]:
                    if value == previous:
                        continue
                    with self.subTest(label, name=name, value=value):
                        png, text, drawn = self.move(nb, name, value)
                        self.assertTrue(png.startswith(b"\x89PNG"))
                        self.assertEqual((len(drawn), drawn[0]["axes"]), (1, 1))
                        self.assertIn(str(value), drawn[0]["title"])
                        self.assertIn(str(value), text)
                        if name == "scaling":
                            np.testing.assert_allclose(drawn[0]["bars"][:6], self.expected(nb, name, value), atol=0.002)
                        else:
                            points = drawn[0]["points"]
                            self.assertEqual([len(p) for p in points], [100] if value == 1004 else [100, 100])
                            np.testing.assert_allclose(points[0][:, 1], self.expected(nb, name, value), atol=0.003)
                            np.testing.assert_allclose(points[-1][:, 1], self.expected(nb, name, 1004), atol=0.003)
                            low, high = drawn[0]["limits"]
                            self.assertTrue(all(low < p[:, 1].min() and p[:, 1].max() < high for p in points))
                            self.assertIn(f"{int(0.8 * value)} training, {value - int(0.8 * value)} validation", drawn[0]["title"])
                        if value != default:
                            self.assertNotIn(png, seen)
                            seen.add(png)
                    previous = value
                self.assertEqual((bytes(image.value), note.value), original)
                self.assertEqual({k: bytes(v[2].value) for k, v in nb.sliders.items() if k != SECTIONS[name]}, others)

    def test_alternating_sliders_and_overwritten_names(self):
        for nb in (STUDENT, REFERENCE):
            clean = {(n, v): self.move(nb, n, v)[0] for n, v in (("scaler", 20), ("scaling", 360), ("scaler", 100), ("scaling", 10))}
            overwritten = dict.fromkeys(("X", "y", "abide", "train_rows", "cut", "scale_train", "evenly_spaced_columns", "mistake_scaler", "your_scaler", "mistake_scaling", "your_scaling", "scale_results", "knn_on_one_split"))
            with mock.patch.dict(nb.ns, overwritten):
                for n, v in (("scaler", 20), ("scaling", 360), ("scaler", 100), ("scaling", 10)):
                    self.assertEqual(self.move(nb, n, v)[0], clean[n, v])
            self.move(nb, "scaler", 80), self.move(nb, "scaling", 20)

    def test_a_failure_is_shown_and_the_old_graph_removed(self):
        shown = []
        ns = STUDENT.ns

        def draw(value, say):
            if value == 2:
                raise ValueError("a <problem>")
            return PNG, "fine"

        PNG = bytes(STUDENT.sliders[SECTIONS["scaler"]][2].value)
        with mock.patch.dict(ns, {"display": shown.append}):
            ns["_with_control"]._original("Test:", (1, 2), 1, draw)
        row, note, image = shown[0].children
        row.children[1].value = 2
        self.assertIn("ValueError: a &lt;problem&gt;", note.value)
        self.assertEqual((image.value, image.layout.display), (b"", "none"))
        row.children[1].value = 1
        self.assertEqual((image.value, image.layout.display), (PNG, None))

    def test_verified_results_come_from_the_students_code(self):
        """After a repair, nothing may be read from the stored numbers of the correct version."""
        for name in ("scaler", "selection"):
            calls = []
            ns = dict(REFERENCE.ns)
            yours = ns["freeze"](ns[f"your_{name}"])
            yours._mse.clear()
            original = yours.function
            yours.function = lambda X, y, cut: calls.append(len(X)) or original(X, y, cut)
            with mock.patch.dict(REFERENCE.ns, {"CORRECT_REFERENCE": {}}):
                run(f"compare_{name}(mistake_{name}, yours, start=20)", REFERENCE.ns | {"yours": yours})
            self.assertEqual((calls.count(20), calls.count(1004)), (101, 100))  # one more for the check itself

    def test_an_edited_mistake_is_not_replaced_by_stored_results(self):
        ns = dict(STUDENT.ns)
        run(STUDENT.editable["scaler"].split("\ncompare_")[0].replace("n_neighbors=5", "n_neighbors=1"), ns)
        for figures in STUDENT.figures.values():
            figures.clear()
        run("compare_scaler(your_scaler, your_scaler, start=20)", ns)
        points = [f for figures in STUDENT.figures.values() for f in figures][0]["points"][0][:, 1]
        self.assertGreater(np.abs(points - self.expected(STUDENT, "scaler", 20)).mean(), 1)


class StoredReference(unittest.TestCase):
    def test_stored_results_match_the_repaired_code(self):
        import generate_exercise_12_reference_results as results

        for key, value in results.fingerprint().items():
            self.assertEqual(STORED[key], value, key)
        ns = REFERENCE.ns
        correct = {
            **{name: {"80": list(ns[f"your_{name}"].mse(80)), "20": list(ns[f"your_{name}"].mse(20))} for name in ("scaler", "pca", "selection")},
            "tree": {k: ns["your_tree"][k] for k in ("selected_depth", "predicted_age")},
        }
        for name, value in correct.items():
            stored = {k: STORED["correct_reference"][name][k] for k in value}
            self.assertEqual(results.differences(stored, value), [], name)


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
