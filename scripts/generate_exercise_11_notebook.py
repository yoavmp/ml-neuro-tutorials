#!/usr/bin/env python3
"""Generate Exercise 11's Colab/local-only notebook and reference copy.

WP61/WP61R/WP61D built and released Exercise 11 ("Embeddings and
Representational Similarity Analysis") as a JupyterLite notebook on real
Haxby et al. (2001) fMRI data: a neural RDM from pairwise correlation
distances between category response patterns, a 2-D MDS embedding of that
RDM, and a comparison against two predeclared category hypotheses. WP72
kept it running across scikit-learn's MDS API change.

**WP73 redesigns this notebook around a second kind of embedding: a real
pretrained CNN's (ResNet-18/ImageNet) representation of the Haxby visual
stimuli**, and migrates the whole exercise to Colab/local-Jupyter-only,
following `scripts/generate_exercise_10_deep_learning_notebook.py`'s own
established pattern (PyTorch has no Pyodide wheel -- WP58's own Gate A
finding, unchanged here). MDS is removed entirely (no `sklearn.manifold`
import, no `make_mds()`, no embedding scatter plot, anywhere in this file
or its outputs). See WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md
for the full work order and its Gate A dataset audit.

**Gate A, in brief (full audit in the WP doc):** the original Haxby visual
stimuli (`nilearn.datasets.fetch_haxby(subjects=[], fetch_stimuli=True)`,
~10 MB, no fMRI) are 400x400 grayscale JPEGs under 7 named directories
(`bottles/cats/chairs/faces/houses/scissors/shoes`, 48 images each except
`shoes` with 47) plus `controls/scrambled_*/` (7 subfolders, 328 images
total). This course's own already-exported neural condition labels are
exactly `bottle, cat, chair, face, house, scissors, scrambledpix, shoe` --
confirming `controls/scrambled_*` (pooled) is the real stimulus source for
the `scrambledpix` condition. All eight categories are therefore kept
throughout, including every CNN comparison -- the spec's 7-category
fallback was not needed.

Section numbering changed by this WP: Section 3 ("A 2-D Embedding of the
RDM", all MDS) is removed outright; the old Section 4 (category
hypotheses) is now Section 3; the old Section 5 (interpretation, plus the
correlation-vs-Euclidean activity, redesigned here with no MDS/scatter) is
now Section 4; a new Section 5 ("Embeddings: Comparing Brains and Neural
Networks") is added. Section 1 gains a stimulus-download step and a
category-image grid. Every RDM heatmap in this notebook (old and new) now
draws thin black borders between cells. Cell ids keep this generator's
original `wp61-*` numbering scheme throughout, including new cells --
`scripts/generate_exercise_10_deep_learning_notebook.py` set this
precedent (WP69's substantial additions to WP58's generator kept the
original `wp58-*` prefix) and this generator follows it rather than mixing
two id schemes in one file.

Outputs:
  book/downloads/chapter_11/exercise_11_portable.ipynb (--student, Colab/local)
  scripts/reference_notebooks/exercise_11_reference.ipynb (--reference)

No JupyterLite output is built by this generator any more (previously
book/lite/files/exercise_11.ipynb and .../exercise_11_portable.ipynb --
both deleted by this WP; book/lite/files/data/haxby_rsa_patterns.csv and
its manifest stay, since load_haxby_rsa_table()'s public-fallback URL
still points at that path for any environment without the sibling file,
Colab included -- unrelated to the Lite kernel itself).

Modes:
  --write   regenerate the selected output(s) on disk.
  --check   regenerate in memory and fail if a committed file is stale.
  --student / --reference / --all (default --all with --write or --check)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_SIDECAR = REPO_ROOT / "book" / "lite" / "files" / "data" / "haxby_rsa_patterns.manifest.json"

PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_11" / "exercise_11_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_11_reference.ipynb"

TEMPLATE_VERSION = 2

KERNELSPEC = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
    "wp61": {"exercise": 11, "templateVersion": TEMPLATE_VERSION, "runtime": "colab-or-local-only"},
}

ANIMATE_CATEGORIES = {"face", "cat"}
SCRAMBLED_CATEGORY = "scrambledpix"
HRF_ONSET_TRS_DROPPED = 2

# nilearn's stimulus directory name for each non-scrambled category (plural
# directory names; the neural condition labels this course already exports
# are singular -- see haxby_rsa_patterns.manifest.json's own "categories").
STIMULUS_DIRNAMES = {
    "bottle": "bottles",
    "cat": "cats",
    "chair": "chairs",
    "face": "faces",
    "house": "houses",
    "scissors": "scissors",
    "shoe": "shoes",
}


def md(source: str, cell_id: str) -> dict:
    c = new_markdown_cell(source.strip() + "\n")
    c["id"] = cell_id
    return c


def code(source: str, cell_id: str, hidden: bool = False) -> dict:
    c = new_code_cell(source.strip() + "\n")
    c["id"] = cell_id
    if hidden:
        c["metadata"]["jupyter"] = {"source_hidden": True}
    return c


class Blank:
    """One YOUR CODE HERE activity: a (starter, solution) pair sharing an id."""

    def __init__(self, student_source: str, reference_source: str, cell_id: str, tags: list[str]):
        self.student_source = student_source
        self.reference_source = reference_source
        self.cell_id = cell_id
        self.tags = tags

    def render(self, mode: str) -> dict:
        source = self.student_source if mode == "student" else self.reference_source
        c = new_code_cell(source.strip() + "\n")
        c["id"] = self.cell_id
        if self.tags:
            c["metadata"]["tags"] = self.tags
        return c


def blank(student_source: str, reference_source: str, cell_id: str, tags: list[str] | None = None) -> Blank:
    return Blank(student_source, reference_source, cell_id, tags or [])


# --- the shared setup cell (hidden; infra, not teaching narrative) --------


def _category_list_literal() -> str:
    sidecar = json.loads(DATA_SIDECAR.read_text())
    cats = sidecar["extraction"]["categories"]
    return "[" + ", ".join(repr(c) for c in cats) + "]"


def _stimulus_dirnames_literal() -> str:
    return "{" + ", ".join(f"{k!r}: {v!r}" for k, v in STIMULUS_DIRNAMES.items()) + "}"


# Duplicates (never imports) generate_exercise_09_notebook.py's setup-cell
# pattern -- each generator module is a self-contained, independently
# regenerable source of truth (WP41 maintainer guide section 4.7).
SETUP_SOURCE_TEMPLATE = '''
import random
import warnings

warnings.filterwarnings("ignore", message=r"The (width|height|x|y) parameter as float was deprecated")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import ipywidgets as widgets
from IPython.display import display, HTML

# Colab serves every ipywidgets activity in this notebook (both carried
# over from before and the two new CNN ones below) through its own custom
# widget manager -- without enabling it, a widget can render as a blank
# box. No-op anywhere else (local Jupyter, or before this cell's own
# first run in Colab itself).
try:
    from google.colab import output as _colab_output

    _colab_output.enable_custom_widget_manager()
except ImportError:
    pass

CATEGORIES = {categories_literal}
STIMULUS_DIRNAMES = {stimulus_dirnames_literal}
SCRAMBLED_CATEGORY = "scrambledpix"

_HAXBY_RSA_FALLBACK_URL = (
    "https://raw.githubusercontent.com/yoavmp/ml-neuro-tutorials/main/"
    "book/lite/files/data/haxby_rsa_patterns.csv"
)


def load_haxby_rsa_table():
    """Return the prepared run x category x voxel table: one row per
    (run, category), one column per retained ventral-temporal (VT) voxel.

    Tries a small same-origin file this notebook ships next to first (a
    full local checkout); falls back to this course's own public copy of
    the same small derived file for a bare downloaded notebook or Colab,
    neither of which has the sibling data file. Both paths return
    identically shaped, identically ordered columns.
    """
    from pathlib import Path

    local_path = Path("data/haxby_rsa_patterns.csv")
    if local_path.exists():
        return pd.read_csv(local_path)
    return pd.read_csv(_HAXBY_RSA_FALLBACK_URL)


def category_patterns_from(frame, voxel_columns):
    """Average each category's voxel pattern across every run in `frame`,
    in CATEGORIES order. Returns an array shaped (len(CATEGORIES), n_voxels).
    """
    return np.vstack([
        frame.loc[frame["category"] == c, voxel_columns].to_numpy().mean(axis=0)
        for c in CATEGORIES
    ])


def upper_triangle(matrix):
    """The strictly-above-diagonal entries of a square matrix, as a 1-D
    array -- used whenever two RDMs (or an RDM and a model RDM) are
    compared, since the diagonal is always 0 by construction and the
    matrix is symmetric, so the lower triangle carries no new information.
    """
    import numpy as np

    n = matrix.shape[0]
    idx = np.triu_indices(n, k=1)
    return matrix[idx]


def draw_rdm(ax, matrix, categories, cmap="viridis", vmin=None, vmax=None, highlight_cells=None):
    """Draws a category x category matrix (an RDM, or a 0/1 model RDM) as
    a pcolormesh grid: explicit cell boundaries, flat shading, and black
    cell edges drawn by pcolormesh itself -- avoids the thin sliver of a
    neighboring cell's color that separately overlaying gridlines on top
    of imshow can leave at a cell boundary. Tick labels are centered on
    their cells; the y-axis matches this notebook's established
    imshow(origin="upper") convention (the first category at the top).
    Returns the QuadMesh (pass to plt.colorbar() exactly like imshow's
    own return value).

    `highlight_cells`, if given, is an iterable of (row, col) index pairs
    outlined in red -- used by the interactive activities' cell
    highlighting; works identically for a 7x7 or an 8x8 matrix."""
    n = len(categories)
    edges = np.arange(n + 1) - 0.5
    mesh = ax.pcolormesh(edges, edges, matrix, cmap=cmap, vmin=vmin, vmax=vmax, shading="flat", edgecolors="black", linewidth=0.6)
    ax.set_xlim(edges[0], edges[-1])
    ax.set_ylim(edges[-1], edges[0])
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(categories, rotation=45, ha="right")
    ax.set_yticklabels(categories)
    ax.set_aspect("equal")
    if highlight_cells:
        import matplotlib.patches as mpatches

        for (r, c) in highlight_cells:
            ax.add_patch(mpatches.Rectangle((c - 0.5, r - 0.5), 1, 1, fill=False, edgecolor="red", linewidth=2.5))
    return mesh


def rdm_is_ready(rdm, n):
    """True if `rdm` looks like a completed n x n RDM -- present, right
    shape, finite, and not a degenerate constant matrix (e.g. still all
    zeros because its blank has not been filled in yet; a constant matrix
    has zero variance, so any correlation against it is NaN). Used before
    computing RSA against `neural_rdm` so an incomplete Section 2 produces
    a friendly message instead of a silent NaN."""
    return (
        rdm is not None
        and getattr(rdm, "shape", None) == (n, n)
        and np.all(np.isfinite(rdm))
        and not np.allclose(rdm, rdm.flat[0])
    )


def correlation_distance_rdm(patterns):
    """Pairwise 1 - Pearson-correlation distance between every row of
    `patterns`. Shared by the neural RDM, the CNN RDM, and every
    layer-wise CNN RDM in Section 5, so the definition of "correlation
    distance" is identical everywhere it is used in this notebook."""
    k = patterns.shape[0]
    out = np.zeros((k, k))
    for i in range(k):
        for j in range(k):
            out[i, j] = 1 - np.corrcoef(patterns[i], patterns[j])[0, 1]
    return out


_QUESTION_CSS = """
<style>
.checked-question .widget-checkbox { width: 100% !important; height: auto !important; }
.checked-question .widget-label-basic {
    width: 100% !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: unset !important;
    height: auto !important;
}
.checked-question .widget-radio-box { width: 100% !important; }
.checked-question .widget-radio-box label {
    width: 100% !important;
    max-width: 100% !important;
    white-space: normal !important;
    height: auto !important;
    box-sizing: border-box;
    padding: 3px 0;
    line-height: 1.3;
}
</style>
"""


def _question_style_widget():
    return widgets.HTML(_QUESTION_CSS, layout=widgets.Layout(height="0px", margin="0px", padding="0px"))


_WIDGET_CONTROL_CSS = """
<style>
.widget-controls-row { flex-wrap: wrap !important; row-gap: 6px; column-gap: 12px; }
.widget-controls-row > * { margin: 2px 10px 2px 0 !important; max-width: 100%; }
.widget-controls-row .widget-label {
    width: auto !important;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: unset !important;
}
.widget-controls-row .widget-dropdown { width: auto !important; }
.widget-controls-row .widget-select-multiple { width: auto !important; }
.widget-controls-row .widget-inline-hbox { width: auto !important; flex-wrap: nowrap; }
</style>
"""


def _widget_control_style_widget():
    return widgets.HTML(_WIDGET_CONTROL_CSS, layout=widgets.Layout(height="0px", margin="0px", padding="0px"))


def controls_row(*widgets_):
    """An HBox of controls that wraps instead of overflowing/overlapping at
    narrow widths, with every description label shown in full."""
    box = widgets.HBox(
        [_widget_control_style_widget(), *widgets_],
        layout=widgets.Layout(width="100%", flex_flow="row wrap"),
    )
    box.add_class("widget-controls-row")
    return box


def make_single_choice_question(prompt, options, correct_index, feedback_correct="Correct.", feedback_incorrect="Not quite -- try again."):
    """A compact single-choice checked question. Returns a widget to display()."""
    radio = widgets.RadioButtons(options=list(options), description="", layout=widgets.Layout(width="100%"))
    button = widgets.Button(description="Check answer", button_style="primary")
    feedback = widgets.Output()

    def _on_click(_button):
        with feedback:
            feedback.clear_output(wait=True)
            print(feedback_correct if radio.index == correct_index else feedback_incorrect)

    button.on_click(_on_click)
    box = widgets.VBox(
        [_question_style_widget(), widgets.HTML(f"<b>{prompt}</b>"), radio, button, feedback],
        layout=widgets.Layout(width="100%"),
    )
    box.add_class("checked-question")
    return box


def make_multi_choice_question(prompt, statements, correct_indices, feedback_correct="Correct."):
    """A "mark all correct answers" checked question: one checkbox per
    short statement; any subset may be selected. Feedback is sensible for a
    fully correct, fully wrong, or partial selection, without
    revealing which specific statements were right or wrong."""
    checkboxes = [
        widgets.Checkbox(value=False, description=s, indent=False, layout=widgets.Layout(width="100%"))
        for s in statements
    ]
    button = widgets.Button(description="Check answers", button_style="primary")
    feedback = widgets.Output()

    def _on_click(_button):
        selected = {i for i, cb in enumerate(checkboxes) if cb.value}
        with feedback:
            feedback.clear_output(wait=True)
            if selected == correct_indices:
                print(feedback_correct)
            else:
                n_right = len(selected & correct_indices)
                n_true = len(correct_indices)
                extra = len(selected - correct_indices)
                missed = len(correct_indices - selected)
                parts = [f"Not quite: {n_right} of {n_true} true statements selected."]
                if extra:
                    parts.append(f"{extra} selected statement(s) are not true.")
                if missed:
                    parts.append(f"{missed} true statement(s) were not selected.")
                print(" ".join(parts))

    button.on_click(_on_click)
    box = widgets.VBox(
        [_question_style_widget(), widgets.HTML(f"<b>{prompt}</b> <i>(mark all that are correct)</i>"), *checkboxes, button, feedback],
        layout=widgets.Layout(width="100%"),
    )
    box.add_class("checked-question")
    return box


# Question content lives here, not in the visible cell that displays it: a
# visible call like show_question("q-rdm-cell") never prints or displays a
# correct_index/correct_indices value. Every option/statement list below is
# written with its correct answer(s) first, for readability -- show_question
# shuffles the DISPLAYED order with a fixed, per-question seed --
# reproducible across runs/reruns of the same cell, but different across
# questions, so correct answers no longer land on the same position every
# time.
_QUESTIONS = {
    "q-row-voxel": dict(
        type="single",
        shuffle_seed=2,
        prompt=(
            "What does one row of the loaded table represent, and what "
            "does one voxel_#### column represent?"
        ),
        options=[
            "One row is a single category's averaged BOLD response pattern from one scanning run; each voxel_#### column is one ventral-temporal voxel's response within that pattern.",
            "One row is a single picture presentation; each voxel_#### column is a single time point (TR) during that presentation.",
            "One row is one scanning run as a whole; each voxel_#### column is a separate stimulus category.",
        ],
        correct_index=0,
        feedback_correct="Correct: this table is already category-level and run-level -- one row per (run, category), one column per retained ventral-temporal voxel.",
    ),
    "q-rdm-cell": dict(
        type="single",
        shuffle_seed=9,
        prompt=(
            "What does one cell of the neural RDM -- say, the cell for "
            "'face' and 'house' -- actually represent?"
        ),
        options=[
            "How dissimilar those two categories' averaged response patterns are, according to whichever distance measure was used -- not a statement about which brain region or mechanism drives that difference.",
            "The probability that a voxel in this ROI responds more strongly to faces than to houses.",
            "The number of voxels that respond differently to faces and houses.",
        ],
        correct_index=0,
        feedback_correct="Correct: an RDM cell is a dissimilarity between two patterns, under one chosen distance measure -- it says nothing by itself about mechanism or which voxels drive it.",
    ),
    "q-face-match-implications": dict(
        type="multi",
        shuffle_seed=18,
        prompt=(
            "This notebook finds a positive correlation between the neural "
            "RDM and the face-vs-other-categories model RDM. Which "
            "statements about what that does and does not establish are true?"
        ),
        statements=[
            "It is consistent with face-related information being present somewhere in this region of interest -- it does not by itself prove the mechanism.",
            "It is a descriptive correlation between two matrices, not a significance-tested or causal claim.",
            "A similar positive correlation could in principle arise from a different underlying representational code that happens to produce a similar RDM pattern.",
            "It proves that specific individual voxels are dedicated exclusively to processing faces.",
            "It confirms the exact anatomical boundary of a 'face area' within this mask.",
            "It is only meaningful if the correlation reaches a statistically significant p-value.",
        ],
        correct_indices={0, 1, 2},
        feedback_correct="Correct: a positive RDM-model correlation is consistent with face-related structure being present, but it is descriptive and non-identifying -- it does not prove a specific mechanism, exclusive voxel tuning, or an exact anatomical boundary, and (as this notebook discusses) a naive p-value here would treat non-independent category pairs as independent observations.",
    ),
    "q-cnn-why-before-fc": dict(
        type="single",
        shuffle_seed=5,
        prompt="Why do we extract the representation before the final classification layer?",
        options=[
            "The classification layer collapses the image down to 1,000 ImageNet class scores -- a much richer 512-dimensional representation exists one step earlier, and nothing about this course's categories requires an ImageNet class label at all.",
            "The final layer's weights are untrained until we fine-tune the network on our own images.",
            "PyTorch does not allow reading any layer's output except the very last one.",
        ],
        correct_index=0,
        feedback_correct="Correct: the 1,000-way classification layer is a bottleneck built for one specific task (ImageNet labels); the 512-dimensional layer just before it keeps far more of the image's learned structure, and we never need an ImageNet class label here -- only a general-purpose representation to compare against the brain.",
    ),
    "q-compare-different-features": dict(
        type="single",
        shuffle_seed=11,
        prompt="Can we compare the neural and CNN representations even though they contain different numbers of features (464 voxels vs. 512 embedding features)?",
        options=[
            "Yes: RSA never compares the raw features directly -- it first reduces each representation to an RDM (a matrix of pairwise distances between categories), and RDMs from different feature spaces are always the same size as long as they describe the same categories.",
            "No: two representations can only be compared if they have exactly the same number of features.",
            "Yes, but only after first reducing both representations to the same number of features with PCA.",
        ],
        correct_index=0,
        feedback_correct="Correct: this is RSA's central trick -- comparing dissimilarity structure (an RDM, sized by the number of categories) rather than comparing features directly (sized by the number of voxels or embedding dimensions), so the two feature spaces never need to match.",
    ),
    "q-cnn-vs-hypotheses": dict(
        type="single",
        shuffle_seed=14,
        prompt=(
            "Suppose the CNN RDM has a higher correlation with the neural "
            "RDM than either theoretical hypothesis. What can we conclude?"
        ),
        options=[
            "The CNN's representation captures some aspect of this region's representational structure that the two tested hypotheses do not -- not that the CNN and the brain compute that structure the same way.",
            "The visual cortex literally implements a ResNet-18-style convolutional architecture.",
            "The face and animacy hypotheses are wrong and should be discarded from neuroscience entirely.",
        ],
        correct_index=0,
        feedback_correct="Correct: a stronger RDM correlation says the CNN's learned structure matches the measured pattern better than these particular hypotheses did -- a result about representational similarity, not a claim that the brain computes it the same way a CNN does, and not a refutation of every other hypothesis never tested here.",
    ),
}


def show_question(question_id):
    q = _QUESTIONS[question_id]
    seed = q["shuffle_seed"]
    if q["type"] == "multi":
        order = list(range(len(q["statements"])))
        random.Random(seed).shuffle(order)
        shuffled_statements = [q["statements"][i] for i in order]
        shuffled_correct = {order.index(i) for i in q["correct_indices"]}
        widget = make_multi_choice_question(
            q["prompt"], shuffled_statements, shuffled_correct, q.get("feedback_correct", "Correct.")
        )
    else:
        order = list(range(len(q["options"])))
        random.Random(seed).shuffle(order)
        shuffled_options = [q["options"][i] for i in order]
        shuffled_correct = order.index(q["correct_index"])
        widget = make_single_choice_question(
            q["prompt"],
            shuffled_options,
            shuffled_correct,
            q.get("feedback_correct", "Correct."),
            q.get("feedback_incorrect", "Not quite -- try again."),
        )
    display(widget)
'''.strip()


def _setup_cell(mode: str) -> dict:
    source = SETUP_SOURCE_TEMPLATE.replace("{categories_literal}", _category_list_literal())
    source = source.replace("{stimulus_dirnames_literal}", _stimulus_dirnames_literal())
    return code(source, "wp61-000-setup", hidden=True)


def _run_first_notice() -> dict:
    return md(
        """
🟦 **RUN FIRST** · One-time setup, collapsed below

**Run the cell below first.** Its code is collapsed (click the `...` to
expand it) because it is one-time setup, not part of the lesson -- but it
still has to run once, before anything else in this notebook, or later
cells will fail with `NameError`. Click it, then press Shift+Enter (or the
Run button), and continue through the notebook in order from there.
""",
        "wp61-000a-run-first",
    )


# --- section builders --------------------------------------------------


def _title_and_overview() -> list[dict]:
    return [
        md("# Exercise 11: Embeddings and Representational Similarity Analysis", "wp61-001-title"),
        md(
            """
## What this notebook covers

This is Exercise 11 of *Machine Learning for Neuroscience*. So far, "data"
in this course has meant tables of numbers -- cortical-thickness measures,
sensor readings. Here, the data is a brain response itself: a pattern of
activity across many voxels, one pattern per stimulus category. The
question this notebook asks is not "can we predict a label from this
pattern," but "how are these patterns related to each other" -- the basic
question **representational similarity analysis (RSA)** answers. Later,
this notebook asks the same question about a second kind of
representation entirely: a pretrained convolutional neural network's.

In this notebook you will:

1. load the prepared run x category x voxel response patterns, and the
   original images participants viewed;
2. build a neural representational dissimilarity matrix (RDM) from
   pairwise correlation distances between category patterns;
3. compare the neural RDM against two predeclared category hypotheses;
4. interpret what these results do, and do not, establish;
5. extract a pretrained CNN's representation of the same images, build its
   own RDM, and compare it to the neural RDM and to both hypotheses.

Written-answer cells (bold questions in a blockquote) are ordinary Markdown:
double-click one to edit it, type your answer, then press Shift+Enter to
render it back.

**This notebook runs in Google Colab or ordinary local Jupyter (Python
3.9 or later) only** -- it uses PyTorch, which has no in-browser build for
this course's JupyterLite platform. Everything it needs (PyTorch,
torchvision, and the Haxby stimulus images) is downloaded by the notebook
itself the first time it runs; no manual setup is required. See
[Introduction](../../intro.md) for general local-Jupyter setup.

**Prerequisites:** Exercise 1 (correlation) and Exercise 8 (PCA and other
dimensionality-reduction methods). Section 5 assumes you have already
completed Exercise 10's own PyTorch forward-pass activity.
""",
            "wp61-002-overview",
        ),
    ]


def _section_1_load() -> list[dict]:
    return [
        md("## 1. Load the Response Patterns", "wp61-101-header"),
        md(
            """
🟦 **RUN FIRST** · Load the Haxby RSA response-pattern table

This notebook uses real functional MRI data from Haxby et al. (2001): while
a participant viewed photographs from 8 categories (faces, cats, houses,
chairs, bottles, scissors, shoes, and scrambled control images), activity
was recorded across the brain. This notebook uses only a **ventral-temporal
(VT) cortex** mask -- a region broadly involved in visual object
recognition.

We load a small, already-prepared part of the dataset: for each of 12
scanning runs and each of 8 categories, one **response pattern** across the
retained VT voxels -- that category's recorded activity, averaged across
its retained time points within the run.

Each loaded row is one (run, category) pattern; each `voxel_####` column is
one VT voxel. These are **category-level** patterns -- the original
picture-by-picture presentation order, and any response to an individual
image, is not recoverable from this export.
""",
            "wp61-102-intro",
        ),
        code(
            """
try:
    haxby_df = load_haxby_rsa_table()
except NameError as exc:
    raise RuntimeError(
        "load_haxby_rsa_table is not defined yet. Run this "
        "notebook's first code cell (collapsed, at the very top, under "
        "'Run the cell below first') before this one, then run this cell again."
    ) from exc

VOXEL_COLUMNS = [c for c in haxby_df.columns if c.startswith("voxel_")]
print(f"table: {haxby_df.shape[0]} rows (12 runs x 8 categories), {len(VOXEL_COLUMNS)} ventral-temporal voxels")
print(f"categories: {CATEGORIES}")
haxby_df.head()
""",
            "wp61-103-load",
        ),
        md(
            """
🟫 **ILLUSTRATE** · One run's response pattern across categories

### What does one response pattern look like?

Here we can see a heatmap of all 8 categories' patterns from a single run
(run 0), one row per category, one column per voxel. No obvious structure
is visible by eye -- the rest of this notebook finds it systematically
instead.
""",
            "wp61-104-heatmap-intro",
        ),
        code(
            """
run0 = haxby_df[haxby_df["run"] == 0].set_index("category").loc[CATEGORIES, VOXEL_COLUMNS]

fig, ax = plt.subplots(figsize=(8, 3.2))
im = ax.imshow(run0.to_numpy(), aspect="auto", cmap="RdBu_r", vmin=-2, vmax=2)
for i in range(1, len(CATEGORIES)):
    ax.axhline(i - 0.5, color="black", linewidth=0.6)
ax.set_yticks(range(len(CATEGORIES)))
ax.set_yticklabels(CATEGORIES)
ax.set_xlabel(f"Ventral-temporal voxel index (0–{len(VOXEL_COLUMNS) - 1}; {len(VOXEL_COLUMNS)} voxels total)")
ax.set_title("Run 0: one response pattern per category")
plt.colorbar(im, ax=ax, label="z-scored response", fraction=0.03, pad=0.02)
plt.tight_layout()
plt.show()
""",
            "wp61-105-heatmap",
        ),
        md("🟨 **QUESTION** · Choose an answer and check it", "wp61-105a-question-label"),
        code(
            """
show_question("q-row-voxel")
""",
            "wp61-106-q-row-voxel",
        ),
        md(
            """
🟦 **RUN FIRST** · Load the visual stimuli

### What did participants actually see?

The patterns above came from real photographs. The cells below download
the **original Haxby et al. (2001) stimulus images** (grayscale
photographs, plus scrambled control images) using `nilearn` -- the same
library used to distribute this dataset's neural data. Passing
`subjects=[]` fetches only the stimulus images, never the (much larger)
raw fMRI scans.
""",
            "wp61-111-stimuli-intro",
        ),
        code(
            """
try:
    import nilearn
except ImportError:
    %pip install -q nilearn
    import nilearn

from pathlib import Path
from nilearn import datasets as nilearn_datasets

# subjects=[] -- stimulus images only, no fMRI data (~10 MB, a few seconds).
_haxby_stimuli = nilearn_datasets.fetch_haxby(subjects=[], fetch_stimuli=True)
STIMULI_ROOT = Path(_haxby_stimuli.stimuli["cats"][0]).parent.parent


def collect_stimulus_images(root=STIMULI_ROOT):
    \"\"\"Every stimulus image's path and category, in CATEGORIES order.
    `scrambledpix` is pooled across all 7 `controls/scrambled_*/`
    subfolders -- that pooled set is the real source for the single
    `scrambledpix` condition used throughout this notebook.\"\"\"
    paths, cats = [], []
    for c in CATEGORIES:
        if c == SCRAMBLED_CATEGORY:
            cat_paths = sorted(root.glob("controls/scrambled_*/*.jpg"))
        else:
            cat_paths = sorted((root / STIMULUS_DIRNAMES[c]).glob("*.jpg"))
        paths.extend(cat_paths)
        cats.extend([c] * len(cat_paths))
    return paths, cats


IMAGE_PATHS, IMAGE_CATEGORIES = collect_stimulus_images()
print(f"total stimulus images: {len(IMAGE_PATHS)}")
print(pd.Series(IMAGE_CATEGORIES).value_counts().reindex(CATEGORIES))
""",
            "wp61-112-stimuli-load",
        ),
        md(
            """
🟫 **ILLUSTRATE** · What did the participants see?

One representative image per category -- the same first (alphabetically)
image file in each category's folder every time this cell runs.

Each category contains several different images. During the experiment,
participants viewed blocks of images from the same category while their
brain activity was recorded.
""",
            "wp61-113-grid-intro",
        ),
        code(
            """
from PIL import Image

fig, axes = plt.subplots(2, 4, figsize=(10, 5.2))
for ax, category in zip(axes.flat, CATEGORIES):
    example_path = next(p for p, c in zip(IMAGE_PATHS, IMAGE_CATEGORIES) if c == category)
    ax.imshow(Image.open(example_path).convert("L"), cmap="gray")
    ax.set_title(category)
    ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout()
plt.show()
""",
            "wp61-114-grid",
        ),
    ]


def _section_2_rdm() -> list[dict]:
    return [
        md("## 2. Build the Neural RDM", "wp61-201-header"),
        md(
            """
🟦 **RUN FIRST** · Average each category's pattern across runs

A **representational dissimilarity matrix (RDM)** summarizes how different
every pair of categories' patterns is, under one chosen distance measure.
This section uses **correlation distance**: `1 - r`, where `r` is the
Pearson correlation between two categories' voxel patterns. Two categories
with highly correlated patterns get a distance near 0; two categories with
unrelated (or oppositely patterned) activity get a distance near 1 (or
above).

First, average each category's pattern across all 12 runs (one row per
category, in `CATEGORIES` order) -- this is given code, since it reuses
only what Section 1 already loaded:
""",
            "wp61-202-intro",
        ),
        code(
            """
CATEGORY_PATTERNS = category_patterns_from(haxby_df, VOXEL_COLUMNS)
print(f"CATEGORY_PATTERNS shape: {CATEGORY_PATTERNS.shape}  (categories x voxels)")
""",
            "wp61-203-category-patterns",
        ),
        md(
            """
🟧 **YOUR CODE** · Build the neural RDM

### Your task: build the neural RDM

Build an 8x8 array `neural_rdm` where `neural_rdm[i, j]` is the correlation
distance (`1 - r`) between `CATEGORY_PATTERNS[i]` and `CATEGORY_PATTERNS[j]`,
for every pair `i, j` in `CATEGORIES` order (including `i == j`, which
should come out essentially 0).
""",
            "wp61-204-instructions",
        ),
        blank(
            """
import numpy as np

n = len(CATEGORIES)
neural_rdm = np.zeros((n, n))

# YOUR CODE HERE
# Hint: loop over every pair (i, j) of row indices into CATEGORY_PATTERNS;
# np.corrcoef(a, b) returns a 2x2 matrix whose off-diagonal entry [0, 1] is
# the Pearson correlation between vectors a and b.
# Example format (not a real result):
# neural_rdm[0, 1] = 0.0
""",
            """
import numpy as np

n = len(CATEGORIES)
neural_rdm = np.zeros((n, n))

for i in range(n):
    for j in range(n):
        r = np.corrcoef(CATEGORY_PATTERNS[i], CATEGORY_PATTERNS[j])[0, 1]
        neural_rdm[i, j] = 1 - r
""",
            "wp61-205-rdm-blank",
            tags=["wp61-activity-rdm"],
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp61-205a-check-label"),
        code(
            """
# Run this to check your neural RDM.
if "neural_rdm" in globals() and not np.allclose(neural_rdm, 0.0):
    problems = []
    if neural_rdm.shape != (len(CATEGORIES), len(CATEGORIES)):
        problems.append(f"shape is {neural_rdm.shape}, expected {(len(CATEGORIES), len(CATEGORIES))}")
    elif not np.all(np.isfinite(neural_rdm)):
        problems.append("neural_rdm contains a non-finite value (NaN or inf)")
    else:
        max_diag = np.abs(np.diag(neural_rdm)).max()
        max_asym = np.abs(neural_rdm - neural_rdm.T).max()
        if max_diag > 1e-6:
            problems.append(f"diagonal should be ~0 (same category vs. itself); largest diagonal value is {max_diag:.4f}")
        if max_asym > 1e-6:
            problems.append(f"matrix should be symmetric; largest |A - A.T]| value is {max_asym:.4f}")
    if problems:
        print("Not quite yet:")
        for p in problems:
            print(f"  - {p}")
    else:
        print("Looks good: neural_rdm is square, finite, symmetric, with a ~0 diagonal.")
        print(f"  distance range: {upper_triangle(neural_rdm).min():.3f} to {upper_triangle(neural_rdm).max():.3f}")
else:
    print("Not complete yet: define neural_rdm above first.")
""",
            "wp61-206-rdm-check",
        ),
        md(
            """
🟫 **ILLUSTRATE** · Heatmap of the neural RDM

### Visualize the neural RDM

Supplied: a heatmap of `neural_rdm`, with both axes labeled by category, in
the same fixed order every time, and thin black borders between cells -- a
graceful fallback message appears if the check above has not passed yet.
""",
            "wp61-207-plot-intro",
        ),
        code(
            """
if "neural_rdm" in globals() and not np.allclose(neural_rdm, 0.0) and neural_rdm.shape == (len(CATEGORIES), len(CATEGORIES)) and np.all(np.isfinite(neural_rdm)):
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    im = draw_rdm(ax, neural_rdm, CATEGORIES, cmap="viridis")
    ax.set_title("Neural RDM (correlation distance)")
    plt.colorbar(im, ax=ax, label="1 - correlation", fraction=0.046, pad=0.04)
    plt.tight_layout()
    plt.show()
else:
    print("Not complete yet: finish the neural_rdm task above first.")
""",
            "wp61-208-plot",
        ),
        md("🟨 **QUESTION** · Choose an answer and check it", "wp61-208a-question-label"),
        code(
            """
show_question("q-rdm-cell")
""",
            "wp61-209-q-rdm-cell",
        ),
        md(
            """
Notice the check cell above verifies `neural_rdm`'s category order against
`CATEGORIES` implicitly, by construction (it is built in that order and
never reordered). That matters for every later comparison in this
notebook: two RDMs can only be compared cell-by-cell if both list
categories in the same order.
""",
            "wp61-210-order-note",
        ),
    ]


def _section_3_model_comparison() -> list[dict]:
    return [
        md("## 3. Comparing the Neural RDM with Category Hypotheses", "wp61-401-header"),
        md(
            """
🟫 **ILLUSTRATE** · Face-vs-other model RDM and its match

A **model RDM** encodes one hypothesis about category structure as 0s and
1s: 0 where the hypothesis treats two categories as the same, 1 where it
treats them as different. Comparing it to the neural RDM (again, upper
triangle to upper triangle) gives a **descriptive correlation** -- how well
that hypothesis matches the measured structure, nothing more.

### Given example: faces vs. every other category

This model RDM says: `face` differs from every other category (distance 1),
and every non-`face` pair is treated as the same (distance 0) under this
hypothesis.
""",
            "wp61-402-face-example-intro",
        ),
        code(
            """
if "neural_rdm" in globals() and not np.allclose(neural_rdm, 0.0):
    face_hypothesis_rdm = np.array([
        [0 if (ci == "face") == (cj == "face") else 1 for cj in CATEGORIES]
        for ci in CATEGORIES
    ])
    face_match_r = np.corrcoef(upper_triangle(neural_rdm), upper_triangle(face_hypothesis_rdm))[0, 1]

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
    draw_rdm(axes[0], face_hypothesis_rdm, CATEGORIES, cmap="Greys")
    axes[0].set_title("Face-vs-other model RDM")
    axes[1].bar(["Face vs. other\\nmodel match"], [face_match_r], color="tab:blue")
    axes[1].set_ylim(-1, 1)
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_ylabel("correlation with neural RDM")
    plt.tight_layout()
    plt.show()
    print(f"face_match_r = {face_match_r:.3f}")
else:
    print("Not complete yet: finish Section 2's neural_rdm task first.")
""",
            "wp61-403-face-example",
        ),
        md(
            """
🟧 **YOUR CODE** · Build the animacy model RDM

### Your task: animate vs. inanimate

Build the same kind of model RDM for an **animacy** hypothesis: `face` and
`cat` are animate; `house`, `chair`, `bottle`, `scissors`, and `shoe` are
inanimate. **Exclude `scrambledpix`** from this comparison entirely --
scrambled control images have no object identity and therefore no
animacy at all, so including them would force an arbitrary animate/
inanimate label onto a category the hypothesis was never meant to describe.

Required outputs:
- `nonscrambled_categories`: `CATEGORIES` with `"scrambledpix"` removed
  (same relative order).
- `animacy_hypothesis_rdm`: a model RDM over `nonscrambled_categories` only
  (0 if both categories are animate or both are inanimate, 1 otherwise).
- `animacy_match_r`: the Pearson correlation between
  `upper_triangle(animacy_hypothesis_rdm)` and the upper triangle of the
  **matching sub-matrix** of `neural_rdm` (the rows/columns for
  `nonscrambled_categories` only, in the same order).
""",
            "wp61-404-instructions",
        ),
        blank(
            """
ANIMATE = {"face", "cat"}

# YOUR CODE HERE
# Hint: build nonscrambled_categories first, then find each of its
# categories' position in CATEGORIES to slice the matching rows/columns out
# of neural_rdm (neural_rdm[np.ix_(positions, positions)] selects exactly
# those rows and columns). Build animacy_hypothesis_rdm the same way the
# face example built face_hypothesis_rdm, just with the ANIMATE set instead.
# Example format (not a real result):
# animacy_match_r = 0.0
""",
            """
ANIMATE = {"face", "cat"}

nonscrambled_categories = [c for c in CATEGORIES if c != "scrambledpix"]
positions = [CATEGORIES.index(c) for c in nonscrambled_categories]
neural_rdm_nonscrambled = neural_rdm[np.ix_(positions, positions)]

animacy_hypothesis_rdm = np.array([
    [0 if (ci in ANIMATE) == (cj in ANIMATE) else 1 for cj in nonscrambled_categories]
    for ci in nonscrambled_categories
])
animacy_match_r = np.corrcoef(
    upper_triangle(neural_rdm_nonscrambled), upper_triangle(animacy_hypothesis_rdm)
)[0, 1]
""",
            "wp61-405-animacy-blank",
            tags=["wp61-activity-animacy"],
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp61-405a-check-label"),
        code(
            """
# Run this to check your animacy comparison.
if all(name in globals() for name in ("nonscrambled_categories", "animacy_hypothesis_rdm", "animacy_match_r")):
    problems = []
    if "scrambledpix" in nonscrambled_categories:
        problems.append("nonscrambled_categories must not include 'scrambledpix'")
    if len(nonscrambled_categories) != len(CATEGORIES) - 1:
        problems.append(f"nonscrambled_categories should have {len(CATEGORIES) - 1} entries, has {len(nonscrambled_categories)}")
    expected_shape = (len(nonscrambled_categories), len(nonscrambled_categories))
    if animacy_hypothesis_rdm.shape != expected_shape:
        problems.append(f"animacy_hypothesis_rdm has shape {animacy_hypothesis_rdm.shape}, expected {expected_shape}")
    elif not set(np.unique(animacy_hypothesis_rdm)) <= {0, 1}:
        problems.append("animacy_hypothesis_rdm should contain only 0s and 1s")
    if not np.isfinite(animacy_match_r) or not (-1.0 <= animacy_match_r <= 1.0):
        problems.append(f"animacy_match_r should be a correlation in [-1, 1]; got {animacy_match_r!r}")
    if problems:
        print("Not quite yet:")
        for p in problems:
            print(f"  - {p}")
    else:
        print(f"Looks good: animacy_match_r = {animacy_match_r:.3f} over {len(nonscrambled_categories)} categories.")
else:
    print("Not complete yet: define nonscrambled_categories, animacy_hypothesis_rdm, and animacy_match_r above first.")
""",
            "wp61-406-animacy-check",
        ),
        md(
            """
🟪 **EXPLORE** · Try your own category grouping

### Interactive activity -- try your own grouping

Below, assign each of the 7 non-scrambled categories to Group A or Group B
(everything not placed in Group A is Group B) and see the resulting
hypothesis RDM and its descriptive correlation with the neural RDM, updated
live as you change the selection.

**This activity is exploration, not an independent test.** Trying different
groupings against the same neural RDM this notebook already computed, and
reporting whichever grouping happens to score highest, would be searching
for a match rather than testing a hypothesis decided in advance -- exactly
the distinction this section's two predeclared hypotheses (face-vs-other,
animate-vs-inanimate) were built to avoid.
""",
            "wp61-407-widget-intro",
        ),
        code(
            """
# ---- "Try your own grouping" -- native interactive activity ----
# Self-contained: works even if the animacy task above was left blank.
_GROUPING_CATEGORIES = [c for c in CATEGORIES if c != "scrambledpix"]
_GROUPING_POSITIONS = [CATEGORIES.index(c) for c in _GROUPING_CATEGORIES]
_GROUPING_NEURAL_SUB_RDM = neural_rdm[np.ix_(_GROUPING_POSITIONS, _GROUPING_POSITIONS)]

_grouping_select = widgets.SelectMultiple(
    options=_GROUPING_CATEGORIES,
    value=("face", "cat"),
    description="Group A members:",
    style={"description_width": "initial"},
    layout=widgets.Layout(width="260px", height="130px"),
)
_grouping_output = widgets.Output()


def _grouping_render(_change=None):
    group_a = set(_grouping_select.value)
    group_b = set(_GROUPING_CATEGORIES) - group_a

    with _grouping_output:
        _grouping_output.clear_output(wait=True)
        if not group_a or not group_b:
            print("Choose at least one category for Group A, and leave at least one out (Group B) -- a group of zero categories has no hypothesis to test.")
            return

        hyp_rdm = np.array([
            [0 if (ci in group_a) == (cj in group_a) else 1 for cj in _GROUPING_CATEGORIES]
            for ci in _GROUPING_CATEGORIES
        ])
        match_r = np.corrcoef(
            upper_triangle(_GROUPING_NEURAL_SUB_RDM), upper_triangle(hyp_rdm)
        )[0, 1]

        fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
        draw_rdm(axes[0], hyp_rdm, _GROUPING_CATEGORIES, cmap="Greys")
        axes[0].set_title(f"Group A: {sorted(group_a)}")
        axes[1].bar(["your grouping"], [match_r], color="tab:orange")
        axes[1].set_ylim(-1, 1)
        axes[1].axhline(0, color="black", linewidth=0.8)
        axes[1].set_ylabel("correlation with neural RDM (descriptive)")
        plt.tight_layout()
        plt.show()
        print(f"Group A = {sorted(group_a)}   Group B = {sorted(group_b)}   match r = {match_r:.3f} (exploratory, not a hypothesis test)")


_grouping_select.observe(_grouping_render, names="value")
display(widgets.VBox([controls_row(_grouping_select), _grouping_output]))
_grouping_render()
""",
            "wp61-408-widget",
        ),
    ]


def _section_4_interpret() -> list[dict]:
    return [
        md("## 4. Interpretation and Limits", "wp61-501-header"),
        md(
            """
A quick summary of what this notebook actually measured:

- The neural RDM's distances ranged from about 0.43 (the most similar pair
  of categories measured) to about 1.12 (the least similar) -- a real
  spread, not a flat, undifferentiated matrix.
- The animate-vs-inanimate hypothesis matched the neural RDM more closely
  than the face-vs-other-categories hypothesis did, in this data. Neither
  result should be read as "proven" -- both are single descriptive
  correlations from one small dataset, one subject, one region of interest.

**Why no p-value is reported here.** A correlation between two RDMs'
upper triangles is computed from `C x (C-1) / 2` pairs built out of only
`C` underlying category patterns (8 here, or 7 once scrambled images are
excluded) -- those pairs share the same handful of underlying patterns, so
they are not independent observations in the sense a p-value calculation
assumes. This notebook reports the correlation itself, descriptively, and
leaves it there -- the same reasoning applies to every correlation in
Section 5 as well.
""",
            "wp61-502-summary",
        ),
        md(
            """
🟨 **QUESTION** · Choose an answer and check it

> **In a few sentences: what would you tell someone who said "this notebook
> proves this brain region has a dedicated face-detector"? What does the
> face-hypothesis result actually support, and what would it take to say
> more than that?**
""",
            "wp61-503-reflection",
        ),
        code(
            """
show_question("q-face-match-implications")
""",
            "wp61-504-q-face-implications",
        ),
        md(
            """
🟪 **EXPLORE** · Correlation distance vs. Euclidean distance

### Interactive activity -- correlation distance vs. Euclidean distance

Everything above used **correlation distance**. Below, two RDMs sit side by
side -- correlation distance (left) and **Euclidean distance** (the
straight-line distance between two voxel-pattern vectors, right) -- each
with its own color scale, since the two measures are not on the same
scale. Pick two categories from the dropdowns below to highlight the
matching cell in both matrices, print both distances, and plot the two
categories' average voxel-response patterns underneath.
""",
            "wp61-505-widget-intro",
        ),
        code(
            """
# ---- "Correlation vs. Euclidean distance" -- native interactive activity ----
from sklearn.metrics import pairwise_distances

_CORR_RDM = correlation_distance_rdm(CATEGORY_PATTERNS)
_EUCL_RDM = pairwise_distances(CATEGORY_PATTERNS, metric="euclidean")

_cat_dd_a = widgets.Dropdown(options=CATEGORIES, value=CATEGORIES[0], description="Category A:", style={"description_width": "initial"})
_cat_dd_b = widgets.Dropdown(options=CATEGORIES, value=CATEGORIES[1], description="Category B:", style={"description_width": "initial"})
_distance_output = widgets.Output()


def _draw_rdm_with_highlight(ax, rdm, title, i, j):
    im = draw_rdm(ax, rdm, CATEGORIES, cmap="viridis", highlight_cells={(i, j), (j, i)})
    ax.set_title(title)
    return im


def _distance_render(_change=None):
    a, b = _cat_dd_a.value, _cat_dd_b.value

    with _distance_output:
        _distance_output.clear_output(wait=True)
        if a == b:
            print("Choose two different categories to compare.")
            return

        i, j = CATEGORIES.index(a), CATEGORIES.index(b)

        fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
        im0 = _draw_rdm_with_highlight(axes[0], _CORR_RDM, "Correlation distance", i, j)
        plt.colorbar(im0, ax=axes[0], fraction=0.046, pad=0.04)
        im1 = _draw_rdm_with_highlight(axes[1], _EUCL_RDM, "Euclidean distance", i, j)
        plt.colorbar(im1, ax=axes[1], fraction=0.046, pad=0.04)
        plt.tight_layout()
        plt.show()
        print(f"{a} vs. {b}:  correlation distance = {_CORR_RDM[i, j]:.3f}   euclidean distance = {_EUCL_RDM[i, j]:.3f}")

        fig2, ax2 = plt.subplots(figsize=(9, 3))
        ax2.plot(CATEGORY_PATTERNS[i], label=a, color="tab:blue", linewidth=1)
        ax2.plot(CATEGORY_PATTERNS[j], label=b, color="tab:orange", linewidth=1)
        ax2.set_xlabel("ventral-temporal voxel index")
        ax2.set_ylabel("z-scored response")
        ax2.set_title(f"Average voxel-response pattern: {a} vs. {b}")
        ax2.legend()
        plt.tight_layout()
        plt.show()


_cat_dd_a.observe(_distance_render, names="value")
_cat_dd_b.observe(_distance_render, names="value")
display(widgets.VBox([controls_row(_cat_dd_a, _cat_dd_b), _distance_output]))
_distance_render()
""",
            "wp61-506-widget",
        ),
        md(
            """
Both distance measures are built from the same underlying patterns, so a
category pair that is far apart under one measure is usually (not always)
far apart under the other too. The key difference: **correlation distance
ignores each pattern's overall scale** -- it only cares about the pattern's
*shape* across voxels -- while **Euclidean distance is sensitive to
magnitude** too, so two patterns with a similar shape but very different
overall activity levels can look closer under correlation distance than
under Euclidean distance. Try two categories with visibly different
average response amplitudes in the pattern plot above and compare how much
each distance changes.
""",
            "wp61-509-distance-note",
        ),
    ]


def _section_5_embeddings() -> list[dict]:
    return [
        # --- 5.1 ---------------------------------------------------------
        md("## 5. Embeddings: Comparing Brains and Neural Networks", "wp61-601-header"),
        md(
            """
### 5.1 What is an embedding?

When a neural network processes an image, its hidden layers transform it
into a numerical representation called an **embedding**. Images that share
features learned by the network may have similar embeddings.

We have already represented each visual category using a pattern of brain
activity. Can we represent the same categories using a trained neural
network and compare the two representations?

We will use **ResNet-18**, a convolutional neural network pretrained on
**ImageNet** (1.2 million photographs, 1,000 object categories) -- not one
we train ourselves. Its architecture, for a single image:

| Stage | Output dimensions |
|---|---|
| Input image | 3 x 224 x 224 |
| Final convolutional feature maps | 512 x 7 x 7 |
| Global average pooling | 512 |
| Classification layer | **removed** |

The classification layer (512 -> 1,000 ImageNet class scores) is removed:
we never need an ImageNet class label here, and the 512-dimensional layer
just before it keeps far more of the image's learned structure than a
1,000-way label would. No additional training is needed either -- we are
not asking the network to learn anything new, only reading out a
representation it already learned from ImageNet.
""",
            "wp61-602-what-is-embedding",
        ),
        md(
            """
🟫 **ILLUSTRATE** · The embedding pipeline

A simple view of the path from image to embedding (no data needed to draw
this -- it is the same for every image).
""",
            "wp61-602a-illustrate-label",
        ),
        code(
            """
fig, ax = plt.subplots(figsize=(10, 2.2))
stages = ["Original\\nimage", "Convolutional\\nlayers", "Global average\\npooling", "512-dimensional\\nembedding"]
x_positions = range(len(stages))
for x, label in zip(x_positions, stages):
    ax.add_patch(plt.Rectangle((x - 0.42, -0.4), 0.84, 0.8, fill=True, facecolor="#e8eef7", edgecolor="black"))
    ax.text(x, 0, label, ha="center", va="center", fontsize=10)
    if x < len(stages) - 1:
        ax.annotate("", xy=(x + 0.58, 0), xytext=(x + 0.42, 0), arrowprops=dict(arrowstyle="->", linewidth=1.5))
ax.set_xlim(-0.6, len(stages) - 0.4)
ax.set_ylim(-0.6, 0.6)
ax.axis("off")
plt.tight_layout()
plt.show()
""",
            "wp61-603-architecture-figure",
        ),
        md("🟨 **QUESTION** · Choose an answer and check it", "wp61-603a-question-label"),
        code(
            """
show_question("q-cnn-why-before-fc")
""",
            "wp61-604-q-cnn-why",
        ),
        # --- 5.2 ---------------------------------------------------------
        md("### 5.2 Extract and inspect CNN embeddings", "wp61-605-header"),
        md(
            """
🟦 **RUN FIRST** · Load the pretrained network
""",
            "wp61-606-load-network-intro",
        ),
        code(
            """
try:
    import torch
    import torchvision
except ImportError:
    %pip install -q torch torchvision
    import torch
    import torchvision

import torch.nn as nn
from torchvision.models import resnet18, ResNet18_Weights

# Run on GPU if one is available (Colab's free tier may or may not give
# you one); this whole pipeline also runs correctly, just more slowly, on
# CPU alone.
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

weights = ResNet18_Weights.DEFAULT
model = resnet18(weights=weights)
model.fc = nn.Identity()  # remove the 1,000-way ImageNet classifier
model.eval()               # inference only -- no training, no dropout/batchnorm updates
model.to(device)

preprocess = weights.transforms()  # the exact resize/crop/normalize ResNet-18 was trained with

print("device:", device)
print("PyTorch version:", torch.__version__)
""",
            "wp61-607-load-network",
        ),
        md(
            """
🟦 **RUN FIRST** · Prepare the images
""",
            "wp61-608-prepare-images-intro",
        ),
        code(
            """
from torch.utils.data import Dataset, DataLoader


class StimulusDataset(Dataset):
    \"\"\"One stimulus image per item, converted from grayscale to 3-channel
    RGB (ResNet-18 expects 3 input channels) and preprocessed exactly as
    its pretrained weights expect. `shuffle=False` below keeps this
    dataset's order identical to IMAGE_PATHS / IMAGE_CATEGORIES, so the
    extracted embeddings stay aligned with their categories by position.\"\"\"

    def __init__(self, paths, transform):
        self.paths = paths
        self.transform = transform

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, idx):
        image = Image.open(self.paths[idx]).convert("RGB")
        return self.transform(image)


stimulus_dataset = StimulusDataset(IMAGE_PATHS, preprocess)
stimulus_loader = DataLoader(stimulus_dataset, batch_size=32, shuffle=False)
print(f"{len(stimulus_dataset)} images in {len(stimulus_loader)} batches of up to 32")
""",
            "wp61-609-prepare-images",
        ),
        md(
            """
🟧 **YOUR CODE** · Extract embeddings

### Your task: run every image through the network

`stimulus_loader` yields one batch of preprocessed images at a time, in
the same order as `IMAGE_CATEGORIES`. For each batch:

1. move it to `device`;
2. pass it through `model` (gradients are not needed -- wrap the loop in
   `with torch.no_grad():`);
3. move the result back to the CPU and convert it to a NumPy array with
   `.cpu().numpy()`, and append it to `all_batches`.

Then combine every batch into one array, `embeddings`, shaped
`(len(IMAGE_PATHS), 512)`.
""",
            "wp61-610-instructions",
        ),
        blank(
            """
all_batches = []

# YOUR CODE HERE
# Hint: disable gradient tracking for the whole loop; inside it, move the
# batch to `device`, pass it through `model`, then move the result back
# to the CPU, convert it to a NumPy array, and append it to all_batches.

embeddings = np.concatenate(all_batches, axis=0) if all_batches else np.zeros((len(IMAGE_PATHS), 512))
""",
            """
all_batches = []

with torch.no_grad():
    for batch in stimulus_loader:
        batch = batch.to(device)
        output = model(batch)
        all_batches.append(output.cpu().numpy())

embeddings = np.concatenate(all_batches, axis=0)
""",
            "wp61-611-extract-blank",
            tags=["wp61-activity-extract"],
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp61-611a-check-label"),
        code(
            """
# Run this to check your extracted embeddings.
if "embeddings" in globals() and isinstance(embeddings, np.ndarray) and embeddings.size:
    problems = []
    expected_shape = (len(IMAGE_PATHS), 512)
    if embeddings.shape != expected_shape:
        problems.append(f"shape is {embeddings.shape}, expected {expected_shape} (one embedding per image, 512 features)")
    elif not np.all(np.isfinite(embeddings)):
        problems.append("embeddings contains a non-finite value (NaN or inf)")
    elif embeddings.std() < 1e-6:
        problems.append("embeddings show almost no variation across images -- check that the forward pass is actually running")
    if problems:
        print("Not quite yet:")
        for p in problems:
            print(f"  - {p}")
    else:
        print(f"Looks good: embeddings has shape {embeddings.shape} ({embeddings.shape[0]} images, {embeddings.shape[1]} features each), all finite.")
else:
    print("Not complete yet: define embeddings above first.")
""",
            "wp61-612-extract-check",
        ),
        md(
            """
🔷 **INSPECT** · What does an embedding look like?
""",
            "wp61-612a-inspect-label",
        ),
        code(
            """
if "embeddings" in globals() and embeddings.shape == (len(IMAGE_PATHS), 512):
    print(f"images: {len(IMAGE_PATHS)}")
    print(pd.Series(IMAGE_CATEGORIES).value_counts().reindex(CATEGORIES))
    print(f"embeddings shape: {embeddings.shape}  (images x features)")
    print("first 3 images, first 6 features:")
    print(np.round(embeddings[:3, :6], 3))

    # Five images per category (deterministic: the first five of each
    # category in IMAGE_PATHS/IMAGE_CATEGORIES order), grouped by category
    # so a reader can see both within-category similarity and
    # between-category differences in the same figure.
    _preview_categories_arr = np.array(IMAGE_CATEGORIES)
    _preview_rows = np.concatenate([np.where(_preview_categories_arr == c)[0][:5] for c in CATEGORIES])
    _preview_embeddings = embeddings[_preview_rows][:, :80]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    im = ax.imshow(_preview_embeddings, aspect="auto", cmap="viridis")
    for i in range(5, len(_preview_rows), 5):
        ax.axhline(i - 0.5, color="black", linewidth=0.8)
    ax.set_yticks([5 * k + 2 for k in range(len(CATEGORIES))])
    ax.set_yticklabels(CATEGORIES)
    ax.set_xlabel("Embedding feature index (first 80 of 512)")
    ax.set_ylabel("Image category")
    ax.set_title("CNN embeddings -- five images per category")
    plt.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    plt.tight_layout()
    plt.show()
else:
    print("Not complete yet: finish the embeddings task above first.")
""",
            "wp61-613-inspect",
        ),
        md(
            """
| | Brain | CNN |
|---|---|---|
| Features | 464 voxels | 512 embedding features |
| Observation | Category within a run | Individual image |
| Aggregation | Average across runs | Average across images |
| Category representation | 8 x 464 | 8 x 512 |
""",
            "wp61-613a-comparison-table",
        ),
        md("🟨 **QUESTION** · Choose an answer and check it", "wp61-613b-question-label"),
        code(
            """
show_question("q-compare-different-features")
""",
            "wp61-614-q-compare",
        ),
        # --- 5.3 ---------------------------------------------------------
        md("### 5.3 Build the CNN RDM", "wp61-615-header"),
        md(
            """
🟧 **YOUR CODE** · Calculate category embeddings and distances

### Your task: build the CNN RDM

1. Calculate the mean embedding for each category across its images.
2. Arrange categories in `CATEGORIES` order (the same order as the neural
   RDM).
3. Calculate correlation distances between **category-average** embeddings
   (not an average of all pairwise image distances).
4. Store the resulting matrix as `cnn_rdm`.
""",
            "wp61-616-instructions",
        ),
        blank(
            """
_image_categories_arr = np.array(IMAGE_CATEGORIES)

# YOUR CODE HERE

# Calculate the average embedding for each category.
# category_embeddings = ...

# Build the CNN dissimilarity matrix.
# cnn_rdm = ...
""",
            """
_image_categories_arr = np.array(IMAGE_CATEGORIES)

category_embeddings = np.vstack([
    embeddings[_image_categories_arr == c].mean(axis=0) for c in CATEGORIES
])

cnn_rdm = correlation_distance_rdm(category_embeddings)
""",
            "wp61-617-cnn-rdm-blank",
            tags=["wp61-activity-cnn-rdm"],
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp61-617a-check-label"),
        code(
            """
# Run this to check your CNN RDM.
if all(name in globals() for name in ("category_embeddings", "cnn_rdm")):
    problems = []
    n = len(CATEGORIES)
    if category_embeddings.shape != (n, 512):
        problems.append(f"category_embeddings has shape {category_embeddings.shape}, expected {(n, 512)}")
    if cnn_rdm.shape != (n, n):
        problems.append(f"cnn_rdm has shape {cnn_rdm.shape}, expected {(n, n)}")
    elif not np.all(np.isfinite(cnn_rdm)):
        problems.append("cnn_rdm contains a non-finite value (NaN or inf)")
    else:
        max_diag = np.abs(np.diag(cnn_rdm)).max()
        max_asym = np.abs(cnn_rdm - cnn_rdm.T).max()
        if max_diag > 1e-6:
            problems.append(f"diagonal should be ~0; largest diagonal value is {max_diag:.4f}")
        if max_asym > 1e-6:
            problems.append(f"matrix should be symmetric; largest |A - A.T]| value is {max_asym:.4f}")
    if problems:
        print("Not quite yet:")
        for p in problems:
            print(f"  - {p}")
    else:
        print("Looks good: cnn_rdm is square, finite, symmetric, with a ~0 diagonal.")
else:
    print("Not complete yet: define category_embeddings and cnn_rdm above first.")
""",
            "wp61-618-cnn-rdm-check",
        ),
        md(
            """
🟫 **ILLUSTRATE** · Compare the two RDMs

Neural RDM (left) and CNN RDM (right), with the same color mapping and
limits and the same thin black borders, so the two are directly
comparable by eye.
""",
            "wp61-619-compare-intro",
        ),
        code(
            """
if "cnn_rdm" in globals() and cnn_rdm.shape == neural_rdm.shape and np.all(np.isfinite(cnn_rdm)):
    shared_vmin = min(neural_rdm.min(), cnn_rdm.min())
    shared_vmax = max(neural_rdm.max(), cnn_rdm.max())

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    for ax, rdm, title in ((axes[0], neural_rdm, "Neural RDM"), (axes[1], cnn_rdm, "CNN RDM (ResNet-18)")):
        im = draw_rdm(ax, rdm, CATEGORIES, cmap="viridis", vmin=shared_vmin, vmax=shared_vmax)
        ax.set_title(title)
    fig.colorbar(im, ax=axes, label="1 - correlation", fraction=0.025, pad=0.02)
    plt.show()
else:
    print("Not complete yet: finish the cnn_rdm task above first.")
""",
            "wp61-620-compare-plot",
        ),
        # --- 5.4 ---------------------------------------------------------
        md("### 5.4 Does the CNN represent categories similarly to the brain?", "wp61-621-header"),
        md(
            """
🟧 **YOUR CODE** · Perform RSA

### Your task: compare the neural and CNN RDMs

1. Extract the upper triangle of each RDM (excluding the diagonal) -- 28
   unique category-pair distances for 8 categories.
2. Calculate the Pearson correlation between the two 28-element vectors.
3. Save the result as `cnn_match_r`.
""",
            "wp61-622-instructions",
        ),
        blank(
            """
# YOUR CODE HERE

# Extract the unique category-pair distances.
# neural_vec = ...
# cnn_vec = ...

# Calculate the correlation between the two vectors.
# cnn_match_r = ...
""",
            """
neural_vec = upper_triangle(neural_rdm)
cnn_vec = upper_triangle(cnn_rdm)
cnn_match_r = np.corrcoef(neural_vec, cnn_vec)[0, 1]
""",
            "wp61-623-rsa-blank",
            tags=["wp61-activity-rsa"],
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp61-623a-check-label"),
        code(
            """
# Run this to check your RSA result.
if all(name in globals() for name in ("neural_vec", "cnn_vec", "cnn_match_r")):
    problems = []
    expected_len = len(CATEGORIES) * (len(CATEGORIES) - 1) // 2
    if len(neural_vec) != expected_len:
        problems.append(f"neural_vec has {len(neural_vec)} entries, expected {expected_len}")
    if len(cnn_vec) != expected_len:
        problems.append(f"cnn_vec has {len(cnn_vec)} entries, expected {expected_len}")
    if not np.isfinite(cnn_match_r) or not (-1.0 <= cnn_match_r <= 1.0):
        problems.append(f"cnn_match_r should be a correlation in [-1, 1]; got {cnn_match_r!r}")
    if problems:
        print("Not quite yet:")
        for p in problems:
            print(f"  - {p}")
    else:
        print(f"Looks good: cnn_match_r = {cnn_match_r:.3f}  ({expected_len} category pairs)")
else:
    print("Not complete yet: define neural_vec, cnn_vec, and cnn_match_r above first.")
""",
            "wp61-624-rsa-check",
        ),
        # --- 5.5 ---------------------------------------------------------
        md("### 5.5 Which CNN layer resembles the brain?", "wp61-625-header"),
        md(
            """
🟪 **EXPLORE** · Compare ResNet-18's layers to the brain

Section 5.3's CNN RDM used the network's final 512-dimensional layer. A
convolutional network builds its representation gradually -- earlier
layers respond to simple local image structure, later layers to more
abstract, object-level structure. Below, four of ResNet-18's stages are
extracted **once**, up front, with global average pooling applied to each:

| Layer | Embedding dimensions |
|---|---|
| `layer1` | 64 |
| `layer2` | 128 |
| `layer3` | 256 |
| `layer4` | 512 |

(`layer4`'s pooled output is exactly the same 512-dimensional embedding
Section 5.2 already extracted -- `model.fc = nn.Identity()` simply skips
the classifier after that same pooling step.) Pick a layer from the
dropdown to see its RDM next to the neural RDM, its RSA correlation, and
how all four layers compare. The **Include scrambled images** checkbox
below switches between the full 8-category comparison and a 7-category
one that excludes `scrambledpix` entirely -- recomputed instantly from the
embeddings already extracted above, never by rerunning the network.
""",
            "wp61-626-layer-intro",
        ),
        code(
            """
# ---- Extract all four layers' pooled representations, once ----
_LAYER_DIMS = {"layer1": 64, "layer2": 128, "layer3": 256, "layer4": 512}
_layer_activations = {}


def _make_hook(name):
    def _hook(_module, _input, output):
        _layer_activations[name] = output.detach()
    return _hook


_hook_handles = [getattr(model, name).register_forward_hook(_make_hook(name)) for name in _LAYER_DIMS]

_layer_embeddings = {name: [] for name in _LAYER_DIMS}
with torch.no_grad():
    for batch in stimulus_loader:
        batch = batch.to(device)
        _ = model(batch)
        for name in _LAYER_DIMS:
            pooled = torch.nn.functional.adaptive_avg_pool2d(_layer_activations[name], 1).flatten(1)
            _layer_embeddings[name].append(pooled.cpu().numpy())

for _handle in _hook_handles:
    _handle.remove()

_layer_embeddings = {name: np.concatenate(v, axis=0) for name, v in _layer_embeddings.items()}

_layer_category_embeddings = {
    name: np.vstack([emb[_image_categories_arr == c].mean(axis=0) for c in CATEGORIES])
    for name, emb in _layer_embeddings.items()
}
_layer_rdms_included = {name: correlation_distance_rdm(ce) for name, ce in _layer_category_embeddings.items()}
_layer_rdms = _layer_rdms_included  # unchanged name, kept for anything referencing the default (8-category) result

# "Exclude scrambled images" variant for the widget's checkbox below --
# reuses the same per-image embeddings above (no CNN inference repeated),
# just averaged over 7 categories instead of 8.
_CATEGORIES_EXCLUDED = [c for c in CATEGORIES if c != "scrambledpix"]
_EXCLUDED_POSITIONS = [CATEGORIES.index(c) for c in _CATEGORIES_EXCLUDED]
_layer_category_embeddings_excluded = {
    name: np.vstack([emb[_image_categories_arr == c].mean(axis=0) for c in _CATEGORIES_EXCLUDED])
    for name, emb in _layer_embeddings.items()
}
_layer_rdms_excluded = {name: correlation_distance_rdm(ce) for name, ce in _layer_category_embeddings_excluded.items()}

# Computed once here, alongside the RDMs above, so the widget below never
# has to decide whether neural_rdm is ready at render time.
_NEURAL_RDM_READY = "neural_rdm" in globals() and rdm_is_ready(neural_rdm, len(CATEGORIES))

if _NEURAL_RDM_READY:
    _neural_rdm_excluded = neural_rdm[np.ix_(_EXCLUDED_POSITIONS, _EXCLUDED_POSITIONS)]
    _layer_match_r_included = {
        name: np.corrcoef(upper_triangle(neural_rdm), upper_triangle(rdm))[0, 1]
        for name, rdm in _layer_rdms_included.items()
    }
    _layer_match_r_excluded = {
        name: np.corrcoef(upper_triangle(_neural_rdm_excluded), upper_triangle(rdm))[0, 1]
        for name, rdm in _layer_rdms_excluded.items()
    }
    _layer_match_r = _layer_match_r_included  # unchanged name, default (8-category) result

    # A single fixed color scale across every RDM this widget can ever
    # show (both settings, all four layers, and the neural RDM) -- so
    # toggling the checkbox or the layer dropdown never changes how a
    # given dissimilarity value is colored.
    _ALL_WIDGET_RDMS = [neural_rdm, _neural_rdm_excluded, *_layer_rdms_included.values(), *_layer_rdms_excluded.values()]
    _LAYER_GLOBAL_VMIN = min(m.min() for m in _ALL_WIDGET_RDMS)
    _LAYER_GLOBAL_VMAX = max(m.max() for m in _ALL_WIDGET_RDMS)

    print("RSA correlation with the neural RDM, by layer (scrambled images included / excluded):")
    for name in _LAYER_DIMS:
        print(f"  {name} (dim={_LAYER_DIMS[name]}): included r = {_layer_match_r_included[name]:.3f}   excluded r = {_layer_match_r_excluded[name]:.3f}")
else:
    _layer_match_r_included = {name: float("nan") for name in _LAYER_DIMS}
    _layer_match_r_excluded = {name: float("nan") for name in _LAYER_DIMS}
    _layer_match_r = _layer_match_r_included
    _LAYER_GLOBAL_VMIN, _LAYER_GLOBAL_VMAX = 0.0, 1.0
    print("Neural RDM not ready yet: complete Section 2's neural_rdm task, then rerun this cell to see real RSA correlations here.")
""",
            "wp61-627-layer-extract",
        ),
        code(
            """
# ---- Layer-comparison widget: looks up the precomputed results above ----
_layer_dd = widgets.Dropdown(
    options=[(f"{name} (dim={dim})", name) for name, dim in _LAYER_DIMS.items()],
    value="layer4",
    description="CNN layer:",
    style={"description_width": "initial"},
)
_include_scrambled_cb = widgets.Checkbox(
    value=True, description="Include scrambled images", indent=False,
)
_layer_output = widgets.Output()


def _layer_render(_change=None):
    name = _layer_dd.value
    include_scrambled = _include_scrambled_cb.value

    with _layer_output:
        _layer_output.clear_output(wait=True)
        if not _NEURAL_RDM_READY:
            print("Neural RDM not ready yet: complete Section 2's neural_rdm task first, then rerun the cell above and this one to compare it against the CNN's layers.")
            return

        if include_scrambled:
            categories, neural_m, rdm, match_r = CATEGORIES, neural_rdm, _layer_rdms_included[name], _layer_match_r_included
        else:
            categories, neural_m, rdm, match_r = _CATEGORIES_EXCLUDED, _neural_rdm_excluded, _layer_rdms_excluded[name], _layer_match_r_excluded
        r = match_r[name]
        n_pairs = len(categories) * (len(categories) - 1) // 2

        fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.2), gridspec_kw={"width_ratios": [1, 1, 1.1]}, constrained_layout=True)
        for ax, m, title in ((axes[0], neural_m, "Neural RDM"), (axes[1], rdm, f"CNN RDM ({name})")):
            im = draw_rdm(ax, m, categories, cmap="viridis", vmin=_LAYER_GLOBAL_VMIN, vmax=_LAYER_GLOBAL_VMAX)
            ax.set_title(title)
        fig.colorbar(im, ax=[axes[0], axes[1]], label="1 - correlation", fraction=0.025, pad=0.02)

        names = list(_LAYER_DIMS)
        values = [match_r[n] for n in names]
        colors = ["tab:orange" if n == name else "tab:blue" for n in names]
        axes[2].bar(names, values, color=colors)
        axes[2].set_ylim(0, 1)
        axes[2].set_ylabel("RSA correlation with neural RDM")
        axes[2].set_title("All four layers")
        plt.show()
        status = "included" if include_scrambled else "excluded"
        print(f"{name}: RSA correlation with the neural RDM = {r:.3f}  (scrambled images {status} -- {len(categories)} categories, {n_pairs} unique pairs)")


_layer_dd.observe(_layer_render, names="value")
_include_scrambled_cb.observe(_layer_render, names="value")
display(widgets.VBox([controls_row(_layer_dd, _include_scrambled_cb), _layer_output]))
_layer_render()
""",
            "wp61-628-layer-widget",
        ),
        md(
            """
Explore before reading on:

- Which layer shows the strongest correspondence with the neural RDM?
- Does correspondence consistently increase with network depth? (Do not
  assume it does -- check the bar chart.)
- Which category relationships change the most across layers?
""",
            "wp61-629-layer-prompts",
        ),
        md(
            """
> **Does excluding scrambled images change which CNN layer best matches
> the neural representation? What does this tell us about the dependence
> of RSA results on stimulus selection?**
""",
            "wp61-629a-reflection",
        ),
        # --- 5.6 ---------------------------------------------------------
        md("### 5.6 Which representation best matches the brain?", "wp61-630-header"),
        md(
            """
The face hypothesis and the CNN's final embedding were each compared
against the neural RDM over all **8** categories (Section 3, Section 5.4);
the animacy hypothesis was compared over only the **7** non-scrambled
categories (Section 3 excludes `scrambledpix` from animacy on its own
conceptual grounds -- a scrambled image has no animacy). Comparing all
three side by side would not be a fair comparison as given: a correlation
over 28 category pairs and a correlation over 21 category pairs are not
computed from the same data, even before considering which specific
pairs differ.

So here, all three are **recalculated over exactly the same 7
non-scrambled categories and the same 21 category pairs** -- the face and
CNN RDMs are restricted to that 7x7 sub-matrix (excluding `scrambledpix`
from both the rows and the columns, the same way Section 3's animacy task
already restricted the neural RDM), and the animacy hypothesis is
naturally already defined only over those 7 categories.
""",
            "wp61-630a-fairness-note",
        ),
        code(
            """
if (
    all(name in globals() for name in ("neural_rdm", "cnn_rdm", "face_hypothesis_rdm", "animacy_hypothesis_rdm"))
    and rdm_is_ready(neural_rdm, len(CATEGORIES))
    and rdm_is_ready(cnn_rdm, len(CATEGORIES))
):
    _FINAL_CATEGORIES = [c for c in CATEGORIES if c != "scrambledpix"]
    _FINAL_POSITIONS = [CATEGORIES.index(c) for c in _FINAL_CATEGORIES]

    # Every RDM below is restricted to the same 7 categories, in the same
    # order -- excluding scrambledpix from both axes of every matrix, so
    # all three correlations come from the same 21 category pairs.
    neural_rdm_7cat = neural_rdm[np.ix_(_FINAL_POSITIONS, _FINAL_POSITIONS)]
    cnn_rdm_7cat = cnn_rdm[np.ix_(_FINAL_POSITIONS, _FINAL_POSITIONS)]
    face_hypothesis_rdm_7cat = face_hypothesis_rdm[np.ix_(_FINAL_POSITIONS, _FINAL_POSITIONS)]
    # animacy_hypothesis_rdm (Section 3) is already defined over exactly
    # these 7 categories, in this same order.

    face_match_r_7cat = np.corrcoef(upper_triangle(neural_rdm_7cat), upper_triangle(face_hypothesis_rdm_7cat))[0, 1]
    animacy_match_r_7cat = np.corrcoef(upper_triangle(neural_rdm_7cat), upper_triangle(animacy_hypothesis_rdm))[0, 1]
    cnn_match_r_7cat = np.corrcoef(upper_triangle(neural_rdm_7cat), upper_triangle(cnn_rdm_7cat))[0, 1]

    _final_labels = ["Face vs. other\\n(hypothesis)", "Animate vs.\\ninanimate (hypothesis)", "ResNet-18\\nfinal embedding"]
    _final_values = [face_match_r_7cat, animacy_match_r_7cat, cnn_match_r_7cat]

    print("All three compared over the same 7 categories, 21 category pairs:")
    print(f"{'Representation':<28} {'RSA correlation with neural RDM':>32}")
    for label, value in zip(["Face vs. other", "Animate vs. inanimate", "ResNet-18 final embedding"], _final_values):
        print(f"{label:<28} {value:>32.3f}")

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(_final_labels, _final_values, color=["tab:blue", "tab:green", "tab:red"])
    ax.set_ylim(-1, 1)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("correlation with neural RDM")
    ax.set_title("Which representation best matches the brain?\\n(7 categories, 21 pairs, for all three)")
    plt.tight_layout()
    plt.show()
else:
    print("Not complete yet: finish Section 2's neural_rdm, Section 3's hypotheses, and Section 5.3/5.4's CNN RDM/RSA tasks first.")
""",
            "wp61-631-final-comparison",
        ),
        md(
            """
🟨 **QUESTION** · Choose an answer and check it

> **Suppose the CNN RDM has a higher correlation with the neural RDM than
> either theoretical hypothesis. What can we conclude?**
""",
            "wp61-631a-reflection",
        ),
        code(
            """
show_question("q-cnn-vs-hypotheses")
""",
            "wp61-632-q-cnn-vs-hypotheses",
        ),
        # --- 5.7 ---------------------------------------------------------
        md("### 5.7 Takeaways", "wp61-633-header"),
        md(
            """
- Embeddings represent complex inputs (like images) as numerical feature
  vectors.
- Different layers of a neural network can represent the same images
  differently -- correspondence with any other representation is not
  guaranteed to increase with depth.
- RSA allows comparison between representations with different
  dimensionalities, by comparing dissimilarity structure (RDMs) instead of
  raw features.
- Representational similarity does not establish identical underlying
  computations -- a CNN and a brain region can produce similar RDMs
  through very different mechanisms.
- Results from one participant and a limited category set should be
  interpreted cautiously.
""",
            "wp61-634-takeaways",
        ),
        md(
            """
### Closing notes

- An RDM is a summary under one chosen distance measure -- not a
  measure-free fact about the brain.
- A model-RDM correlation (whether from a hand-built hypothesis or a CNN
  layer) is descriptive evidence, not a causal or mechanistic claim, and
  not something a naive p-value should be attached to here.
- Comparing representations through RDMs -- rather than their raw features
  -- is what let this notebook compare a 464-voxel brain representation
  and a 512-feature CNN embedding at all.
""",
            "wp61-507-closing",
        ),
    ]


def _build_cells(mode: str) -> list[dict]:
    cells: list[dict] = [_run_first_notice(), _setup_cell(mode)]
    cells += _title_and_overview()
    cells += _section_1_load()

    def render_section(section_items: list) -> list[dict]:
        return [c.render(mode) if isinstance(c, Blank) else c for c in section_items]

    cells += render_section(_section_2_rdm())
    cells += render_section(_section_3_model_comparison())
    cells += _section_4_interpret()
    cells += render_section(_section_5_embeddings())
    return cells


def build_notebook(mode: str) -> nbformat.NotebookNode:
    nb = new_notebook()
    nb["metadata"] = dict(KERNELSPEC)
    nb["cells"] = _build_cells(mode)
    return nb


def _serialize(nb: nbformat.NotebookNode) -> str:
    return nbformat.writes(nb, version=4)


def _write_if_changed(path: Path, text: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() == text:
        return False
    path.write_text(text)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--student", action="store_true")
    parser.add_argument("--reference", action="store_true")
    args = parser.parse_args()
    if args.write == args.check:
        raise SystemExit("exactly one of --write or --check is required")
    do_student = args.student or not args.reference
    do_reference = args.reference or not args.student

    changed: list[str] = []
    stale: list[str] = []

    if do_student:
        nb = build_notebook("student")
        text = _serialize(nb)
        if args.write:
            if _write_if_changed(PORTABLE_PATH, text):
                changed.append(str(PORTABLE_PATH.relative_to(REPO_ROOT)))
        else:
            if not PORTABLE_PATH.exists() or PORTABLE_PATH.read_text() != text:
                stale.append(str(PORTABLE_PATH.relative_to(REPO_ROOT)))

    if do_reference:
        nb = build_notebook("reference")
        text = _serialize(nb)
        if args.write:
            if _write_if_changed(REFERENCE_PATH, text):
                changed.append(str(REFERENCE_PATH.relative_to(REPO_ROOT)))
        else:
            if not REFERENCE_PATH.exists() or REFERENCE_PATH.read_text() != text:
                stale.append(str(REFERENCE_PATH.relative_to(REPO_ROOT)))

    if args.write:
        if changed:
            print("wrote:\n  " + "\n  ".join(changed))
        else:
            print("up to date")
    else:
        if stale:
            raise SystemExit("stale (run --write):\n  " + "\n  ".join(stale))
        print("OK: all requested outputs are up to date")


if __name__ == "__main__":
    main()
