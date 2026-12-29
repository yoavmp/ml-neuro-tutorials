"""Executes Exercise 12 (student and repaired) and checks every effect.

Each notebook runs in one shared namespace, cell by cell, like a kernel.
(nbclient hangs on ipywidgets.Output with no frontend; see WP41/WP44.)
Activities are exercised at every single-control setting and at the extremes
of all controls. Effects are checked on seeds that were used neither to design
the simulations (9000s) nor to build the precomputed curves (1000s).

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_exercise_12_reference_execution.py'
"""

from __future__ import annotations

import ast
import asyncio
import contextlib
import inspect
import io
import itertools
import os
import sys
import unittest
from pathlib import Path

import nbformat
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_12_reference.ipynb"
STUDENT_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_12.ipynb"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

NAMES = ["scaler", "pca_rows", "selection", "target_column", "target_pca", "tree", "alpha", "winning_cv", "participants", "conditions", "scaling"]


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

        plt.show = lambda *a, **k: None  # headless: figures are drawn, never displayed
        self.ns: dict = {}
        self.output: dict[str, str] = {}
        self.source = {c["id"]: c["source"] for c in nbformat.read(path, as_version=4).cells if c["cell_type"] == "code"}
        self.editable = {}
        old = os.getcwd()
        os.chdir(REPO_ROOT / "tests")  # prove no data file is needed
        try:
            for cell_id, source in self.source.items():
                self.output[cell_id] = run(source, self.ns, cell_id)
                for n in NAMES:
                    if f"\nyour_{n} = keep_copy(" in source:
                        self.editable[n] = source
        finally:
            os.chdir(old)

    def check(self, name: str, result: dict | None = None) -> bool:
        result = self.ns[f"your_{name}"] if result is None else result
        if name in ("participants", "conditions"):
            return self.ns["_check_split"](result, name[:-1])[0]
        return self.ns[f"_check_{name}"](result)[0]


STUDENT = REFERENCE = None


def setUpModule():
    global STUDENT, REFERENCE
    STUDENT, REFERENCE = Executed(STUDENT_PATH), Executed(REFERENCE_PATH)


def _same(a, b) -> bool:
    if isinstance(a, (list, tuple, np.ndarray, float, int, np.number)):
        return np.array_equal(np.asarray(a), np.asarray(b))
    if hasattr(a, "get_params"):
        fitted = [k for k, v in vars(a).items() if k.endswith("_") and isinstance(v, (np.ndarray, float))]
        return type(a) is type(b) and all(np.array_equal(getattr(a, k), getattr(b, k)) for k in fitted)
    return type(a) is type(b)


class Repairs(unittest.TestCase):
    def test_all_demonstrations_found(self):
        self.assertEqual(list(STUDENT.editable), NAMES)

    def test_unchanged_starters_agree_with_the_baseline_and_do_not_pass(self):
        for n in NAMES:
            with self.subTest(n):
                self.assertFalse(STUDENT.check(n))
                baseline, yours = STUDENT.ns[f"baseline_{n}"], STUDENT.ns[f"your_{n}"]
                for key in baseline:
                    self.assertTrue(_same(baseline[key], yours[key]), key)

    def test_reference_repairs_pass(self):
        for n in NAMES:
            with self.subTest(n):
                self.assertTrue(REFERENCE.check(n))

    def test_repairs_work_in_the_student_kernel_in_any_order_without_touching_the_baseline(self):
        ns = dict(STUDENT.ns)
        for n in reversed(NAMES):
            with self.subTest(n):
                baseline = ns[f"baseline_{n}"]
                before = ns["keep_copy"](**baseline)
                for _ in range(2):  # repeated execution
                    run(REFERENCE.editable[n], ns)
                    self.assertTrue(STUDENT.check(n, ns[f"your_{n}"]))
                self.assertIs(ns[f"baseline_{n}"], baseline)
                self.assertTrue(all(_same(before[k], baseline[k]) for k in before))
                run(STUDENT.editable[n], ns)  # undoing the repair is noticed too
                self.assertFalse(STUDENT.check(n, ns[f"your_{n}"]))

    def test_plausible_but_wrong_repairs_do_not_pass(self):
        wrong = {
            "scaler": [("StandardScaler().fit(X_train_val_memory)", "StandardScaler().fit(X_val_memory)")],
            "pca_rows": [(".fit(X_train_val_regions)", ".fit(X_val_regions)")],
            "selection": [("voxel_selector.fit_transform(voxels, task_labels)", "voxels")],
            "target_column": [('"alpha_power_uV2",\n    "reaction_time_ms",', "")],
            "target_pca": [('"occipital",\n    "attention_score",', "")],
            "tree": [("int(np.argmin(train_mse_by_depth))", "4")],
            "alpha": [("mean_squared_error(y_test_ridge, candidate.predict(X_test_ridge))", "mean_squared_error(y_train_ridge, candidate.predict(X_train_ridge))")],
            "winning_cv": [("inner_cv_mse[winner]", "np.mean(inner_cv_mse)")],
            "participants": [("np.isin(np.arange(len(trials)), held_out_rows)", 'trials["condition"].isin(["A", "B"]).to_numpy()')],
            "conditions": [("np.isin(np.arange(len(trials)), held_out_rows)", 'trials["participant"].isin(["P01", "P02"]).to_numpy()')],
            "scaling": [("KNeighborsRegressor(n_neighbors=10)  #", "make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=3))  #")],
        }
        self.assertEqual(set(wrong), set(NAMES))
        for n, edits in wrong.items():
            source = STUDENT.editable[n]
            for old, new in edits:
                self.assertIn(old, source)
                source = source.replace(old, new)
            ns = dict(STUDENT.ns)
            with self.subTest(n):
                run(source, ns)
                self.assertFalse(STUDENT.check(n, ns[f"your_{n}"]))


class DisplayedStudy(unittest.TestCase):
    """The single study on screen (seed 12), independent of the audit."""

    def test_trials_table(self):
        t = REFERENCE.ns["trials"]
        self.assertEqual(len(t), 320)
        self.assertEqual(list(t["participant"][:10]), ["P01"] * 8 + ["P02"] * 2)
        self.assertEqual(list(t["condition"][:10]), list("ABCDEFGH") + ["A", "B"])
        self.assertFalse(t.duplicated(["participant", "condition"]).any())
        self.assertNotIn("participant", REFERENCE.ns["feature_columns_trials"])
        self.assertNotIn("condition", REFERENCE.ns["feature_columns_trials"])
        self.assertTrue(t["reaction_time_ms"].between(250, 750).all())

    def test_split_masks(self):
        ns = REFERENCE.ns
        for seed in range(30):
            for split, factor, other in (("participants", "participant", "condition"), ("conditions", "condition", "participant"), ("random", None, None)):
                mask = ns["make_test_mask"](ns["trials"], split, seed)
                self.assertEqual(mask.sum(), 80)
                training = ns["trials"][~mask]
                if factor:
                    self.assertEqual(ns["overlap_counts"](ns["trials"], mask)[factor], 0)
                    self.assertEqual(training[other].nunique(), ns["trials"][other].nunique())
                else:
                    self.assertEqual((training["participant"].nunique(), training["condition"].nunique()), (40, 8))

    def test_strength_controls_keep_the_draws(self):
        make = REFERENCE.ns["make_trials"]
        a, b = make(12, 0, 0), make(12, 80, 60)
        columns = [c for c in a.columns if c != "reaction_time_ms"]
        self.assertTrue(a[columns].equals(b[columns]))

    def test_repairs_change_the_displayed_results(self):
        b = {n: REFERENCE.ns[f"baseline_{n}"] for n in NAMES}
        y = {n: REFERENCE.ns[f"your_{n}"] for n in NAMES}
        self.assertLess(b["scaler"]["val_mse"], 0.8 * y["scaler"]["val_mse"])
        self.assertGreater(b["selection"]["fold_accuracy"].mean(), 0.75)
        self.assertLess(abs(y["selection"]["fold_accuracy"].mean() - 0.5), 0.15)
        self.assertGreater(b["tree"]["selected_depth"], y["tree"]["selected_depth"])
        self.assertNotEqual(b["alpha"]["selected_alpha"], y["alpha"]["selected_alpha"])
        for n in ("participants", "conditions"):
            self.assertGreater(y[n]["test_rmse_ms"], b[n]["test_rmse_ms"] + 5)

    def test_visible_cross_validation_matches_the_simulation(self):
        winner = REFERENCE.ns["winning_cv_experiment"](12, (30,))[30]
        self.assertAlmostEqual(winner["winning_cv"], min(REFERENCE.ns["baseline_winning_cv"]["inner_cv_mse"]), places=6)
        self.assertAlmostEqual(winner["test"], REFERENCE.ns["your_winning_cv"]["reported_mse"], places=6)
        self.assertAlmostEqual(winner["nested_cv"], float(np.mean(REFERENCE.ns["outer_mse"])), places=6)


class Activities(unittest.TestCase):
    def test_every_activity_at_every_setting_and_at_the_extremes(self):
        import matplotlib.pyplot as plt

        ns = STUDENT.ns
        captured = []
        original = ns["_activity"]
        ns["_activity"] = lambda render, **controls: captured.append((render, controls))
        try:
            calls = [s for s in STUDENT.source.values() if s.startswith("explore_")]
            for call in calls:
                run(call, ns)
        finally:
            ns["_activity"] = original
        self.assertEqual(len(captured), 10)

        def values(control):
            return [o[1] if isinstance(o, tuple) else o for o in control.options]

        # CI runs every test module in one process, so other exercises may have left figures open.
        already_open = plt.get_fignums()
        for call, (render, controls) in zip(calls, captured):
            default = {k: c.value for k, c in controls.items()}
            settings = [default] + [default | {k: v} for k, c in controls.items() for v in values(c)]
            ends = [(values(c)[0], values(c)[-1]) for c in controls.values()]
            settings += [dict(zip(controls, combo)) for combo in itertools.product(*ends)]
            settings = [dict(s) for s in dict.fromkeys(tuple(s.items()) for s in settings)]
            texts = set()
            for setting in settings:
                with self.subTest(call=call, **setting):
                    text = io.StringIO()
                    with contextlib.redirect_stdout(text):
                        render(**setting)
                    self.assertTrue(text.getvalue().strip())
                    self.assertEqual(plt.get_fignums(), already_open)  # nothing accumulates
                    texts.add(text.getvalue())
            self.assertGreater(len(texts), 1, call)

    def test_split_activity_matches_a_direct_refit(self):
        text = REFERENCE.output["wp74-145-activity"]
        direct = REFERENCE.ns["split_experiment"](12, 40, 20)
        for value in direct.values():
            self.assertIn(f"{value:.1f}", text)


class Questions(unittest.TestCase):
    def test_correct_and_incorrect_feedback(self):
        ns = STUDENT.ns
        shown = []
        originals = ns["make_single_choice_question"], ns["make_multi_choice_question"]
        ns["make_single_choice_question"] = lambda *a: shown.append(originals[0](*a)) or shown[-1]
        ns["make_multi_choice_question"] = lambda *a: shown.append(originals[1](*a)) or shown[-1]
        positions = set()
        try:
            for qid, q in ns["_QUESTIONS"].items():
                run(f'show_question("{qid}")', ns)
                children = shown[-1].children
                button = next(c for c in children if type(c).__name__ == "Button")

                def press():
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        button.click()
                    return out.getvalue()

                with self.subTest(qid):
                    if q["type"] == "single":
                        radio = next(c for c in children if type(c).__name__ == "RadioButtons")
                        right = radio.options.index(q["options"][q["correct_index"]])
                        positions.add(right)
                        radio.index = right
                        self.assertIn("Correct", press())
                        radio.index = (right + 1) % len(radio.options)
                    else:
                        boxes = {c.description: c for c in children if type(c).__name__ == "Checkbox"}
                        for i in q["correct_indices"]:
                            boxes[q["statements"][i]].value = True
                        self.assertIn("Correct", press())
                        boxes[q["statements"][0]].value = False
                    self.assertIn("Not quite", press())
        finally:
            ns["make_single_choice_question"], ns["make_multi_choice_question"] = originals
        self.assertEqual(positions, {0, 1, 2})  # the answer is not always in one place


class Effects(unittest.TestCase):
    """Direction and size of the effects on independent seeds. The full audit
    (more repetitions, all criteria) is generate_exercise_12_cache.py --audit."""

    SEEDS = range(7000, 7020)

    def mean(self, demo, args, metric, seeds=None):
        from generate_exercise_12_cache import measure

        return np.array([measure(demo, args, s)[metric] for s in (seeds or self.SEEDS)])

    def test_preprocessing_leaks(self):
        self.assertLess(self.mean("scaler", (4,), "leaky").mean(), 0.8 * self.mean("scaler", (4,), "honest").mean())
        gain = self.mean("pca_rows", (10, 40), "honest_val_reconstruction_mse") - self.mean("pca_rows", (10, 40), "leaky_val_reconstruction_mse")
        fresh = self.mean("pca_rows", (10, 40), "honest_fresh_reconstruction_mse") - self.mean("pca_rows", (10, 40), "leaky_fresh_reconstruction_mse")
        self.assertTrue((gain > 0).all())
        self.assertGreater(gain.mean(), 2 * fresh.mean())

    def test_selection_on_noise(self):
        from exercise_12_simulations import selection_experiment

        runs = [selection_experiment(s) for s in self.SEEDS]
        self.assertGreater(np.mean([r["leaky"] for r in runs]), 0.75)
        self.assertLess(abs(np.mean([r["honest"] for r in runs]) - 0.5), 0.06)  # about 4 SE with 20 studies
        same = selection_experiment(7000, n_features=10, n_selected=20)
        self.assertEqual(same["leaky"], same["honest"])

    def test_target_leaks_and_tree_depth(self):
        self.assertGreater(self.mean("target_column", (1,), "leaky_test_r2").min(), 0.999)
        self.assertLess(self.mean("target_column", (1,), "honest_test_r2").mean(), 0.6)
        self.assertGreater((self.mean("target_pca", (1,), "leaky_test_r2") - self.mean("target_pca", (1,), "honest_test_r2")).mean(), 0.15)
        self.assertGreater(self.mean("tree", (1,), "leaky_fresh_mse").mean(), 1.2 * self.mean("tree", (1,), "honest_fresh_mse").mean())

    def test_feature_scale(self):
        from exercise_12_simulations import scale_experiment

        for seed in self.SEEDS:
            base, scaled = scale_experiment(seed, 1), scale_experiment(seed, 1000)
            self.assertGreater(scaled["KNN"]["raw"], 2 * scaled["KNN"]["scaled"])
            np.testing.assert_allclose(scaled["Linear regression"]["raw_pred"], base["Linear regression"]["raw_pred"], atol=1e-6)
            np.testing.assert_allclose(scaled["Decision tree"]["raw"], base["Decision tree"]["raw"], rtol=0.02)

    def test_committed_repeated_simulations_reproduce(self):
        from generate_exercise_12_cache import check_cache

        self.assertEqual(check_cache(), [])


if __name__ == "__main__":
    unittest.main()
