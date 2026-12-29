"""Offline tests for scripts/export_abide_fiq_lite_data.py (Exercise 12's FIQ file).

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_export_abide_fiq_lite_data.py'
"""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export_abide_fiq_lite_data as export  # noqa: E402


class CommittedArtifact(unittest.TestCase):
    def test_check_mode_passes_including_row_alignment(self):
        out = io.StringIO()
        with redirect_stdout(out):
            export.check()
        self.assertIn("OK", out.getvalue())

    def test_values(self):
        table = pd.read_csv(export.CSV_PATH)
        self.assertEqual(table.shape, (1004, 3))
        self.assertEqual(set(table["sex"]), {1, 2})
        self.assertEqual(table["fiq"].isna().sum(), 96)
        self.assertTrue(table["fiq"].dropna().between(40, 160).all())

    def test_fiq_agrees_with_the_exercise_1_table(self):
        # Every (age, sex, FIQ) triple here must exist in the full phenotype table.
        full = pd.read_csv(export.DATA_DIR / "abide_phenotypes.csv")

        def keys(age, sex, fiq):
            return set(zip(age.round(3), sex.astype(int), fiq.fillna(-1).round(2)))

        table = pd.read_csv(export.CSV_PATH)
        self.assertLessEqual(keys(table["age"], table["sex"], table["fiq"]), keys(full["AGE_AT_SCAN"], full["SEX"], full["FIQ"]))


if __name__ == "__main__":
    unittest.main()
