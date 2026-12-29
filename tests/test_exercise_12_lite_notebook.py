"""Offline structural tests for the Exercise 12 notebook (WP74 redesign).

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
    "### How each demonstration works",
    "## 1. Leaky Pipelines",
    "### 1.1 Preprocessing leakage",
    "#### 1.1.1 Fitting a scaler on training and validation rows",
    "#### 1.1.2 Fitting PCA on training and validation rows",
    "#### 1.1.3 Selecting features before cross-validation",
    "### 1.2 Target leakage",
    "#### 1.2.1 Including y directly in X",
    "#### 1.2.2 Including y before PCA",
    "### 1.3 Model selection mistakes",
    "#### 1.3.1 Selecting tree depth by training MSE",
    "#### 1.3.2 Test-set peeking",
    "#### 1.3.3 Reporting the winning CV score as final performance",
    "### 1.4 Participant leakage and the wrong split for the question",
    "#### Repair 1: predicting new participants",
    "#### Repair 2: predicting new conditions",
    "## 2. Ignoring Feature Scale",
    "## Closing",
    "### Your own check",
]


class NotebookCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nb = nbformat.read(LITE_PATH, as_version=4)
        cls.cells = cls.nb.cells
        cls.setup = next(c for c in cls.cells if c["id"] == "wp74-000-setup")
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
        self.assertTrue(
            self.cells[1]["source"].startswith("> **Every mistake in this notebook runs without an error and can produce a plausible result.**")
        )

    def test_headings_are_explicit_and_in_order(self):
        self.assertEqual(re.findall(r"^##+ .+$", self.md, re.MULTILINE), HEADINGS)

    def test_numbered_contents_match_the_numbered_main_sections(self):
        overview = next(c["source"] for c in self.cells if c["id"] == "wp74-003-overview")
        contents = overview.split("### How each")[0]
        self.assertEqual(len(re.findall(r"^\d+\. ", contents, re.MULTILINE)), len(re.findall(r"^## \d", self.md, re.MULTILINE)))

    def test_closing_callout_and_reflection(self):
        self.assertIn("> **Every incorrect example ran successfully and could produce a convincing result.**", self.md)
        self.assertIn("add to your own workflow", self.cells[-1]["source"])

    def test_removed_and_omitted_topics_are_gone(self):
        text = "\n".join(c["source"] for c in self.cells).lower()
        for needle in (
            "majority", "balanced accuracy", "balanced_accuracy", "confusion", "sensitivity", "specificity", "imbalance",
            "q-classifier-metrics", "six cases", "case 1", "case1", "case2", "case5", "a high-accuracy classifier",
            "two components", "one last setting", "confound", "shortcut", "abide", "wp57",
        ):
            self.assertNotIn(needle, text)

    def test_student_text_has_no_internal_references(self):
        for needle in ("wp74", "scripts/", "cache", "manifest", "artifact"):
            self.assertNotIn(needle, self.md.lower())
        self.assertNotIn("wp74", self.visible_code.lower())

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

    def test_simulated_data_is_labeled(self):
        self.assertIn("All data are **simulated**", self.md)

    def test_questions_are_hidden_shuffled_and_all_used(self):
        ids = set(re.findall(r'^    "(q-[a-z-]+)": dict\(', self.setup["source"], re.MULTILINE))
        used = set(re.findall(r'"(q-[a-z-]+)"', self.visible_code))
        self.assertEqual(ids, used)
        self.assertEqual(len(ids), 14)
        self.assertEqual(self.setup["source"].count("shuffle_seed="), 14)
        self.assertNotIn("correct_ind", self.visible_code)


class RepairCells(NotebookCase):
    """The starter is an executable copy of the incorrect example."""

    def test_eleven_editable_cells(self):
        tags = [t for c in self.cells for t in c["metadata"].get("tags", [])]
        self.assertEqual(tags, [r.tag for r in gen.REPAIRS])
        self.assertEqual(len(tags), 11)

    def test_starter_copies_the_example_line_for_line(self):
        for repair in gen.REPAIRS:
            i = next(i for i, c in enumerate(self.cells) if repair.tag in c["metadata"].get("tags", []))
            starter = self.cells[i]["source"].strip().splitlines()
            example = next(c for c in self.cells if f"baseline_{repair.name} = keep_copy(" in c["source"])["source"].strip().splitlines()
            with self.subTest(repair.name):
                self.assertEqual(starter[0], "# YOUR CODE HERE — repair the marked line(s)")
                self.assertEqual(starter[1:-2], example[:-1])
                self.assertEqual(starter[-2], example[-1].replace("baseline_", "your_", 1))
                self.assertTrue(starter[-1].startswith("compare_"))
                self.assertIn("YOUR CODE HERE — repair the marked line(s)", self.cells[i - 1]["source"])

    def test_every_mistake_is_marked_and_bolded(self):
        for repair in gen.REPAIRS:
            with self.subTest(repair.name):
                self.assertEqual(repair.block.count("# ⚠ MISTAKE — "), len(repair.fixes))
                i = next(i for i, c in enumerate(self.cells) if f"baseline_{repair.name} = keep_copy(" in c["source"])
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
                self.assertNotIn(good.split("  #")[0].strip(), self.visible_code + self.md, repair.name)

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
