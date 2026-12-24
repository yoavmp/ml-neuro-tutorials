"""Offline schema/consistency tests for book/config/exercise_manifest.json.

WP41 section 4.3/12: one machine-readable manifest for Exercises 1-12, with
unique routes/paths across entries. WP49 deploys Exercises 1-8 (migrated)
to production; WP52 adds Exercise 9 to that migrated/published set; WP57
(WPs/reports/WP57_RELEASE_REPORT.md) adds Exercise 12; WP61D added
Exercise 11 to the migrated set too, for a while. WP73
(WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md) moves
Exercise 11 back to legacy, alongside Exercise 10 -- both book pages are
titled Colab/local-only download pages, not in-browser JupyterLite
notebooks, since both now use PyTorch (no Pyodide wheel) -- see
book/config/exercise_manifest.json's own $comment and
WPs/reports/WP49_REPORT.md / WPs/reports/WP52_REPORT.md /
WPs/reports/WP57_RELEASE_REPORT.md / WPs/reports/WP73_REPORT.md.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_exercise_manifest.py'
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "book" / "config" / "exercise_manifest.json"

REQUIRED_FIELDS = {
    "number",
    "title",
    "migrationState",
    "legacyStaticPagePath",
    "templateNotebookPath",
    "browserWorkingCopyName",
    "liteUrl",
    "templateVersion",
    "dataAssets",
    "extraPackages",
    "fallbackDownloadablePath",
}

# WP70: an exercise whose own files deviate from the exercise_NN_* naming
# convention (currently only Exercise 10, due to its "deep learning"
# infix) declares an explicit override here instead of teaching every CI
# script a one-off exception -- see scripts/exercise_registry.py and
# WPs/WP70_CI_EXERCISE_REGISTRY.md. Optional: present only on exercises
# that need it.
OPTIONAL_FIELDS = {
    "customPaths",
}


class ExerciseManifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(MANIFEST_PATH.read_text())
        cls.exercises = cls.manifest["exercises"]

    def test_schema_version(self):
        self.assertEqual(self.manifest["schemaVersion"], 1)

    def test_covers_exercises_1_through_12(self):
        numbers = [e["number"] for e in self.exercises]
        self.assertEqual(numbers, list(range(1, 13)))

    def test_every_entry_has_required_fields(self):
        for e in self.exercises:
            keys = set(e.keys())
            self.assertTrue(REQUIRED_FIELDS.issubset(keys), e)
            extra = keys - REQUIRED_FIELDS
            self.assertTrue(extra.issubset(OPTIONAL_FIELDS), f"unexpected field(s) {extra - OPTIONAL_FIELDS} in {e}")

    def test_custom_paths_only_on_exercises_that_declare_it_and_well_formed(self):
        for e in self.exercises:
            if "customPaths" not in e:
                continue
            cp = e["customPaths"]
            self.assertIsInstance(cp, dict, e)
            allowed_keys = {
                "generatorScripts", "referenceNotebooks", "testFiles", "liteNotebooks", "portableNotebooks",
                "transitionPages", "expensiveTestFiles", "expensiveGeneratorScripts",
            }
            self.assertTrue(set(cp.keys()).issubset(allowed_keys), cp)
            for key, paths in cp.items():
                self.assertIsInstance(paths, list, (key, cp))
                for path in paths:
                    self.assertIsInstance(path, str, (key, cp))
                    self.assertFalse(path.startswith("/"), path)

    def test_only_exercises_1_through_9_and_12_are_migrated(self):
        # WP49/WP52: Exercises 1-9 are deployed to production. WP57 added
        # Exercise 12. WP61D added Exercise 11 to this set too, for a
        # while; WP73 (WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md)
        # moves it back to legacy -- its book page is a titled
        # Colab/local-only download page, same as Exercise 10, since it
        # now uses PyTorch (no Pyodide wheel, like Exercise 10).
        migrated = [e["number"] for e in self.exercises if e["migrationState"] == "migrated"]
        self.assertEqual(migrated, [1, 2, 3, 4, 5, 6, 7, 8, 9, 12])
        for e in self.exercises:
            self.assertIn(e["migrationState"], {"migrated", "legacy"})

    def test_migrated_entries_have_lite_wiring_legacy_entries_do_not(self):
        for e in self.exercises:
            if e["migrationState"] == "migrated":
                self.assertIsNotNone(e["templateNotebookPath"])
                self.assertIsNotNone(e["browserWorkingCopyName"])
                self.assertIsNotNone(e["liteUrl"])
                self.assertIsNotNone(e["templateVersion"])
            else:
                self.assertIsNone(e["templateNotebookPath"])
                self.assertIsNone(e["browserWorkingCopyName"])
                self.assertIsNone(e["liteUrl"])
                self.assertIsNone(e["templateVersion"])

    def test_routes_and_paths_are_unique(self):
        for key in ("legacyStaticPagePath", "templateNotebookPath", "liteUrl", "fallbackDownloadablePath"):
            values = [e[key] for e in self.exercises if e[key] is not None]
            self.assertEqual(len(values), len(set(values)), f"duplicate {key} values: {values}")

    def test_legacy_static_page_paths_exist_on_disk(self):
        for e in self.exercises:
            path = REPO_ROOT / "book" / e["legacyStaticPagePath"]
            self.assertTrue(path.exists(), path)

    def test_migrated_data_assets_exist_on_disk(self):
        for e in self.exercises:
            if e["migrationState"] != "migrated":
                continue
            for rel in e["dataAssets"]:
                self.assertTrue((REPO_ROOT / rel).exists(), rel)

    def test_migrated_template_versions_match_notebook_metadata(self):
        # WP42 Gate 1: this manifest's own templateVersion drifted from the
        # generated notebook's `metadata.wp41.templateVersion` after WP41R
        # bumped only the notebook (see WPs/reports/WP41R_REPORT.md
        # "Deviations"). Only the generator writes notebook metadata and only
        # a human edits this manifest, so nothing previously checked they
        # agreed; this test is that check, for every migrated exercise, not
        # just Exercise 2.
        import nbformat

        for e in self.exercises:
            if e["migrationState"] != "migrated":
                continue
            nb = nbformat.read(REPO_ROOT / e["templateNotebookPath"], as_version=4)
            notebook_version = nb["metadata"]["wp41"]["templateVersion"]
            self.assertEqual(
                e["templateVersion"],
                notebook_version,
                f"exercise {e['number']}: manifest templateVersion "
                f"({e['templateVersion']}) != notebook metadata ({notebook_version})",
            )

    def test_common_packages_present(self):
        common = self.manifest["commonPackages"]
        for pkg in ("numpy", "pandas", "scikit-learn", "matplotlib", "ipywidgets"):
            self.assertIn(pkg, common)


if __name__ == "__main__":
    unittest.main()
