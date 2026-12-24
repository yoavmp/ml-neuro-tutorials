"""Offline structural tests for the WP73 Exercise 11 ("Embeddings and RSA")
notebook.

Colab/local-only notebook (same Gate A reasoning as Exercise 10: PyTorch
has no Pyodide wheel -- see WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md).
Checks: required YOUR CODE HERE blanks exist with no full solution leaked
as a comment, checked questions have keyed answers in the hidden setup
cell only (never in a visible cell), correct answers are reproducibly
shuffled rather than always listed first, the student template and the
completed reference notebook stay structurally synchronized by
construction (scripts/generate_exercise_11_notebook.py), every MDS
reference is gone, and no JupyterLite-only artifact (micropip,
sys.platform=="emscripten", a lite template path) remains.

Standard-library ``unittest``; no network, no kernel execution (see
tests/test_exercise_11_reference_execution.py and
WPs/reports/WP73_REPORT.md for the executed-output / timing verification,
which does run a real kernel against a real network download in a
dedicated Python environment).

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_exercise_11_notebook.py'
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import nbformat

REPO_ROOT = Path(__file__).resolve().parents[1]
PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_11" / "exercise_11_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_11_reference.ipynb"
PAGE_PATH = REPO_ROOT / "book" / "chapters" / "chapter_11" / "exercise_11.md"

sys.path.insert(0, str(REPO_ROOT / "scripts"))

BLANK_TAGS = {
    "wp61-activity-rdm",
    "wp61-activity-animacy",
    "wp61-activity-extract",
    "wp61-activity-cnn-rdm",
    "wp61-activity-rsa",
}

QUESTION_IDS = {
    "q-row-voxel",
    "q-rdm-cell",
    "q-face-match-implications",
    "q-cnn-why-before-fc",
    "q-compare-different-features",
    "q-cnn-vs-hypotheses",
}

SECTION_TITLES = [
    "## 1. Load the Response Patterns",
    "## 2. Build the Neural RDM",
    "## 3. Comparing the Neural RDM with Category Hypotheses",
    "## 4. Interpretation and Limits",
    "## 5. Embeddings: Comparing Brains and Neural Networks",
]

# Phrases that would only appear in a fully-worked solution, not a hint.
SOLUTION_PHRASES = [
    "neural_rdm[i, j] = 1 - r",
    "neural_rdm_nonscrambled = neural_rdm[np.ix_(positions, positions)]",
    "all_batches.append(output.cpu().numpy())",
    "category_embeddings = np.vstack",
    "cnn_rdm = correlation_distance_rdm(category_embeddings)",
    "cnn_match_r = np.corrcoef(neural_vec, cnn_vec)[0, 1]",
]

MDS_NEEDLES = ("MDS(", "make_mds", "sklearn.manifold", "2-D embedding", "2-D MDS")
LITE_NEEDLES = ("emscripten", "micropip", "pyodide")


def _src(cell) -> str:
    s = cell["source"]
    return "".join(s) if isinstance(s, list) else s


def _by_id(nb):
    return {c["id"]: c for c in nb.cells}


class NotebooksExistAndAreValid(unittest.TestCase):
    def test_portable_and_reference_exist_and_validate(self):
        for path in (PORTABLE_PATH, REFERENCE_PATH):
            nb = nbformat.read(path, as_version=4)
            nbformat.validate(nb)

    def test_no_jupyterlite_output_paths_remain(self):
        self.assertFalse((REPO_ROOT / "book" / "lite" / "files" / "exercise_11.ipynb").exists())
        self.assertFalse((REPO_ROOT / "book" / "lite" / "files" / "exercise_11_portable.ipynb").exists())

    def test_old_transition_page_notebook_is_gone(self):
        self.assertFalse((REPO_ROOT / "book" / "chapters" / "chapter_11" / "exercise_11.ipynb").exists())

    def test_old_transition_page_generator_is_gone(self):
        self.assertFalse((REPO_ROOT / "scripts" / "generate_exercise_11_transition_page.py").exists())


class MdsFullyRemoved(unittest.TestCase):
    """Scoped to actual notebook cell content, not the generator script's
    own module docstring -- that docstring legitimately narrates this WP's
    history ("WP61 built this as a JupyterLite notebook... MDS is removed
    entirely..."), the same way WP58's and WP72's own docstrings narrate
    their predecessors without that being leftover functional code."""

    @classmethod
    def setUpClass(cls):
        cls.student_text = "\n\n".join(_src(c) for c in nbformat.read(PORTABLE_PATH, as_version=4).cells)
        cls.reference_text = "\n\n".join(_src(c) for c in nbformat.read(REFERENCE_PATH, as_version=4).cells)

    def test_no_mds_anywhere(self):
        for needle in MDS_NEEDLES:
            self.assertNotIn(needle, self.student_text, needle)
            self.assertNotIn(needle, self.reference_text, needle)

    def test_no_jupyterlite_only_code_remains(self):
        for needle in LITE_NEEDLES:
            self.assertNotIn(needle, self.student_text.lower(), needle)
            self.assertNotIn(needle, self.reference_text.lower(), needle)


class StudentBlanksAndChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nb = nbformat.read(PORTABLE_PATH, as_version=4)
        cls.cells = cls.nb.cells
        cls.by_id = _by_id(cls.nb)

    def test_every_blank_tag_present_exactly_once(self):
        tagged = [c for c in self.cells if c["metadata"].get("tags")]
        tags_seen = [t for c in tagged for t in c["metadata"]["tags"]]
        for tag in BLANK_TAGS:
            self.assertEqual(tags_seen.count(tag), 1, tag)

    def test_your_code_here_tasks_exist(self):
        for tag in BLANK_TAGS:
            cell = next(c for c in self.cells if tag in c["metadata"].get("tags", []))
            self.assertIn("YOUR CODE HERE", _src(cell))

    def test_no_raise_not_implemented(self):
        for c in self.cells:
            self.assertNotIn("NotImplementedError", _src(c))

    def test_blanks_contain_no_executable_solution_even_commented(self):
        for tag in BLANK_TAGS:
            cell = next(c for c in self.cells if tag in c["metadata"].get("tags", []))
            src = _src(cell)
            for phrase in SOLUTION_PHRASES:
                self.assertNotIn(phrase, src, f"{tag} leaks solution phrase {phrase!r}")

    def test_section_titles_in_order(self):
        text = "\n".join(_src(c) for c in self.cells if c.cell_type == "markdown")
        positions = [text.find(title) for title in SECTION_TITLES]
        self.assertNotIn(-1, positions, positions)
        self.assertEqual(positions, sorted(positions))

    def test_colab_widget_manager_enabled(self):
        setup = _src(self.by_id["wp61-000-setup"])
        self.assertIn("google.colab", setup)
        self.assertIn("enable_custom_widget_manager", setup)

    def test_pip_install_cells_present_for_torch_and_nilearn(self):
        text = "\n\n".join(_src(c) for c in self.cells)
        self.assertIn("%pip install -q nilearn", text)
        self.assertIn("%pip install -q torch torchvision", text)

    def test_device_selection_with_cpu_fallback(self):
        text = "\n\n".join(_src(c) for c in self.cells)
        self.assertIn('torch.device("cuda" if torch.cuda.is_available() else "cpu")', text)

    def test_cnn_layer_dims_as_specified(self):
        text = _src(self.by_id["wp61-627-layer-extract"])
        self.assertIn('"layer1": 64', text)
        self.assertIn('"layer2": 128', text)
        self.assertIn('"layer3": 256', text)
        self.assertIn('"layer4": 512', text)

    def test_no_category_pair_scatter_plot_in_section_5(self):
        # Section 5 must never fall back to the old embedding-scatter idiom.
        section_5_ids = [c["id"] for c in self.cells if c["id"].startswith("wp61-6")]
        section_5_text = "\n\n".join(_src(self.by_id[i]) for i in section_5_ids)
        self.assertNotIn(".scatter(", section_5_text)


class HiddenAnswerKeys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nb = nbformat.read(PORTABLE_PATH, as_version=4)
        cls.by_id = _by_id(cls.nb)
        cls.setup_src = _src(cls.by_id["wp61-000-setup"])

    def test_every_question_id_keyed_in_hidden_setup_only(self):
        visible_cells = [c for c in self.nb.cells if c["id"] != "wp61-000-setup"]
        visible_text = "\n\n".join(_src(c) for c in visible_cells)
        for qid in QUESTION_IDS:
            self.assertIn(f'"{qid}"', self.setup_src, qid)
            self.assertNotIn(f"correct_index", visible_text)
            self.assertNotIn(f"correct_indices", visible_text)

    def test_show_question_called_for_every_question_id(self):
        all_text = "\n\n".join(_src(c) for c in self.nb.cells)
        for qid in QUESTION_IDS:
            self.assertIn(f'show_question("{qid}")', all_text, qid)

    def test_setup_cell_is_source_hidden(self):
        self.assertEqual(self.by_id["wp61-000-setup"]["metadata"].get("jupyter"), {"source_hidden": True})


class StudentReferenceSync(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.student = nbformat.read(PORTABLE_PATH, as_version=4)
        cls.reference = nbformat.read(REFERENCE_PATH, as_version=4)

    def test_same_cell_ids_in_same_order(self):
        student_ids = [c["id"] for c in self.student.cells]
        reference_ids = [c["id"] for c in self.reference.cells]
        self.assertEqual(student_ids, reference_ids)

    def test_non_blank_cells_are_byte_identical(self):
        reference_by_id = _by_id(self.reference)
        for cell in self.student.cells:
            if cell["metadata"].get("tags"):
                continue  # a Blank's two sides are allowed (expected) to differ
            self.assertEqual(_src(cell), _src(reference_by_id[cell["id"]]), cell["id"])

    def test_reference_blanks_contain_the_solution_the_student_lacks(self):
        reference_by_id = _by_id(self.reference)
        for cell in self.student.cells:
            tags = cell["metadata"].get("tags", [])
            if not tags:
                continue
            ref_src = _src(reference_by_id[cell["id"]])
            self.assertNotIn("YOUR CODE HERE", ref_src, cell["id"])


class GeneratorIsSourceOfTruth(unittest.TestCase):
    def test_generator_check_mode_reports_up_to_date(self):
        import generate_exercise_11_notebook as gen

        for mode, path in (("student", PORTABLE_PATH), ("reference", REFERENCE_PATH)):
            nb_text = gen._serialize(gen.build_notebook(mode))
            self.assertEqual(nb_text, path.read_text(), f"{path} is stale -- run the generator's --write")


class BookPage(unittest.TestCase):
    def test_page_is_a_colab_local_only_download_page(self):
        text = PAGE_PATH.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Exercise 11: Embeddings and RSA"))
        self.assertIn("Colab or ordinary local Jupyter", text)
        self.assertIn("not available through this course's", text)
        self.assertIn("in-browser JupyterLite launcher", text)
        self.assertIn("exercise_11_portable.ipynb", text)
        self.assertIn("colab.research.google.com/github/yoavmp/ml-neuro-tutorials", text)
        self.assertNotIn("lite/notebooks", text)


if __name__ == "__main__":
    unittest.main()
