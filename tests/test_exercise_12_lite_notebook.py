"""Offline structural tests for the Exercise 12 notebook (WP75, real ABIDE data).

No kernel execution here -- see tests/test_exercise_12_reference_execution.py
for executed results, repairs, activities, and numerical effects.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_exercise_12_lite_notebook.py'
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

import nbformat

REPO_ROOT = Path(__file__).resolve().parents[1]
LITE_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_12.ipynb"
PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_12" / "exercise_12_portable.ipynb"
LITE_PORTABLE_COPY_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_12_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_12_reference.ipynb"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import generate_exercise_12_notebook as gen  # noqa: E402

HEADINGS = [
    "## What this notebook covers",
    "## 1. Leaky Pipelines",
    "### 1.1 Preprocessing leakage",
    "#### 1.1.1 Fitting the scaler before splitting",
    "#### 1.1.2 Fitting PCA before splitting",
    "#### 1.1.3 Selecting features using validation labels",
    "### 1.2 Target leakage",
    "#### 1.2.1 Including age in X",
    "#### 1.2.2 Including age in PCA",
    "### 1.3 Model selection mistakes",
    "#### 1.3.1 Selecting tree depth by training MSE",
    "#### 1.3.2 Choosing Ridge alpha on the test set",
    "#### 1.3.3 Reporting the winning CV score",
    "## 2. Ignoring Feature Scales",
    "## Closing",
]


class NotebookCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nb = nbformat.read(LITE_PATH, as_version=4)
        cls.cells = cls.nb.cells
        cls.setup = next(c for c in cls.cells if c["id"] == "wp75-000-setup")
        cls.md = "\n\n".join(c["source"] for c in cls.cells if c["cell_type"] == "markdown")
        cls.visible_code = "\n\n".join(c["source"] for c in cls.cells if c["cell_type"] == "code" and c is not cls.setup)


class StudentNotebook(NotebookCase):
    def test_valid_and_generated_files_are_current(self):
        nbformat.validate(self.nb)
        student, reference = gen._serialize("student"), gen._serialize("reference")
        for path in (LITE_PATH, PORTABLE_PATH, LITE_PORTABLE_COPY_PATH):
            self.assertEqual(path.read_text(encoding="utf-8"), student, path)
        self.assertEqual(REFERENCE_PATH.read_text(encoding="utf-8"), reference)

    def test_opening_title_then_callout(self):
        self.assertEqual(self.cells[0]["source"].strip(), "# Exercise 12: Common Mistakes and Pitfalls")
        self.assertEqual(
            self.cells[1]["source"].strip(),
            "> **Every mistake here runs successfully and can produce a plausible score. "
            "We will predict age from ABIDE and change one decision at a time.**",
        )

    def test_headings_are_explicit_and_in_order(self):
        self.assertEqual(re.findall(r"^##+ .+$", self.md, re.MULTILINE), HEADINGS)

    def test_numbered_contents_match_the_numbered_main_sections(self):
        overview = next(c["source"] for c in self.cells if c["id"] == "wp75-003-overview")
        contents = overview.split("For each mistake:")[0]
        self.assertEqual(len(re.findall(r"^\d+\. ", contents, re.MULTILINE)), len(re.findall(r"^## \d", self.md, re.MULTILINE)))

    def test_closing_question(self):
        self.assertIn("> **Which data informed each decision? Is a plausible score enough to trust the workflow?**", self.cells[-1]["source"])

    def test_synthetic_and_removed_topics_are_gone(self):
        text = "\n".join(c["source"] for c in self.cells).lower()
        for needle in (
            "simulat", "synthetic", "make_trials", "voltage", "eeg", "reaction_time", "condition leakage", "participant leakage",
            "familiar", "voxel", "memory score", "noise_multiplier", "neighbor count", "reconstruction", "fill_between",
            "normal(", "majority", "balanced_accuracy", "confusion", "confound", "shortcut", "wp57", "wp74",
        ):
            self.assertNotIn(needle, text)

    def test_only_age_is_the_target_and_only_section_2_uses_demographics(self):
        before = "\n".join(c["source"] for c in self.cells[: next(i for i, c in enumerate(self.cells) if c["id"] == "wp75-200-intro")] if c["cell_type"] == "code" and c is not self.setup)
        for needle in ("SEX", "FIQ", "dropna(subset"):
            self.assertNotIn(needle, before)

    def test_one_graph_per_example(self):
        self.assertEqual(self.visible_code.count("compare_"), 9)
        for needle in ("plt.", "subplots", "explore_"):
            self.assertNotIn(needle, self.visible_code)
        self.assertEqual(self.setup["source"].count("plt.subplots("), 3)  # one axes each
        self.assertNotIn("plt.subplots(1", self.setup["source"])

    def test_student_text_has_no_internal_references(self):
        for needle in ("wp74", "wp75", "scripts/", "cache", "manifest", "artifact"):
            self.assertNotIn(needle, self.md.lower())
        self.assertNotIn("wp75", self.visible_code.lower())

    def test_setup_is_collapsed_and_announced(self):
        i = self.cells.index(self.setup)
        self.assertTrue(self.setup["metadata"]["jupyter"]["source_hidden"])
        self.assertIn("RUN FIRST", self.cells[i - 1]["source"])
        self.assertTrue(all(c["cell_type"] == "markdown" for c in self.cells[:i]))

    def test_every_code_cell_follows_one_label(self):
        labels = ("🟦 **RUN FIRST**", "🟧 **YOUR CODE**", "🟪 **EXPLORE**", "🟨 **QUESTION**", "🟫 **ILLUSTRATE**", "🔷 **INSPECT**")
        for before, cell in zip(self.cells, self.cells[1:]):
            if cell["cell_type"] == "code":
                self.assertEqual(before["cell_type"], "markdown", cell["id"])
                self.assertEqual(sum(before["source"].count(label) for label in labels), 1, cell["id"])

    def test_no_outputs_installs_iframes_or_placeholders(self):
        for c in self.cells:
            self.assertEqual(c.get("outputs", []), [])
        for needle in ("pip install", "<iframe", "NotImplementedError", "..."):
            self.assertNotIn(needle, self.visible_code)

    def test_questions_are_hidden_shuffled_and_all_used(self):
        ids = set(re.findall(r'^    "(q-[a-z-]+)": dict\(', self.setup["source"], re.MULTILINE))
        used = set(re.findall(r'"(q-[a-z-]+)"', self.visible_code))
        self.assertEqual(ids, used)
        self.assertEqual(len(ids), 9)
        self.assertEqual(self.setup["source"].count("shuffle_seed="), 9)
        self.assertNotIn("correct_ind", self.visible_code)


class RepairCells(NotebookCase):
    """The starter is an executable copy of the incorrect example."""

    def test_nine_editable_cells(self):
        tags = [t for c in self.cells for t in c["metadata"].get("tags", [])]
        self.assertEqual(tags, [r.tag for r in gen.REPAIRS])
        self.assertEqual(len(tags), 9)

    def test_starter_copies_the_example_line_for_line(self):
        for repair in gen.REPAIRS:
            i = next(i for i, c in enumerate(self.cells) if repair.tag in c["metadata"].get("tags", []))
            starter = self.cells[i]["source"].strip().splitlines()
            example = next(c for c in self.cells if f"\nmistake_{repair.name} = freeze(" in c["source"])["source"].strip().splitlines()
            with self.subTest(repair.name):
                self.assertEqual(starter[0], "# YOUR CODE HERE — repair the marked line(s)")
                self.assertEqual("\n".join(starter[1:-1]), "\n".join(example).replace(f"\nmistake_{repair.name} =", f"\nyour_{repair.name} ="))
                self.assertTrue(starter[-1].startswith("compare_"))
                self.assertIn("YOUR CODE HERE — repair the marked line(s)", self.cells[i - 1]["source"])

    def test_every_mistake_is_marked_and_bolded(self):
        for repair in gen.REPAIRS:
            with self.subTest(repair.name):
                self.assertEqual(repair.block.count("# ⚠ MISTAKE — "), sum(bad.count("⚠ MISTAKE") for bad in repair.fixes))
                i = next(i for i, c in enumerate(self.cells) if f"\nmistake_{repair.name} = freeze(" in c["source"])
                bold = re.findall(r"\*\*`(.+?)`\*\*", self.cells[i - 1]["source"])
                self.assertTrue(bold)
                marked = "\n".join(line for line in repair.block.splitlines() if "⚠ MISTAKE" in line)
                self.assertTrue(any(b in marked for b in bold), (bold, marked))

    def test_marked_lines_fit_a_classroom_screen(self):
        for repair in gen.REPAIRS:
            for line in repair.block.splitlines():
                if "⚠ MISTAKE" in line:
                    self.assertLessEqual(len(line), 128, line)

    def test_no_solution_line_is_visible_to_students(self):
        for repair in gen.REPAIRS:
            for good in repair.fixes.values():
                for line in good.splitlines():
                    line = line.split("  #")[0].strip()
                    # Those two are the beginning of the incorrect line itself.
                    if len(line) > 1 and line not in ("input_columns = cortical_columns", "input_columns = cortical_subset"):
                        self.assertNotIn(line, "\n".join(c["source"] for c in self.cells), repair.name)

    def test_reference_differs_only_in_the_editable_cells(self):
        reference = nbformat.read(REFERENCE_PATH, as_version=4)
        self.assertEqual([c["id"] for c in self.cells], [c["id"] for c in reference.cells])
        for a, b in zip(self.cells, reference.cells):
            editable = bool(a["metadata"].get("tags"))
            self.assertEqual(a["source"] != b["source"], editable, a["id"])
            if editable:
                self.assertNotIn("MISTAKE", b["source"])
                self.assertNotIn("YOUR CODE HERE", b["source"])


if __name__ == "__main__":
    unittest.main()
