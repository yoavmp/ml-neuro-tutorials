"""Offline unit tests for scripts/run_selected_checks.py's command-building
functions (WP70): pretest_commands() and postbuild_commands(), driven by
scripts/exercise_registry.py.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_run_selected_checks.py'
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from classify_release_change import GATE_EXERCISE, GATE_PROSE  # noqa: E402
from run_selected_checks import postbuild_commands, pretest_commands  # noqa: E402


def _flat(cmds: list[list[str]]) -> list[str]:
    """One joined string per command, for easy substring assertions."""
    return [" ".join(c) for c in cmds]


class PretestCommandsExercise10(unittest.TestCase):
    """Exercise 10 has no JupyterLite template and a single, non-standard-
    named test file -- pretest_commands must not assume the standard
    exercise_NN_* file set exists."""

    def test_structural_test_runs_on_both_gates_but_scenarios_test_only_on_exercise_gate(self):
        # WP71: test_exercise_10_deep_learning_scenarios.py needs network +
        # PyTorch, so (like every exercise's *_reference_execution.py) it
        # is registered as expensive -- prose and exercise gates now
        # legitimately differ for Exercise 10.
        prose = _flat(pretest_commands([10], GATE_PROSE))
        exercise = _flat(pretest_commands([10], GATE_EXERCISE))
        self.assertTrue(any("test_exercise_10_deep_learning_notebook.py" in c for c in prose))
        self.assertFalse(any("test_exercise_10_deep_learning_scenarios.py" in c for c in prose))
        self.assertTrue(any("test_exercise_10_deep_learning_scenarios.py" in c for c in exercise))

    def test_runs_its_own_generator_and_test_file(self):
        cmds = _flat(pretest_commands([10], GATE_EXERCISE))
        self.assertTrue(any("generate_exercise_10_deep_learning_notebook.py --check" in c for c in cmds))
        self.assertTrue(any("test_exercise_10_deep_learning_notebook.py" in c for c in cmds))

    def test_never_references_a_jupyterlite_or_transition_page_generator(self):
        cmds = _flat(pretest_commands([10], GATE_EXERCISE))
        self.assertFalse(any("transition_page" in c for c in cmds))
        self.assertFalse(any("exercise_10_notebook.py" in c for c in cmds))  # the legacy/standard name, not this exercise's


class PretestCommandsExercise12(unittest.TestCase):
    def test_standard_convention_exercise_gets_full_command_set(self):
        exercise_cmds = _flat(pretest_commands([12], GATE_EXERCISE))
        self.assertTrue(any("generate_exercise_12_notebook.py --check" in c for c in exercise_cmds))
        self.assertTrue(any("generate_exercise_12_transition_page.py --check" in c for c in exercise_cmds))
        self.assertTrue(any("test_exercise_12_lite_notebook.py" in c for c in exercise_cmds))
        self.assertTrue(any("test_exercise_12_reference_execution.py" in c for c in exercise_cmds))
        self.assertTrue(any("test_exercise_12_transition_page.py" in c for c in exercise_cmds))

    def test_reference_execution_only_runs_on_exercise_gate(self):
        prose_cmds = _flat(pretest_commands([12], GATE_PROSE))
        self.assertFalse(any("test_exercise_12_reference_execution.py" in c for c in prose_cmds))


class PretestCommandsExercise11(unittest.TestCase):
    """WP73: Exercise 11's customPaths override drops the transition-page
    generator/test and the lite_notebook test name -- it is legacy/
    Colab-only now, the same shape as Exercise 10, not the standard
    migrated-exercise convention Exercise 12 above still follows."""

    def test_custom_convention_exercise_gets_its_own_command_set(self):
        exercise_cmds = _flat(pretest_commands([11], GATE_EXERCISE))
        self.assertTrue(any("generate_exercise_11_notebook.py --check" in c for c in exercise_cmds))
        self.assertFalse(any("generate_exercise_11_transition_page.py" in c for c in exercise_cmds))
        self.assertFalse(any("test_exercise_11_lite_notebook.py" in c for c in exercise_cmds))
        self.assertTrue(any("test_exercise_11_notebook.py" in c for c in exercise_cmds))
        self.assertTrue(any("test_exercise_11_reference_execution.py" in c for c in exercise_cmds))

    def test_reference_execution_only_runs_on_exercise_gate(self):
        prose_cmds = _flat(pretest_commands([11], GATE_PROSE))
        self.assertFalse(any("test_exercise_11_reference_execution.py" in c for c in prose_cmds))


class PretestCommandsExpensiveGating(unittest.TestCase):
    """Exercise 9's SVR benchmark (compute script + test) actually refits a
    model -- both must be gated like the standard reference-execution test,
    not run unconditionally just because they're exercise 9's own files."""

    def test_svr_benchmark_compute_and_test_skipped_on_prose_gate(self):
        cmds = _flat(pretest_commands([9], GATE_PROSE))
        self.assertFalse(any("compute_exercise_09_svr_benchmark.py" in c for c in cmds))
        self.assertFalse(any("test_exercise_09_svr_benchmark.py" in c for c in cmds))

    def test_svr_benchmark_compute_and_test_run_on_exercise_gate(self):
        cmds = _flat(pretest_commands([9], GATE_EXERCISE))
        self.assertTrue(any("compute_exercise_09_svr_benchmark.py --check" in c for c in cmds))
        self.assertTrue(any("test_exercise_09_svr_benchmark.py" in c for c in cmds))

    def test_explorer_cache_generator_skipped_on_prose_but_its_test_still_runs(self):
        # The generator --check refits the whole grid (~2 minutes); the
        # test only validates the already-committed cache (cheap) -- they
        # are gated independently.
        prose_cmds = _flat(pretest_commands([7], GATE_PROSE))
        self.assertFalse(any("generate_exercise_07_explorer_cache.py" in c for c in prose_cmds))
        self.assertTrue(any("test_exercise_07_explorer_cache.py" in c for c in prose_cmds))
        exercise_cmds = _flat(pretest_commands([7], GATE_EXERCISE))
        self.assertTrue(any("generate_exercise_07_explorer_cache.py --check" in c for c in exercise_cmds))


class PostbuildCommandsSpecSelection(unittest.TestCase):
    def test_exercise_10_contributes_only_its_page_spec(self):
        cmds = postbuild_commands([10], [], GATE_EXERCISE, "book/_build/html")
        playwright_cmds = [c for c, _cwd in cmds if "playwright" in c]
        self.assertEqual(len(playwright_cmds), 1)
        args = playwright_cmds[0]
        self.assertIn("chapter10", args)
        self.assertNotIn("exercise-10-lite", args)

    def test_exercise_11_contributes_no_playwright_spec(self):
        # WP73: Exercise 11 is legacy now (no JupyterLite template, so no
        # exercise-11-lite.spec.ts contribution any more) and has no
        # chapter11.spec.ts either -- it contributes zero spec names, so
        # postbuild_commands emits no playwright command at all for an
        # exercise-11-only selection (see the `if spec_args:` guard).
        cmds = postbuild_commands([11], [], GATE_EXERCISE, "book/_build/html")
        playwright_cmds = [c for c, _cwd in cmds if "playwright" in c]
        self.assertEqual(playwright_cmds, [])

    def test_union_across_10_11_12(self):
        cmds = postbuild_commands([10, 11, 12], [], GATE_EXERCISE, "book/_build/html")
        playwright_cmds = [c for c, _cwd in cmds if "playwright" in c]
        args = playwright_cmds[0]
        for expected in ("chapter10", "exercise-12-lite"):
            self.assertIn(expected, args)
        self.assertNotIn("exercise-11-lite", args)

    def test_prose_gate_never_runs_playwright(self):
        cmds = postbuild_commands([9], [], GATE_PROSE, "book/_build/html")
        self.assertFalse(any("playwright" in c for c, _cwd in cmds))

    def test_no_exercises_or_pages_means_no_smoke_route_command(self):
        cmds = postbuild_commands([], [], GATE_PROSE, "book/_build/html")
        self.assertEqual(cmds, [])


if __name__ == "__main__":
    unittest.main()
