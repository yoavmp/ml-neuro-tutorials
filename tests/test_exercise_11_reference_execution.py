"""Real-kernel-semantics execution of the WP73 Exercise 11 reference
notebook: a real nilearn stimulus download, a real pretrained ResNet-18
forward pass over every image, and real RSA against the existing neural
RDM.

Expensive (network + CPU CNN inference over ~660 images) -- this is this
exercise's own `expensiveTestFiles` entry in book/config/exercise_manifest.json,
run deliberately rather than on every change, same convention
test_exercise_10_deep_learning_scenarios.py established for Exercise 10.

PyTorch/torchvision/nilearn are deliberately not project requirements
(Exercise 11 is Colab/local-Jupyter-only, installed by the notebook's own
%pip cells there -- see scripts/generate_exercise_11_notebook.py's module
docstring). This test executes cell source directly (no real kernel, no
%pip), so it needs torch/torchvision/nilearn already importable in
whatever environment runs it; skip cleanly rather than fail when they are
not. See WPs/reports/WP73_REPORT.md for the exact environment this was
verified against on this project's own machine (this machine's installed
PyTorch build is numpy-1.x-ABI only and cannot run under this repo's
pinned numpy 2.x -- verified against a dedicated numpy<2 virtual
environment instead; not a defect in the notebook itself).

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_exercise_11_reference_execution.py'
"""

from __future__ import annotations

import contextlib
import io
import time
import unittest
from pathlib import Path

import nbformat

REPO_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_11_reference.ipynb"
PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_11" / "exercise_11_portable.ipynb"

try:
    import nilearn as _nilearn_probe  # noqa: F401
    import torch as _torch_probe  # noqa: F401
    import torchvision as _torchvision_probe  # noqa: F401

    _DEPS_AVAILABLE = True
except ImportError:
    _DEPS_AVAILABLE = False

_SKIP_REASON = (
    "torch/torchvision/nilearn are not all importable in this environment "
    "(none is a project requirement -- see module docstring)"
)

# Two RUN FIRST cells have `%pip install -q ...` magic lines in their
# except-ImportError branch -- valid in a real Colab/Jupyter kernel, not
# valid Python for exec(). This test environment is expected to already
# have every package importable (the same requirement the rest of the
# notebook has); substitute the plain-import equivalent for exactly those
# two cells rather than touching the magic lines.
_CELL_REPLACEMENTS = {
    "wp61-112-stimuli-load": (
        "import nilearn\n"
        "from pathlib import Path\n"
        "from nilearn import datasets as nilearn_datasets\n"
        "_haxby_stimuli = nilearn_datasets.fetch_haxby(subjects=[], fetch_stimuli=True)\n"
        "STIMULI_ROOT = Path(_haxby_stimuli.stimuli['cats'][0]).parent.parent\n"
        "def collect_stimulus_images(root=STIMULI_ROOT):\n"
        "    paths, cats = [], []\n"
        "    for c in CATEGORIES:\n"
        "        if c == SCRAMBLED_CATEGORY:\n"
        "            cat_paths = sorted(root.glob('controls/scrambled_*/*.jpg'))\n"
        "        else:\n"
        "            cat_paths = sorted((root / STIMULUS_DIRNAMES[c]).glob('*.jpg'))\n"
        "        paths.extend(cat_paths)\n"
        "        cats.extend([c] * len(cat_paths))\n"
        "    return paths, cats\n"
        "IMAGE_PATHS, IMAGE_CATEGORIES = collect_stimulus_images()\n"
        "print(f'total stimulus images: {len(IMAGE_PATHS)}')\n"
        "print(pd.Series(IMAGE_CATEGORIES).value_counts().reindex(CATEGORIES))\n"
    ),
    "wp61-607-load-network": (
        "import torch\n"
        "import torchvision\n"
        "import torch.nn as nn\n"
        "from torchvision.models import resnet18, ResNet18_Weights\n"
        "device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')\n"
        "weights = ResNet18_Weights.DEFAULT\n"
        "model = resnet18(weights=weights)\n"
        "model.fc = nn.Identity()\n"
        "model.eval()\n"
        "model.to(device)\n"
        "preprocess = weights.transforms()\n"
        "print('device:', device)\n"
        "print('PyTorch version:', torch.__version__)\n"
    ),
}


def _src(cell) -> str:
    s = cell["source"]
    return "".join(s) if isinstance(s, list) else s


def _execute_notebook(nb) -> tuple[dict, list[tuple[int, str, str]], dict[str, str], dict[str, float]]:
    """Runs every code cell's source in one shared namespace, in order,
    timing each cell. Mirrors test_exercise_10_deep_learning_scenarios.py's
    own `_execute_notebook` exactly (errors collected, never swallowed;
    stdout captured per cell id)."""
    import matplotlib

    matplotlib.use("Agg")  # headless: no display, no GUI event loop

    ns: dict = {}
    errors: list[tuple[int, str, str]] = []
    stdout_by_id: dict[str, str] = {}
    seconds_by_id: dict[str, float] = {}
    for i, cell in enumerate(nb.cells):
        if cell["cell_type"] != "code":
            continue
        cell_id = cell.get("id")
        source = _CELL_REPLACEMENTS.get(cell_id, _src(cell))
        buf = io.StringIO()
        t0 = time.time()
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(source, f"cell_{i}_{cell_id}", "exec"), ns)
        except Exception as exc:  # noqa: BLE001 -- collected, not swallowed
            errors.append((i, cell_id, f"{type(exc).__name__}: {exc}"))
        finally:
            seconds_by_id[cell_id] = time.time() - t0
            stdout_by_id[cell_id] = buf.getvalue()
    return ns, errors, stdout_by_id, seconds_by_id


@unittest.skipUnless(_DEPS_AVAILABLE, _SKIP_REASON)
class ReferenceNotebookExecutesEndToEnd(unittest.TestCase):
    """One real execution, shared by every assertion below (network +
    CNN inference is expensive; pay for it once per test run)."""

    @classmethod
    def setUpClass(cls):
        nb = nbformat.read(REFERENCE_PATH, as_version=4)
        cls.ns, cls.errors, cls.stdout_by_id, cls.seconds_by_id = _execute_notebook(nb)

    def test_no_execution_errors(self):
        self.assertEqual(self.errors, [], self.errors)

    def test_stimulus_image_counts(self):
        image_paths = self.ns["IMAGE_PATHS"]
        image_categories = self.ns["IMAGE_CATEGORIES"]
        self.assertEqual(len(image_paths), len(image_categories))
        self.assertEqual(len(image_paths), 663)
        counts = {c: image_categories.count(c) for c in set(image_categories)}
        self.assertEqual(counts["bottle"], 48)
        self.assertEqual(counts["cat"], 48)
        self.assertEqual(counts["chair"], 48)
        self.assertEqual(counts["face"], 48)
        self.assertEqual(counts["house"], 48)
        self.assertEqual(counts["scissors"], 48)
        self.assertEqual(counts["shoe"], 47)
        self.assertEqual(counts["scrambledpix"], 328)

    def test_embedding_matrix_shape_and_finiteness(self):
        import numpy as np

        embeddings = self.ns["embeddings"]
        self.assertEqual(embeddings.shape, (663, 512))
        self.assertTrue(np.all(np.isfinite(embeddings)))

    def test_category_order_matches_categories(self):
        self.assertEqual(self.ns["CATEGORIES"], [
            "bottle", "cat", "chair", "face", "house", "scissors", "scrambledpix", "shoe",
        ])

    def test_cnn_rdm_well_formed(self):
        import numpy as np

        cnn_rdm = self.ns["cnn_rdm"]
        n = len(self.ns["CATEGORIES"])
        self.assertEqual(cnn_rdm.shape, (n, n))
        self.assertLess(float(np.abs(np.diag(cnn_rdm)).max()), 1e-6)
        self.assertLess(float(np.abs(cnn_rdm - cnn_rdm.T).max()), 1e-6)

    def test_rsa_results_match_measured_values(self):
        # Tolerances are generous (float rounding across machines/BLAS
        # builds), not a hedge against the pipeline being wrong -- see
        # WPs/reports/WP73_REPORT.md for the exact measured values this
        # guards.
        self.assertAlmostEqual(self.ns["face_match_r"], 0.247, delta=0.01)
        self.assertAlmostEqual(self.ns["animacy_match_r"], 0.446, delta=0.01)
        self.assertAlmostEqual(self.ns["cnn_match_r"], 0.411, delta=0.02)

    def test_layer_wise_rsa_results(self):
        layer_match_r = self.ns["_layer_match_r"]
        self.assertEqual(set(layer_match_r), {"layer1", "layer2", "layer3", "layer4"})
        for r in layer_match_r.values():
            self.assertGreaterEqual(r, -1.0)
            self.assertLessEqual(r, 1.0)
        # layer4's pooled RSA result must equal Section 5.2-5.4's own
        # cnn_match_r (same 512-d representation, extracted two ways).
        self.assertAlmostEqual(layer_match_r["layer4"], self.ns["cnn_match_r"], places=6)

    def test_layer4_pooled_embedding_matches_final_fc_identity_embedding(self):
        import numpy as np

        layer4_emb = self.ns["_layer_embeddings"]["layer4"]
        embeddings = self.ns["embeddings"]
        self.assertLess(float(np.abs(layer4_emb - embeddings).max()), 1e-4)

    def test_no_mds_variable_defined(self):
        for name in ("mds", "make_mds", "MDS"):
            self.assertNotIn(name, self.ns)

    def test_cnn_extraction_runtime_reported_separately_from_download(self):
        # "Download" cells (stimuli + pretrained-weight fetch) vs. the
        # pure-inference extraction cell -- reported, not asserted against
        # a hard budget (machine-dependent).
        download_seconds = self.seconds_by_id.get("wp61-112-stimuli-load", 0.0) + self.seconds_by_id.get(
            "wp61-607-load-network", 0.0
        )
        extraction_seconds = self.seconds_by_id.get("wp61-611-extract-blank", 0.0)
        layer_seconds = self.seconds_by_id.get("wp61-627-layer-extract", 0.0)
        print(f"\n[WP73] download-ish cells: {download_seconds:.1f}s")
        print(f"[WP73] 512-d extraction (YOUR CODE cell): {extraction_seconds:.1f}s")
        print(f"[WP73] layer1-4 extraction cell: {layer_seconds:.1f}s")
        self.assertGreaterEqual(extraction_seconds, 0.0)


if __name__ == "__main__":
    unittest.main()
