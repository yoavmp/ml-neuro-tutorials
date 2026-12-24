"""Offline unit tests for scripts/exercise_registry.py (WP70).

Covers the registry module directly (ExerciseInfo construction, the
customPaths override mechanism, jupyterlite_supported derivation, path
pattern vs. filesystem-existence behavior, and collision detection) using
both the real committed manifest and small synthetic manifests written to
a temp file -- the synthetic cases let a scenario be tested without
depending on exactly which exercises happen to be registered right now.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_exercise_registry.py'
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import exercise_registry  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]


def _write_manifest(exercises: list[dict]) -> Path:
    fh = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump({"schemaVersion": 1, "exercises": exercises}, fh)
    fh.close()
    return Path(fh.name)


def _minimal_entry(number: int, *, migrated: bool = True, custom: dict | None = None) -> dict:
    nn = f"{number:02d}"
    entry = {
        "number": number,
        "title": f"Exercise {number}",
        "migrationState": "migrated" if migrated else "legacy",
        "legacyStaticPagePath": f"chapters/chapter_{nn}/exercise_{nn}.ipynb",
        "templateNotebookPath": f"book/lite/files/exercise_{nn}.ipynb" if migrated else None,
        "browserWorkingCopyName": f"exercise_{nn}.ipynb" if migrated else None,
        "liteUrl": f"lite/notebooks/index.html?path=exercise_{nn}.ipynb" if migrated else None,
        "templateVersion": 1 if migrated else None,
        "dataAssets": [],
        "extraPackages": [],
        "fallbackDownloadablePath": f"downloads/chapter_{nn}/exercise_{nn}_portable.ipynb",
    }
    if custom:
        entry["customPaths"] = custom
    return entry


class RealManifestSmokeTest(unittest.TestCase):
    """Sanity checks against the actual committed manifest."""

    def test_loads_without_error(self):
        exercises = exercise_registry.load_exercises()
        self.assertEqual(len(exercises), 12)

    def test_all_exercise_numbers_is_1_through_12(self):
        self.assertEqual(exercise_registry.all_exercise_numbers(), list(range(1, 13)))

    def test_jupyterlite_numbers_excludes_exercises_10_and_11(self):
        # WP73 moved Exercise 11 from migrated to legacy, alongside
        # Exercise 10 -- both now use PyTorch, which has no Pyodide wheel.
        self.assertEqual(exercise_registry.jupyterlite_exercise_numbers(), [1, 2, 3, 4, 5, 6, 7, 8, 9, 12])

    def test_exercise_10_has_no_jupyterlite_or_lite_notebooks(self):
        e10 = exercise_registry.get_exercise(10)
        self.assertFalse(e10.jupyterlite_supported)
        self.assertEqual(e10.lite_notebooks, ())
        self.assertEqual(e10.lite_spec_paths, ())

    def test_exercise_11_has_no_jupyterlite_or_lite_notebooks(self):
        e11 = exercise_registry.get_exercise(11)
        self.assertFalse(e11.jupyterlite_supported)
        self.assertEqual(e11.lite_notebooks, ())
        self.assertEqual(e11.lite_spec_paths, ())

    def test_exercise_10_custom_paths_override_the_convention(self):
        e10 = exercise_registry.get_exercise(10)
        self.assertEqual(e10.generator_scripts, ("scripts/generate_exercise_10_deep_learning_notebook.py",))
        self.assertEqual(
            e10.reference_notebooks, ("scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb",)
        )
        self.assertEqual(
            e10.test_files,
            (
                "tests/test_exercise_10_deep_learning_notebook.py",
                "tests/test_exercise_10_deep_learning_scenarios.py",
            ),
        )
        # WP71: the scenarios test needs network + PyTorch -- gated like
        # the standard convention's *_reference_execution.py.
        self.assertEqual(e10.expensive_test_files, ("tests/test_exercise_10_deep_learning_scenarios.py",))
        # Not the standard-convention book/chapters/chapter_10/exercise_10.ipynb
        # -- that path belongs to the frozen legacy notebook, never this one.
        self.assertEqual(e10.transition_pages, ())

    def test_get_exercise_unknown_number_raises(self):
        with self.assertRaises(KeyError):
            exercise_registry.get_exercise(999)

    def test_path_to_exercise_map_has_no_collisions(self):
        # path_to_exercise_map() itself raises ValueError on a collision --
        # this just confirms it doesn't, against the real manifest.
        mapping = exercise_registry.path_to_exercise_map()
        self.assertGreater(len(mapping), 100)

    def test_available_specs_are_existence_checked_against_real_tree(self):
        e11 = exercise_registry.get_exercise(11)
        e12 = exercise_registry.get_exercise(12)
        # WP73: Exercise 11 is legacy now (jupyterlite_supported=False, so
        # its std lite_spec_paths is already empty by construction) and
        # exercise-11-lite.spec.ts was deleted -- either way, no lite spec.
        # exercise-12-lite.spec.ts still exists.
        self.assertEqual(exercise_registry.available_lite_spec_names(e11), [])
        self.assertEqual(exercise_registry.available_lite_spec_names(e12), ["exercise-12-lite"])
        # chapter11.spec.ts / chapter12.spec.ts do not exist.
        self.assertEqual(exercise_registry.available_page_spec_names(e11), [])
        self.assertEqual(exercise_registry.available_page_spec_names(e12), [])


class SyntheticManifestTests(unittest.TestCase):
    """Behavior that should hold regardless of what's in the real manifest
    today -- exercised against small, disposable manifests instead."""

    def test_standard_convention_exercise_needs_no_custom_paths(self):
        path = _write_manifest([_minimal_entry(42)])
        try:
            e = exercise_registry.get_exercise(42, manifest_path=path)
            self.assertEqual(e.generator_scripts, (
                "scripts/generate_exercise_42_notebook.py",
                "scripts/generate_exercise_42_transition_page.py",
            ))
            self.assertEqual(e.reference_notebooks, ("scripts/reference_notebooks/exercise_42_reference.ipynb",))
            self.assertEqual(e.test_files, (
                "tests/test_exercise_42_lite_notebook.py",
                "tests/test_exercise_42_reference_execution.py",
                "tests/test_exercise_42_transition_page.py",
            ))
            self.assertEqual(e.expensive_test_files, ("tests/test_exercise_42_reference_execution.py",))
            self.assertEqual(e.expensive_generator_scripts, ())
        finally:
            path.unlink()

    def test_non_migrated_exercise_has_no_lite_paths_or_lite_spec(self):
        path = _write_manifest([_minimal_entry(42, migrated=False)])
        try:
            e = exercise_registry.get_exercise(42, manifest_path=path)
            self.assertFalse(e.jupyterlite_supported)
            self.assertEqual(e.lite_notebooks, ())
            self.assertEqual(e.lite_spec_paths, ())
            # Page spec (transition-page coverage) is independent of
            # JupyterLite support -- still derived.
            self.assertEqual(e.page_spec_paths, ("interactive/e2e-book/chapter42.spec.ts",))
        finally:
            path.unlink()

    def test_migrated_but_null_template_path_is_not_jupyterlite_supported(self):
        # jupyterlite_supported requires BOTH migrationState == "migrated"
        # AND a non-null templateNotebookPath -- neither alone is enough.
        entry = _minimal_entry(42)
        entry["templateNotebookPath"] = None
        path = _write_manifest([entry])
        try:
            e = exercise_registry.get_exercise(42, manifest_path=path)
            self.assertFalse(e.jupyterlite_supported)
        finally:
            path.unlink()

    def test_custom_paths_replace_not_merge_the_declared_category(self):
        path = _write_manifest([_minimal_entry(42, custom={
            "generatorScripts": ["scripts/generate_exercise_42_weird_notebook.py"],
        })])
        try:
            e = exercise_registry.get_exercise(42, manifest_path=path)
            self.assertEqual(e.generator_scripts, ("scripts/generate_exercise_42_weird_notebook.py",))
            # Undeclared categories still fall back to convention.
            self.assertEqual(e.reference_notebooks, ("scripts/reference_notebooks/exercise_42_reference.ipynb",))
        finally:
            path.unlink()

    def test_custom_paths_empty_list_means_genuinely_none(self):
        # Exercise 10's real override for transitionPages: [] -- must mean
        # "this exercise has none", not "fall back to convention".
        path = _write_manifest([_minimal_entry(42, custom={"transitionPages": []})])
        try:
            e = exercise_registry.get_exercise(42, manifest_path=path)
            self.assertEqual(e.transition_pages, ())
        finally:
            path.unlink()

    def test_duplicate_path_across_two_exercises_raises(self):
        a = _minimal_entry(42, custom={"generatorScripts": ["scripts/shared_oops.py"]})
        b = _minimal_entry(43, custom={"generatorScripts": ["scripts/shared_oops.py"]})
        path = _write_manifest([a, b])
        try:
            with self.assertRaises(ValueError):
                exercise_registry.path_to_exercise_map(manifest_path=path)
        finally:
            path.unlink()

    def test_available_spec_names_empty_when_file_does_not_exist(self):
        path = _write_manifest([_minimal_entry(42)])
        try:
            e = exercise_registry.get_exercise(42, manifest_path=path)
            # exercise-42-lite.spec.ts / chapter42.spec.ts do not exist on disk.
            self.assertEqual(exercise_registry.available_lite_spec_names(e, repo_root=REPO_ROOT), [])
            self.assertEqual(exercise_registry.available_page_spec_names(e, repo_root=REPO_ROOT), [])
        finally:
            path.unlink()

    def test_deleted_file_still_classifies_via_pattern_not_existence(self):
        # The core design guarantee: path_to_exercise_map must work for a
        # path that was deleted in the diff being classified -- it is a
        # pure pattern lookup, never a filesystem existence check.
        path = _write_manifest([_minimal_entry(42)])
        try:
            mapping = exercise_registry.path_to_exercise_map(manifest_path=path)
            # This file does not exist anywhere on disk (number 42 is not a
            # real exercise), yet the pattern-based path still maps.
            self.assertEqual(mapping.get("scripts/generate_exercise_42_notebook.py"), 42)
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()
