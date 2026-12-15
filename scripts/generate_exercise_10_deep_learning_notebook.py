#!/usr/bin/env python3
"""Generate Exercise 10's Colab/local-only Deep Learning notebook (WP58/WP69).

**Local-only scope (WP58, revised by WP69):** this is Exercise 10 ("Deep
Learning") built on a feature branch for local author review only. It does
NOT touch book/_toc.yml, book/_config.yml, book/config/exercise_manifest.json,
book/chapters/chapter_10/placeholder.md (the live published stub), or
book/chapters/chapter_10/exercise_10.ipynb (the preserved legacy WP38/WP38R
"Examples and Common Mistakes" notebook) -- that file and its own portable
copy (book/downloads/chapter_10/exercise_10_portable.ipynb) are left
completely untouched, inspectable in the working tree exactly as before
this WP, at their existing paths; this WP's own outputs use different
filenames (exercise_10_deep_learning_portable.ipynb /
exercise_10_deep_learning_reference.ipynb) specifically so there is no
collision or ambiguity between the two. Nothing here is merged, pushed,
built into the Jupyter Book site, or deployed.

**Why this notebook has no JupyterLite template (Gate A finding, WP58):**
this course's actual pinned browser kernel is
jupyterlite-pyodide-kernel==0.8.5, which bundles Pyodide v314.0.5 (Python
3.14.2, wasm32/emscripten). WP58 verified directly against that exact build
(not a generic browser demo): (1) the build's own published lockfile lists
356 packages and does not include torch; (2) a real headless-Chromium
session loaded that exact pyodide.mjs and called
``await micropip.install("torch")``, which failed with
``ValueError: Can't find a pure Python 3 wheel for 'torch'.`` -- PyTorch has
no official wasm32 wheel on PyPI or in Pyodide's package set. So this
notebook is built for Python 3.11+ in Google Colab and ordinary local
Jupyter only. The live book page stays the existing "coming later"
placeholder (book/chapters/chapter_10/placeholder.md, unchanged).

**Data (verified against the real pinned source):** the NeuroHackademy/
Yarkoni ``abide2.tsv`` (pinned commit e4eed3c4daa7f40b0ba931182a8c7e5e691dba6b,
CC-BY-4.0, same source book/config/abide_modeling.json already pins for
Exercises 2-9) carries four structural MRI feature families per participant
-- cortical thickness (fsCT), cortical surface area (fsArea), grey-matter
volume (fsVol), and local gyrification index (fsLGI) -- each a complete,
zero-missing, bilateral 360-column block (180 HCP-MMP1/Glasser ROIs x 2
hemispheres) for all 1,004 participants. This notebook uses all four
families together (1,440 structural predictors). The classification target
is the table's native ``group`` column (autism=1, control=0).

**WP69 revision:** replaces the original [128, 32], no-dropout architecture
with "configuration C" from the exploratory architecture search
(exploratory/exercise_10_architecture_search/REPORT.md) -- a regularized
[64, 32] network (dropout=0.5, lr=0.0003, weight_decay=0.01) -- and adds a
fully implemented "does a larger network perform better?" comparison
section (small [8,4] / medium [64,32] / large [512,128]). See
WPs/WP69_EXERCISE_10_ARCHITECTURE_REGULARIZATION_COMPARISON.md for the full
work order and WPs/reports/WP69_REPORT.md for verification evidence.

Outputs:
  book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb (--student)
  scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb (--reference)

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
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from abide_modeling_data import bundle_columns, MANIFEST  # noqa: E402

PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_10" / "exercise_10_deep_learning_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_10_deep_learning_reference.ipynb"

TEMPLATE_VERSION = 2

KERNELSPEC = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
    "wp58": {"exercise": 10, "templateVersion": TEMPLATE_VERSION, "runtime": "colab-or-local-only"},
}

# -- data source (pinned, same source as book/config/abide_modeling.json) --
BRAIN_TABLE_URL = MANIFEST["source"]["brain_table"]["url"]
BRAIN_TABLE_SHA256 = MANIFEST["source"]["brain_table"]["sha256"]
FEATURE_MEASURES = ["CT", "Area", "Vol", "LGI"]
FEATURE_COLUMNS = bundle_columns("all-eligible", FEATURE_MEASURES, manifest=MANIFEST)
assert len(FEATURE_COLUMNS) == 1440, len(FEATURE_COLUMNS)

# -- split / training constants (every number verified live before writing
# a single cell below -- see WPs/reports/WP69_REPORT.md for the full
# verification transcript) --
SPLIT_1_TEST_SIZE = 0.4  # first cut: 60% train / 40% rest
SPLIT_2_TEST_SIZE = 0.5  # second cut: rest -> 20% val / 20% test
SPLIT_RANDOM_STATE = 42
BATCH_SIZE = 64

# WP69: "configuration C" from the exploratory architecture search --
# exploratory/exercise_10_architecture_search/REPORT.md Section 9 --
# replaces the original [128, 32], no-dropout architecture.
HIDDEN_1 = 64
HIDDEN_2 = 32
DROPOUT = 0.5
LEARNING_RATE = 3e-4
WEIGHT_DECAY = 1e-2
MAX_EPOCHS = 50
PATIENCE = 8
MIN_DELTA = 1e-4
TORCH_SEED = 42
# Chosen by checking validation accuracy/balanced accuracy across a small
# grid (0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1, 3, 10) -- never the test set.
# C=0.003 gave the best validation balanced accuracy (0.598).
LOGREG_C = 0.003

# WP69 comparison architectures (Section "Does a larger network perform
# better?"), same hyperparameters as the medium/main network above.
COMPARISON_ARCHS = [("small", 8, 4), ("medium", HIDDEN_1, HIDDEN_2), ("large", 512, 128)]

EARLIER_EXERCISE_4_ACCURACY = 0.5458  # fsCT-only, 360 features, same group target (scripts/classification_model_audit_result.json)
EARLIER_EXERCISE_4_AUC = 0.5692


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


def _feature_list_literal() -> str:
    lines = ["_FEATURE_COLUMNS = ["]
    for i in range(0, len(FEATURE_COLUMNS), 4):
        chunk = ", ".join(repr(c) for c in FEATURE_COLUMNS[i : i + 4])
        lines.append(f"    {chunk},")
    lines.append("]")
    return "\n".join(lines)


SETUP_SOURCE_TEMPLATE = '''
import hashlib
import io
import random
import time
import urllib.request
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import ipywidgets as widgets
from IPython.display import display

warnings.filterwarnings("ignore", message=r"The (width|height|x|y) parameter as float was deprecated")

{features_literal}

_ABIDE2_TSV_URL = {brain_table_url!r}
_ABIDE2_TSV_SHA256 = {brain_table_sha256!r}


def load_abide_structural_table():
    """Fetch the pinned ABIDE-II structural table (network required) and
    return a DataFrame with the 1,440 structural predictors (cortical
    thickness, surface area, grey-matter volume, local gyrification index)
    plus "group" (1=autism, 2=control). Verifies the download's SHA-256
    against the pinned value before using it -- this is the same source
    book/config/abide_modeling.json already pins for Exercises 2-9, just
    with three more feature families included.
    """
    with urllib.request.urlopen(_ABIDE2_TSV_URL, timeout=180) as response:
        raw = response.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != _ABIDE2_TSV_SHA256:
        raise RuntimeError(
            f"downloaded abide2.tsv sha256 {{digest}} does not match the pinned "
            f"{{_ABIDE2_TSV_SHA256}}. Refusing to use unexpected bytes."
        )
    table = pd.read_csv(io.BytesIO(raw), sep="\\t")
    table = table.loc[:, [c for c in table.columns if not str(c).startswith("Unnamed")]]
    return table[_FEATURE_COLUMNS + ["group"]].reset_index(drop=True)


_QUESTION_CSS = """
<style>
.checked-question .widget-radio-box {{ width: 100% !important; }}
.checked-question .widget-radio-box label {{
    width: 100% !important;
    max-width: 100% !important;
    white-space: normal !important;
    height: auto !important;
    box-sizing: border-box;
    padding: 3px 0;
    line-height: 1.3;
}}
</style>
"""


def _question_style_widget():
    return widgets.HTML(_QUESTION_CSS, layout=widgets.Layout(height="0px", margin="0px", padding="0px"))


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
        [_question_style_widget(), widgets.HTML(f"<b>{{prompt}}</b>"), radio, button, feedback],
        layout=widgets.Layout(width="100%"),
    )
    box.add_class("checked-question")
    return box


# --- consistent colors across every figure in this notebook ---------------
_COLOR_TRAIN = "#2a78d6"    # blue   -- training loss/accuracy, everywhere
_COLOR_VAL = "#eb6834"      # orange -- validation loss/accuracy, everywhere
_COLOR_SMALL = "#1baf7a"    # aqua   -- the small [8, 4] comparison network
_COLOR_MEDIUM = "#4a3aa7"   # violet -- the medium [64, 32] network (== the network trained and tested earlier)
_COLOR_LARGE = "#e34948"    # red    -- the large [512, 128] comparison network
_COLOR_DUMMY = "#9a9890"    # gray   -- the majority-class baseline
_COLOR_LOGREG = "#eda100"   # yellow -- the logistic-regression baseline
_COLOR_NETWORK = _COLOR_MEDIUM  # the trained medium network, in the final comparison

_ARCH_COLORS = {{"small": _COLOR_SMALL, "medium": _COLOR_MEDIUM, "large": _COLOR_LARGE}}


def plot_training_curves(train_losses, val_losses, train_accs, val_accs, best_epoch, patience, stopped_epoch=None):
    """Panel A: training/validation BCE loss. Panel B: training/validation
    accuracy. Both mark the epoch selected by the early-stopping rule."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    epochs = list(range(1, len(train_losses) + 1))

    ax = axes[0]
    ax.plot(epochs, train_losses, label="training loss", color=_COLOR_TRAIN, marker="o", markersize=3)
    ax.plot(epochs, val_losses, label="validation loss", color=_COLOR_VAL, marker="o", markersize=3)
    patience_end = min(best_epoch + patience, len(train_losses))
    ax.axvspan(best_epoch, patience_end, color="0.85", alpha=0.6, label=f"patience window ({{patience}} epochs)", zorder=0)
    ax.axvline(best_epoch, color="0.3", linestyle="--", linewidth=1, label=f"best epoch ({{best_epoch}})")
    ax.scatter([best_epoch], [val_losses[best_epoch - 1]], color=_COLOR_VAL, s=70, zorder=5, edgecolor="black", linewidth=0.8)
    if stopped_epoch is not None and stopped_epoch <= len(train_losses):
        ax.axvline(stopped_epoch, color="0.1", linestyle=":", linewidth=1.5, label=f"stopped (epoch {{stopped_epoch}})")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("BCEWithLogitsLoss")
    ax.set_title("Loss")
    ax.legend(fontsize=8, loc="best")

    ax2 = axes[1]
    ax2.plot(epochs, [a * 100 for a in train_accs], label="training accuracy", color=_COLOR_TRAIN, marker="o", markersize=3)
    ax2.plot(epochs, [a * 100 for a in val_accs], label="validation accuracy", color=_COLOR_VAL, marker="o", markersize=3)
    ax2.axvline(best_epoch, color="0.3", linestyle="--", linewidth=1)
    ax2.axhline(50, color="0.5", linestyle="--", linewidth=1, label="chance (50%)")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Accuracy (%)")
    ax2.set_title("Accuracy")
    ax2.set_ylim(0, 100)
    ax2.legend(fontsize=8, loc="best")

    fig.tight_layout()
    return fig, axes


def prereqs_ready(names):
    """True if every name in `names` exists in the notebook's namespace
    and is neither the YOUR CODE HERE placeholder (Ellipsis) nor an
    earlier RUN FIRST cell's own "nothing to show yet" sentinel (None,
    set by that cell itself when ITS OWN prerequisites were not ready).
    Used by every CHECK/ILLUSTRATE/RUN FIRST cell below that depends on
    an earlier student blank, so an unfinished assignment prints one
    clear, specific message naming what to complete, instead of letting
    the underlying AttributeError/TypeError reach the student as a raw
    traceback."""
    for name in names:
        value = globals().get(name, Ellipsis)
        if value is Ellipsis or value is None:
            return False
    return True


def confusion_counts(y_true, y_pred):
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    return tn, fp, fn, tp


def classification_report_row(name, y_true, probs):
    from sklearn.metrics import accuracy_score, balanced_accuracy_score, roc_auc_score

    pred = (np.asarray(probs) >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_counts(y_true, pred)
    sensitivity = tp / (tp + fn) if (tp + fn) else float("nan")
    specificity = tn / (tn + fp) if (tn + fp) else float("nan")
    try:
        auc = roc_auc_score(y_true, probs)
    except ValueError:
        auc = float("nan")
    return {{
        "model": name,
        "accuracy": accuracy_score(y_true, pred),
        "balanced_accuracy": balanced_accuracy_score(y_true, pred),
        "sensitivity": sensitivity,
        "specificity": specificity,
        "roc_auc": auc,
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
    }}


def plot_confusion_matrices(probs_list, y_true, titles):
    """A row of confusion matrices, one per model, sharing class ordering
    (Control, Autism) and color scale."""
    y_true_arr = np.asarray(y_true).astype(int)
    matrices = []
    for probs in probs_list:
        pred = (np.asarray(probs) >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_counts(y_true_arr, pred)
        matrices.append(np.array([[tn, fp], [fn, tp]]))
    vmax = max(m.max() for m in matrices)

    fig, axes = plt.subplots(1, len(matrices), figsize=(4 * len(matrices), 4))
    if len(matrices) == 1:
        axes = [axes]
    for ax, title, mat in zip(axes, titles, matrices):
        ax.imshow(mat, cmap="Blues", vmin=0, vmax=vmax)
        for (i, j), v in np.ndenumerate(mat):
            ax.text(j, i, str(v), ha="center", va="center", fontsize=13,
                     color="white" if v > vmax / 2 else "black")
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Control", "Autism"])
        ax.set_yticks([0, 1]); ax.set_yticklabels(["Control", "Autism"])
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_title(title, fontsize=10)
    fig.tight_layout()
    return fig, axes


def plot_final_comparison_bar(comparison_table, color_map):
    """Grouped bar chart of accuracy / balanced accuracy / ROC-AUC per
    model, with numeric annotations and a labeled chance line."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    metrics_to_plot = ["accuracy", "balanced_accuracy", "roc_auc"]
    x = np.arange(len(comparison_table))
    width = 0.25
    for i, metric in enumerate(metrics_to_plot):
        offs = x + i * width
        values = comparison_table[metric].to_numpy()
        colors = [color_map.get(name, "0.6") for name in comparison_table.index]
        bars = ax.bar(offs, values, width, label=metric, color=colors, alpha=1.0 - 0.0,
                       edgecolor="white", linewidth=0.6)
        # Shade by metric within each model's color so the three bars per
        # model are distinguishable while the model identity stays color-coded.
        for b in bars:
            b.set_alpha([1.0, 0.72, 0.48][i])
        for xv, v in zip(offs, values):
            ax.text(xv, v + 0.015, f"{{v:.2f}}", ha="center", fontsize=7)
    ax.axhline(0.5, color="0.3", linestyle="--", linewidth=1, label="chance (0.5)")
    ax.set_xticks(x + width)
    ax.set_xticklabels(comparison_table.index, rotation=15, ha="right")
    ax.set_ylim(0, 1.08)
    ax.set_title("Test-set comparison (evaluated once)")
    handles = [plt.Rectangle((0, 0), 1, 1, color="0.4", alpha=a) for a in (1.0, 0.72, 0.48)]
    handles.append(plt.Line2D([0], [0], color="0.3", linestyle="--"))
    ax.legend(handles, metrics_to_plot + ["chance (0.5)"], fontsize=8)
    fig.tight_layout()
    return fig, ax


# --- dropout and parameter-count helpers (Section 3) -----------------------


def parameter_table(input_dim, hidden1, hidden2):
    """Layer-by-layer weight/bias/parameter counts for
    input_dim -> hidden1 -> hidden2 -> 1, and the formula
    parameters = (input_units * output_units) + output_units."""
    layers = [
        ("fc1  (input -> hidden1)", input_dim, hidden1),
        ("fc2  (hidden1 -> hidden2)", hidden1, hidden2),
        ("fc3  (hidden2 -> output)", hidden2, 1),
    ]
    rows = []
    total = 0
    for name, n_in, n_out in layers:
        n_weights = n_in * n_out
        n_biases = n_out
        n_params = n_weights + n_biases
        total += n_params
        rows.append({{
            "layer": name, "input_dim": n_in, "output_dim": n_out,
            "weights": n_weights, "biases": n_biases, "parameters": n_params,
        }})
    return pd.DataFrame(rows).set_index("layer"), total


def illustrate_dropout(input_dim, hidden1, hidden2, dropout_p, seed=0):
    """A simplified diagram (representative neurons, not all input_dim
    of them) of the same network during training (a dropout_p fraction of
    hidden units drawn inactive) and evaluation (all hidden units active)."""
    rng = np.random.default_rng(seed)
    draw_in, draw_h1, draw_h2, draw_out = 6, 10, 7, 1
    layer_draw = [draw_in, draw_h1, draw_h2, draw_out]
    layer_labels = [f"input\\n({{input_dim}} total)", f"hidden 1\\n({{hidden1}} total)",
                     f"hidden 2\\n({{hidden2}} total)", "output"]

    inactive_h1 = rng.random(draw_h1) < dropout_p
    inactive_h2 = rng.random(draw_h2) < dropout_p

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, is_training in zip(axes, [True, False]):
        for layer_idx, n in enumerate(layer_draw):
            ys = np.linspace(-1, 1, n) if n > 1 else np.array([0.0])
            for y_idx, y in enumerate(ys):
                active = True
                if is_training and layer_idx == 1:
                    active = not inactive_h1[y_idx]
                elif is_training and layer_idx == 2:
                    active = not inactive_h2[y_idx]
                color = _COLOR_TRAIN if active else "0.85"
                edge = "black" if active else "0.6"
                ax.scatter([layer_idx], [y], s=220, color=color, edgecolor=edge, linewidth=1.1, zorder=3)
                if not active:
                    ax.scatter([layer_idx], [y], s=70, color="white", marker="x", zorder=4)
        ax.set_xticks(range(len(layer_draw)))
        ax.set_xticklabels(layer_labels, fontsize=9)
        ax.set_yticks([])
        ax.set_xlim(-0.5, len(layer_draw) - 0.5)
        ax.set_ylim(-1.3, 1.3)
        for spine in ax.spines.values():
            spine.set_visible(False)
        title = "Training (model.train()): dropout active" if is_training else "Evaluation (model.eval()): dropout off"
        ax.set_title(title, fontsize=10)
    fig.suptitle(f"A dropout={{dropout_p}} network: inactive units during training are crossed out", y=1.04)
    fig.tight_layout()
    return fig, axes


# --- "does a larger network perform better?" comparison (Section 5) --------


def run_comparison_architecture(model_cls, hidden1, hidden2, dropout_p, lr, weight_decay, seed,
                                 max_epochs, patience, min_delta, batch_size,
                                 train_dataset, train_eval_loader, val_loader, input_dim,
                                 train_fn, eval_fn):
    """Trains one architecture for the full max_epochs (never stopping
    early), using a fresh model/optimizer and a dedicated, identically
    seeded DataLoader generator -- so the SAME recipe used here, with
    hidden1/hidden2 matching the main network, reproduces the main
    training run's trajectory epoch for epoch, up to wherever the main
    run's own early stopping ends it. Returns the complete history plus
    the epoch of minimum validation loss, the early-stopping-selected
    checkpoint, and the epoch at which early stopping would have
    terminated training (if any)."""
    from sklearn.metrics import roc_auc_score

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    model = model_cls(input_dim, hidden1, hidden2, dropout_p)
    loss_fn = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)

    generator = torch.Generator()
    generator.manual_seed(seed)
    train_loader = torch.utils.data.DataLoader(
        train_dataset, batch_size=batch_size, shuffle=True, generator=generator
    )

    history = {{"train_loss": [], "val_loss": [], "train_acc": [], "val_acc": [], "val_roc_auc": []}}
    best_val_loss = float("inf")
    best_epoch = 0
    epochs_no_improve = 0
    stopped_epoch = None

    t0 = time.perf_counter()
    for epoch in range(max_epochs):
        train_fn(model, train_loader, optimizer, loss_fn)
        train_loss, train_probs, train_targets = eval_fn(model, train_eval_loader, loss_fn)
        val_loss, val_probs, val_targets = eval_fn(model, val_loader, loss_fn)
        history["train_loss"].append(train_loss)
        history["val_loss"].append(val_loss)
        history["train_acc"].append(float(((train_probs >= 0.5) == train_targets).mean()))
        history["val_acc"].append(float(((val_probs >= 0.5) == val_targets).mean()))
        try:
            history["val_roc_auc"].append(float(roc_auc_score(val_targets, val_probs)))
        except ValueError:
            history["val_roc_auc"].append(float("nan"))

        if val_loss < best_val_loss - min_delta:
            best_val_loss = val_loss
            best_epoch = epoch
            epochs_no_improve = 0
        else:
            epochs_no_improve += 1
        if epochs_no_improve >= patience and stopped_epoch is None:
            stopped_epoch = epoch + 1  # where early stopping WOULD have fired; training continues regardless
    train_seconds = time.perf_counter() - t0

    n_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return {{
        "hidden1": hidden1, "hidden2": hidden2, "n_params": n_params,
        "best_epoch": best_epoch + 1, "best_val_loss": best_val_loss,
        "stopped_epoch": stopped_epoch, "train_seconds": train_seconds,
        **history,
    }}


def architecture_diagram(results, order, input_dim):
    """Figure 1: a compact diagram of each architecture, representative
    neurons only (never all input_dim of them), visually distinguishable
    by width."""
    fig, axes = plt.subplots(1, len(order), figsize=(4.2 * len(order), 4))
    for ax, label in zip(axes, order):
        r = results[label]
        h1, h2, n_params = r["hidden1"], r["hidden2"], r["n_params"]
        color = _ARCH_COLORS[label]
        layer_sizes = [input_dim, h1, h2, 1]
        layer_labels = [f"input\\n{{input_dim}}", f"hidden 1\\n{{h1}}", f"hidden 2\\n{{h2}}", "output\\n1"]
        for x, n in enumerate(layer_sizes):
            n_draw = max(2, min(14, round(n / 8))) if n > 1 else 1
            ys = np.linspace(-1, 1, n_draw) if n_draw > 1 else np.array([0.0])
            size = 90 if n <= 32 else (55 if n <= 256 else 30)
            ax.scatter([x] * len(ys), ys, s=size, color=color, zorder=3)
        ax.set_xticks(range(len(layer_sizes)))
        ax.set_xticklabels(layer_labels, fontsize=8)
        ax.set_yticks([])
        ax.set_xlim(-0.5, len(layer_sizes) - 0.5)
        ax.set_ylim(-1.3, 1.3)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(f"{{label.capitalize()}}\\n{{n_params:,}} parameters", fontsize=10, color=color)
    fig.suptitle("Figure 1. Architecture comparison", y=1.06)
    fig.tight_layout()
    return fig, axes


def plot_comparison_grid(results, order):
    """Figure 2: a 2x3 grid (small / medium / large columns; loss /
    accuracy rows), identical axis limits within each row, a shared
    1..max_epochs range, and one shared legend."""
    n_epochs = len(results[order[0]]["train_loss"])
    all_losses = [v for label in order for v in results[label]["train_loss"] + results[label]["val_loss"]]
    loss_ylim = (0, max(all_losses) * 1.05)

    fig, axes = plt.subplots(2, len(order), figsize=(5 * len(order), 7.5), sharex=True)
    for col, label in enumerate(order):
        r = results[label]
        color = _ARCH_COLORS[label]
        epochs = list(range(1, len(r["train_loss"]) + 1))

        ax_loss = axes[0, col]
        ax_loss.plot(epochs, r["train_loss"], color=_COLOR_TRAIN, label="training loss")
        ax_loss.plot(epochs, r["val_loss"], color=_COLOR_VAL, label="validation loss")
        ax_loss.axvline(r["best_epoch"], color="0.3", linestyle="--", linewidth=1, label="best epoch")
        ax_loss.scatter([r["best_epoch"]], [r["val_loss"][r["best_epoch"] - 1]], color=_COLOR_VAL,
                         edgecolor="black", linewidth=0.8, s=55, zorder=5)
        ax_loss.set_ylim(*loss_ylim)
        ax_loss.set_xlim(1, n_epochs)
        ax_loss.set_title(f"{{label.capitalize()}}  [{{r['hidden1']}}, {{r['hidden2']}}]\\n{{r['n_params']:,}} params",
                           fontsize=10, color=color)

        ax_acc = axes[1, col]
        ax_acc.plot(epochs, [a * 100 for a in r["train_acc"]], color=_COLOR_TRAIN, label="training accuracy")
        ax_acc.plot(epochs, [a * 100 for a in r["val_acc"]], color=_COLOR_VAL, label="validation accuracy")
        ax_acc.axvline(r["best_epoch"], color="0.3", linestyle="--", linewidth=1)
        ax_acc.set_ylim(0, 100)
        ax_acc.set_xlim(1, n_epochs)
        ax_acc.set_xlabel("Epoch")

    axes[0, 0].set_ylabel("BCEWithLogitsLoss")
    axes[1, 0].set_ylabel("Accuracy (%)")
    handles, labels_ = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels_, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.04), fontsize=9)
    fig.suptitle(
        "Figure 2. Learning curves by network size "
        "(same loss/accuracy axis range in every column, so sizes are directly comparable)",
        y=1.1,
    )
    fig.tight_layout()
    return fig, axes


def plot_direct_comparison(results, order):
    """Figure 3: validation loss and validation accuracy overlaid for all
    three architectures, zoomed to a range where small/medium differences
    stay visible rather than being compressed by the large network's much
    larger loss (see Figure 2 for the full, shared-scale view)."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for label in order:
        r = results[label]
        color = _ARCH_COLORS[label]
        epochs = list(range(1, len(r["val_loss"]) + 1))
        lbl = f"{{label}} [{{r['hidden1']}}, {{r['hidden2']}}]"
        axes[0].plot(epochs, r["val_loss"], color=color, label=lbl)
        axes[0].scatter([r["best_epoch"]], [r["val_loss"][r["best_epoch"] - 1]], color=color,
                         edgecolor="black", linewidth=0.8, s=55, zorder=5)
        axes[1].plot(epochs, [a * 100 for a in r["val_acc"]], color=color, label=lbl)

    focus_vals = results[order[0]]["val_loss"] + results[order[1]]["val_loss"]
    lo, hi = min(focus_vals), max(focus_vals)
    pad = max((hi - lo) * 0.6, 0.02)
    axes[0].set_ylim(max(0, lo - pad * 0.3), hi + pad)
    axes[0].text(
        0.02, 0.03,
        "zoomed to the small/medium range -- the large network's loss\\nmay extend beyond this panel; see Figure 2 for its full scale",
        transform=axes[0].transAxes, fontsize=7, va="bottom", color="0.4",
    )
    axes[0].set_xlabel("Epoch"); axes[0].set_ylabel("Validation BCEWithLogitsLoss"); axes[0].set_title("Validation loss")
    axes[1].axhline(50, color="0.5", linestyle="--", linewidth=1, label="chance (50%)")
    axes[1].set_xlabel("Epoch"); axes[1].set_ylabel("Validation accuracy (%)"); axes[1].set_title("Validation accuracy")
    axes[0].legend(fontsize=8); axes[1].legend(fontsize=8)
    fig.suptitle("Figure 3. Direct validation comparison", y=1.03)
    fig.tight_layout()
    return fig, axes


def plot_capacity_bars(results, order):
    """Figure 4: parameter count (log scale), minimum validation BCE, and
    the epoch of that minimum -- bars start at an honest baseline (0, or
    the log scale's natural floor) so differences are not exaggerated."""
    colors = [_ARCH_COLORS[label] for label in order]
    params = [results[label]["n_params"] for label in order]
    min_losses = [results[label]["best_val_loss"] for label in order]
    best_epochs = [results[label]["best_epoch"] for label in order]

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5))

    bars0 = axes[0].bar(order, params, color=colors)
    axes[0].set_yscale("log")
    axes[0].set_ylim(top=max(params) * 2.2)
    axes[0].set_title("A. Trainable parameters (log scale)")
    for b, v in zip(bars0, params):
        axes[0].text(b.get_x() + b.get_width() / 2, v * 1.15, f"{{v:,}}", ha="center", fontsize=8)

    bars1 = axes[1].bar(order, min_losses, color=colors)
    axes[1].set_ylim(0, max(min_losses) * 1.2)
    axes[1].set_title("B. Minimum validation BCE loss")
    for b, v in zip(bars1, min_losses):
        axes[1].text(b.get_x() + b.get_width() / 2, v + max(min_losses) * 0.02, f"{{v:.3f}}", ha="center", fontsize=8)

    bars2 = axes[2].bar(order, best_epochs, color=colors)
    axes[2].set_ylim(0, max(best_epochs) * 1.25)
    axes[2].set_title("C. Epoch of minimum validation loss")
    for b, v in zip(bars2, best_epochs):
        axes[2].text(b.get_x() + b.get_width() / 2, v + max(best_epochs) * 0.03, str(v), ha="center", fontsize=8)

    fig.suptitle("Figure 4. Model capacity and performance", y=1.04)
    fig.tight_layout()
    return fig, axes


def comparison_summary_tables(results, order):
    """Two tables (so the notebook stays readable in Colab): metrics at
    each architecture's own selected best epoch, and metrics at the final
    epoch plus training runtime."""
    best_rows, final_rows = [], []
    for label in order:
        r = results[label]
        be = r["best_epoch"] - 1
        best_rows.append({{
            "architecture": label, "hidden_layers": f"[{{r['hidden1']}}, {{r['hidden2']}}]",
            "parameters": r["n_params"], "best_epoch": r["best_epoch"],
            "best_val_bce": r["val_loss"][be],
            "train_acc_at_best": r["train_acc"][be], "val_acc_at_best": r["val_acc"][be],
            "val_roc_auc_at_best": r["val_roc_auc"][be],
            "acc_gap_at_best_pts": (r["train_acc"][be] - r["val_acc"][be]) * 100,
        }})
        final_rows.append({{
            "architecture": label, "final_train_acc": r["train_acc"][-1], "final_val_acc": r["val_acc"][-1],
            "stopped_epoch_if_patience_applied": r["stopped_epoch"] if r["stopped_epoch"] is not None else "(never triggered)",
            "train_seconds_50_epochs": r["train_seconds"],
        }})
    df_best = pd.DataFrame(best_rows).set_index("architecture")
    df_final = pd.DataFrame(final_rows).set_index("architecture")
    return df_best, df_final
'''.format(
    features_literal=_feature_list_literal(),
    brain_table_url=BRAIN_TABLE_URL,
    brain_table_sha256=BRAIN_TABLE_SHA256,
)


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
        "wp58-000a-run-first",
    )


def _setup_cell() -> dict:
    return code(SETUP_SOURCE_TEMPLATE + _questions_source_block(), "wp58-000-setup", hidden=True)


# --- title and overview ----------------------------------------------------


def _title_and_overview() -> list[dict]:
    return [
        md("# Exercise 10: Deep Learning", "wp58-001-title"),
        md(
            """
**This notebook runs in Google Colab or ordinary local Jupyter (Python
3.11 or later) only.** It is not available through this course's
in-browser JupyterLite launcher. Open this notebook directly in Colab or
in a local Jupyter installation.

## What this notebook covers

This is Exercise 10 of the Machine Learning for Neuroscience practice
series. The lecture already introduced layers, dense networks, losses,
epochs, and training loops; here you build and train a small one yourself.

In this notebook, you will:

1. load the data and see how many participants and structural features are available
2. split the data, build PyTorch tensors, and inspect a batch
3. define a small fully connected network, with dropout, and count its parameters
4. complete key parts of the training and evaluation loops, then train it
5. compare how smaller and larger versions of the same network behave
6. evaluate the trained network once on the test set and compare it with a baseline
7. answer questions about what the network is doing and why certain choices matter
""",
            "wp58-002-overview",
        ),
    ]


# --- Section 1: setup and task ---------------------------------------------


def _section_1() -> list[dict]:
    return [
        md("## 1. Setup and the Task", "wp58-101-header"),
        md(
            """
🟦 **RUN FIRST** · Install and import PyTorch

**The task.** Classify each participant in the ABIDE-II dataset as autism
or control, using several structural MRI measures derived from each
participant's cortical surface. This is the same kind of classification
task as Exercise 4, but with more feature families available to the model.
""",
            "wp58-102-task",
        ),
        code(
            """
try:
    import torch
except ImportError:
    %pip install torch
    import torch

import torch.nn as nn

# These networks are tiny (at most a few hundred thousand parameters) and
# the training set has only a few hundred rows per batch, so extra CPU
# threads add more overhead (spawning/synchronizing) than they save --
# one thread is fastest here.
torch.set_num_threads(1)

print("PyTorch version:", torch.__version__)
""",
            "wp58-103-install-torch",
        ),
        md(
            """
🟦 **RUN FIRST** · Load the ABIDE-II structural table

### Loading the data

The table below comes from the same pinned ABIDE-II source
(NeuroHackademy/Yarkoni tutorial, CC-BY-4.0) that Exercises 2-9 use. Those
earlier notebooks used only one structural measure, **cortical thickness**
(360 columns: 180 brain regions x 2 hemispheres). Here we add three more
structural measures derived from the same cortical surface reconstruction:
**cortical surface area**, **grey-matter volume**, and **local
gyrification index** (a measure of how folded the cortical surface is).
Together, that is 4 measures x 180 regions x 2 hemispheres = 1,440
structural predictors, for the same 1,004 participants.
""",
            "wp58-104-data-intro",
        ),
        code(
            """
try:
    df = load_abide_structural_table()
except NameError as exc:
    raise RuntimeError(
        "load_abide_structural_table is not defined yet. Run this "
        "notebook's first code cell (collapsed, at the very top, under "
        "'Run the cell below first') before this one, then run this cell again."
    ) from exc

X_all = df[_FEATURE_COLUMNS].to_numpy(dtype="float64")
y_all = (df["group"].to_numpy() == 1).astype("float64")  # autism=1, control=0

n_autism = int(y_all.sum())
n_control = int((y_all == 0).sum())
print(f"participants: {df.shape[0]}")
print(f"structural features: {X_all.shape[1]} (4 families x 180 regions x 2 hemispheres)")
print(f"class counts: autism={n_autism} ({n_autism/len(y_all):.1%})  control={n_control} ({n_control/len(y_all):.1%})")
print(f"missing values in X_all: {int(pd.isna(X_all).sum())}")
""",
            "wp58-105-load-data",
        ),
        md(
            """
This table has **zero missing values** in these structural columns. Real
neuroimaging tables are not always this complete, so Section 2 still fits
a missing-value step as part of the standard recipe -- it simply will have
nothing to do here.
""",
            "wp58-106-missing-values-note",
        ),
    ]


# --- Section 2: hold-out design and tensors --------------------------------


def _section_2() -> list[dict]:
    return [
        md("## 2. Hold-Out Design and Tensors", "wp58-201-header"),
        md(
            """
🟦 **RUN FIRST** · Make the train/validation/test split

We split the 1,004 participants into three groups **before** touching any
feature scaling: a training set, a validation set (used to make decisions
about the network and its training), and a test set that is evaluated
exactly once, at the very end, in Section 6. All three splits are
stratified by diagnosis so each group has a similar autism/control
balance.
""",
            "wp58-202-split-intro",
        ),
        code(
            f"""
from sklearn.model_selection import train_test_split

X_train, X_rest, y_train, y_rest = train_test_split(
    X_all, y_all, test_size={SPLIT_1_TEST_SIZE!r}, random_state={SPLIT_RANDOM_STATE!r}, stratify=y_all
)
X_val, X_test, y_val, y_test = train_test_split(
    X_rest, y_rest, test_size={SPLIT_2_TEST_SIZE!r}, random_state={SPLIT_RANDOM_STATE!r}, stratify=y_rest
)

print(f"X_train: {{X_train.shape}}   X_val: {{X_val.shape}}   X_test: {{X_test.shape}}")
for name, y in [("train", y_train), ("val", y_val), ("test", y_test)]:
    print(f"  {{name}}: autism={{int(y.sum())}}  control={{int((y == 0).sum())}}")
""",
            "wp58-203-split",
        ),
        md(
            """
🟦 **RUN FIRST** · Fit the imputer and scaler on training rows

### Missing values and scaling -- fit on training rows only

`SimpleImputer` and `StandardScaler` are both **fit on `X_train` only**,
then used to *transform* `X_val` and `X_test`. Fitting either step on
validation or test rows would let information about those rows (their
means, their scales) leak into numbers the model is trained on --
overstating how well the model will generalize to genuinely new
participants.
""",
            "wp58-204-scaling-intro",
        ),
        code(
            """
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

imputer = SimpleImputer(strategy="mean").fit(X_train)
X_train_i = imputer.transform(X_train)
X_val_i = imputer.transform(X_val)
X_test_i = imputer.transform(X_test)

scaler = StandardScaler().fit(X_train_i)
X_train_s = scaler.transform(X_train_i).astype("float32")
X_val_s = scaler.transform(X_val_i).astype("float32")
X_test_s = scaler.transform(X_test_i).astype("float32")

print("scaled training features: mean", round(float(X_train_s.mean()), 4), "std", round(float(X_train_s.std()), 4))
""",
            "wp58-205-fit-scale",
        ),
        md(
            """
🟧 **YOUR CODE** · Build tensors and DataLoaders

### Tensors and batches

Now turn the scaled NumPy arrays into PyTorch tensors, and group the
training rows into batches with a `DataLoader`. A `TensorDataset` pairs
each feature row with its label; a `DataLoader` then serves them in
shuffled batches of a fixed size (`BATCH_SIZE`), which is what the
training loop in Section 4 will iterate over. `TensorDataset` and
`DataLoader` are already imported below, so you can use them directly.

**Your task:** convert `X_train_s`/`X_val_s`/`X_test_s` and
`y_train`/`y_val`/`y_test` into `float32` tensors (labels as column
vectors, shape `(n, 1)`, since `BCEWithLogitsLoss` (our loss function)
expects predictions and targets to have matching shapes), then build a
`TensorDataset` and `DataLoader` for the training and validation sets.
""",
            "wp58-206-tensor-intro",
        ),
        code(
            """
from torch.utils.data import TensorDataset, DataLoader
""",
            "wp58-206b-imports",
        ),
        blank(
            f"""
BATCH_SIZE = {BATCH_SIZE!r}

# Convert each array to a float32 tensor. Labels need shape (n, 1), to
# match the shape BCEWithLogitsLoss expects for its predictions.
X_train_t = ...  # YOUR CODE HERE
y_train_t = ...  # YOUR CODE HERE

X_val_t = ...    # YOUR CODE HERE
y_val_t = ...    # YOUR CODE HERE

X_test_t = ...   # YOUR CODE HERE
y_test_t = ...   # YOUR CODE HERE

# Pair each feature tensor with its label tensor, then batch the training
# set (shuffled) and the validation set (not shuffled -- order does not
# matter for evaluation, so shuffling it would be wasted work).
train_dataset = ...  # YOUR CODE HERE
train_loader = ...   # YOUR CODE HERE

val_dataset = ...  # YOUR CODE HERE
val_loader = ...   # YOUR CODE HERE
""",
            f"""
BATCH_SIZE = {BATCH_SIZE!r}

X_train_t = torch.tensor(X_train_s, dtype=torch.float32)
y_train_t = torch.tensor(y_train, dtype=torch.float32).reshape(-1, 1)

X_val_t = torch.tensor(X_val_s, dtype=torch.float32)
y_val_t = torch.tensor(y_val, dtype=torch.float32).reshape(-1, 1)

X_test_t = torch.tensor(X_test_s, dtype=torch.float32)
y_test_t = torch.tensor(y_test, dtype=torch.float32).reshape(-1, 1)

train_dataset = TensorDataset(X_train_t, y_train_t)
train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)

val_dataset = TensorDataset(X_val_t, y_val_t)
val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False)
""",
            "wp58-207-tensors-blank",
            tags=["wp58-activity-tensors"],
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp58-207a-check-label"),
        code(
            """
# Run this to check your tensors and batches.
_required = ["X_train_t", "y_train_t", "X_val_t", "y_val_t", "X_test_t", "y_test_t", "train_loader", "val_loader"]
_missing = [name for name in _required if name not in globals() or globals()[name] is Ellipsis]
if _missing:
    print(f"Not finished yet -- these are still missing or unfilled: {', '.join(_missing)}.")
else:
    problems = []
    if X_train_t.dtype != torch.float32 or y_train_t.dtype != torch.float32:
        problems.append("X_train_t and y_train_t must both have dtype torch.float32.")
    if y_train_t.ndim != 2 or y_train_t.shape[1] != 1:
        problems.append(f"y_train_t should have shape (n, 1); got {tuple(y_train_t.shape)}.")
    if X_train_t.shape[0] != y_train_t.shape[0]:
        problems.append("X_train_t and y_train_t must have the same number of rows.")
    if not torch.isfinite(X_train_t).all():
        problems.append("X_train_t contains non-finite values (NaN or inf).")
    if problems:
        for p in problems:
            print("Not quite:", p)
    else:
        xb, yb = next(iter(train_loader))
        print(f"One training batch: xb.shape={tuple(xb.shape)}  yb.shape={tuple(yb.shape)}  yb unique values={sorted(set(yb.flatten().tolist()))}")
        print("Looks good: tensors are float32, shapes line up, and values are finite.")
""",
            "wp58-208-tensors-check",
        ),
        md(
            """
🟦 **RUN FIRST** · An unshuffled training-evaluation loader

`train_loader` shuffles its rows every epoch, which is exactly what
training wants but makes it a poor choice for *measuring* the training
loss: Section 4 needs to evaluate the network on the training rows the
same way every time, in the same order, with dropout switched off --
otherwise the "training loss" plotted there would be mixing two different
things (different batch orders, and training-mode randomness) across
epochs. `train_eval_loader` below serves the same rows as `train_loader`,
unshuffled, purely for that end-of-epoch measurement.
""",
            "wp58-208b-eval-loader-intro",
        ),
        code(
            """
if prereqs_ready(["train_dataset"]):
    train_eval_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=False)
else:
    train_eval_loader = None
    print("Not ready yet -- finish the tensors/DataLoaders blank above (Section 2) first.")
""",
            "wp58-208c-eval-loader",
        ),
    ]


# --- Section 3: build a fully connected network ----------------------------


def _section_3() -> list[dict]:
    return [
        md("## 3. Build a Fully Connected Network", "wp58-301-header"),
        md(
            f"""
🟧 **YOUR CODE** · Define the network's layers and forward pass

Now define the network: an `nn.Module` with two modest hidden layers
({HIDDEN_1} units, then {HIDDEN_2} units), a nonlinear activation
(`ReLU`) and a `Dropout` after each hidden activation. The final layer
outputs **one raw logit per participant** -- not a probability. We pass
that logit directly to `nn.BCEWithLogitsLoss`, which combines a sigmoid
and binary cross-entropy in one numerically stable step; applying
`sigmoid` ourselves before this loss would double up that step and is a
common mistake to avoid.

**Your task:** fill in the three linear layers (sizes are given in the
`__init__` signature) and the `forward` method that chains them together
with the activations and the already-created dropout layers.
""",
            "wp58-302-model-intro",
        ),
        blank(
            """
class AutismClassifierNet(nn.Module):
    def __init__(self, input_dim, hidden1, hidden2, dropout_p=0.5):
        super().__init__()
        # Three linear layers: input_dim -> hidden1 -> hidden2 -> 1 output logit.
        self.fc1 = ...   # YOUR CODE HERE
        self.act1 = nn.ReLU()
        self.drop1 = nn.Dropout(dropout_p)
        self.fc2 = ...   # YOUR CODE HERE
        self.act2 = nn.ReLU()
        self.drop2 = nn.Dropout(dropout_p)
        self.fc3 = ...   # YOUR CODE HERE -- one output logit, no activation or dropout on this layer

    def forward(self, x):
        # Chain each linear layer with its activation and dropout, except
        # the last layer (no activation or dropout on the output logit).
        x = ...   # YOUR CODE HERE -- fc1, then act1, then drop1
        x = ...   # YOUR CODE HERE -- fc2, then act2, then drop2
        return ...  # YOUR CODE HERE -- fc3
""",
            """
class AutismClassifierNet(nn.Module):
    def __init__(self, input_dim, hidden1, hidden2, dropout_p=0.5):
        super().__init__()
        self.fc1 = nn.Linear(input_dim, hidden1)
        self.act1 = nn.ReLU()
        self.drop1 = nn.Dropout(dropout_p)
        self.fc2 = nn.Linear(hidden1, hidden2)
        self.act2 = nn.ReLU()
        self.drop2 = nn.Dropout(dropout_p)
        self.fc3 = nn.Linear(hidden2, 1)

    def forward(self, x):
        x = self.drop1(self.act1(self.fc1(x)))
        x = self.drop2(self.act2(self.fc2(x)))
        return self.fc3(x)
""",
            "wp58-303-model-blank",
            tags=["wp58-activity-model"],
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp58-303a-check-label"),
        code(
            f"""
# Run this to check your model definition. Uses its own small dummy
# input built from X_train_s (always available from Section 2's RUN
# FIRST preprocessing cell) rather than X_train_t, so this check works
# even before Section 2's tensors/DataLoaders blank is completed.
if "AutismClassifierNet" not in globals():
    print("Not finished yet -- AutismClassifierNet is not defined.")
else:
    try:
        _probe_input = torch.tensor(X_train_s[:5], dtype=torch.float32)
        _probe = AutismClassifierNet(X_train_s.shape[1], {HIDDEN_1!r}, {HIDDEN_2!r}, {DROPOUT!r})
        _out = _probe(_probe_input)
        # Checked inside the try (not a separate else:) because an
        # unfinished forward() -- e.g. a lingering "return ..." -- does
        # not raise on its own; it silently returns the "..." placeholder
        # itself, and only fails once something inspects it.
        if not isinstance(_out, torch.Tensor):
            print(
                f"Not quite -- forward() should return a tensor; got {{type(_out).__name__}} "
                "(is a 'YOUR CODE HERE' placeholder still left in forward()?)."
            )
        elif tuple(_out.shape) != (5, 1):
            print(f"Not quite: forward() on 5 rows should return shape (5, 1); got {{tuple(_out.shape)}}.")
        else:
            print(f"Looks good: forward() on 5 rows returns shape {{tuple(_out.shape)}} (one logit per row).")
    except Exception as exc:
        print(f"Not quite -- building or running the model raised an error: {{exc}}")
""",
            "wp58-304-model-check",
        ),
        md(
            """
### Dropout: a hidden unit sometimes gets switched off

`nn.Dropout(0.5)` randomly sets about half of its input activations to
zero on every forward pass **during training** -- a different random half
each batch. Three things follow from that:

- **Why this may help.** If a unit cannot count on any particular set of
  other units being present next time, the network is pushed away from
  depending too heavily on one narrow combination of hidden units and
  toward representations that work even when some are missing. Informally,
  the network cannot "memorize" the training rows through a few
  co-dependent units as easily.
- **`model.train()` vs. `model.eval()`.** Section 2's loaders feed
  `train_one_epoch`/`evaluate` either way, but `Dropout` behaves
  differently depending on which mode the model is in: `model.train()`
  turns the random zeroing on; `model.eval()` turns it off.
- **Why evaluation disables it.** We want a validation-set (or test-set)
  prediction to be the same every time we ask for it, using the network's
  full capacity -- not a different random subset of units on each call.
  `evaluate()` already calls `model.eval()` for exactly this reason.

The figure below shows the same network during training (some hidden
units crossed out -- temporarily zeroed for this forward pass) and during
evaluation (every unit active).
""",
            "wp58-304b-dropout-explain",
        ),
        md("🟫 **ILLUSTRATE** · The same network during training and evaluation", "wp58-304c-illustrate-label"),
        code(
            f"""
fig, axes = illustrate_dropout(X_train_s.shape[1], {HIDDEN_1!r}, {HIDDEN_2!r}, {DROPOUT!r})
plt.show()
""",
            "wp58-304d-dropout-figure",
        ),
        md(
            """
🟫 **ILLUSTRATE** · How many parameters does this network have?

### Counting parameters

Every `nn.Linear(n_in, n_out)` layer has one weight per (input, output)
pair plus one bias per output unit:

**parameters = (input units x output units) + output units**

The cell below applies that formula to each of the three layers and totals
them, alongside the number of participants actually available for
training. A bigger number of parameters is not automatically better: it
only describes how much the network's weights *could* adapt to the
training rows, not whether that adaptation will generalize to new
participants (that question is exactly what Section 5 investigates).
""",
            "wp58-305-paramcount-intro",
        ),
        code(
            f"""
_param_df, _param_total = parameter_table(X_train_s.shape[1], {HIDDEN_1!r}, {HIDDEN_2!r})
display(_param_df)
print(f"Total trainable parameters: {{_param_total:,}}")
print(f"Training participants available: {{X_train_s.shape[0]:,}}")
""",
            "wp58-306-paramcount-table",
        ),
    ]


# --- Section 4: train and validate ------------------------------------------


def _section_4() -> list[dict]:
    return [
        md("## 4. Train and Validate", "wp58-401-header"),
        md(
            """
🟧 **YOUR CODE** · Complete the training and evaluation loops

A training epoch repeats, for every batch: a **forward pass** (compute
predictions), compute the **loss**, reset gradients from the previous
batch (`optimizer.zero_grad()`), **backpropagate** (`loss.backward()`,
which fills in `.grad` on every parameter), then take an **optimizer
step** (`optimizer.step()`, which updates the parameters using those
gradients). `model.train()` and `model.eval()` switch `Dropout` between
its training and inference behavior (Section 3) -- with dropout now part
of this network, that switch changes what the network actually computes,
not just a formality.

**Your task:** complete the four missing lines below: the forward pass and
loss inside `train_one_epoch`, and the forward pass and loss inside
`evaluate`.
""",
            "wp58-402-loop-intro",
        ),
        blank(
            """
def train_one_epoch(model, loader, optimizer, loss_fn):
    model.train()
    running_loss = 0.0
    n_rows = 0
    for xb, yb in loader:
        optimizer.zero_grad()
        logits = ...   # YOUR CODE HERE: run the model on this batch of inputs
        loss = ...      # YOUR CODE HERE: compute this batch's loss from logits and yb
        loss.backward()
        optimizer.step()
        running_loss += loss.item() * xb.size(0)
        n_rows += xb.size(0)
    return running_loss / n_rows


def evaluate(model, loader, loss_fn):
    model.eval()
    running_loss = 0.0
    n_rows = 0
    all_probs, all_targets = [], []
    with torch.no_grad():
        for xb, yb in loader:
            logits = ...   # YOUR CODE HERE: same forward pass as in train_one_epoch
            loss = ...      # YOUR CODE HERE: same loss computation as in train_one_epoch
            running_loss += loss.item() * xb.size(0)
            n_rows += xb.size(0)
            all_probs.append(torch.sigmoid(logits))
            all_targets.append(yb)
    probs = torch.cat(all_probs).numpy().ravel()
    targets = torch.cat(all_targets).numpy().ravel()
    return running_loss / n_rows, probs, targets
""",
            """
def train_one_epoch(model, loader, optimizer, loss_fn):
    model.train()
    running_loss = 0.0
    n_rows = 0
    for xb, yb in loader:
        optimizer.zero_grad()
        logits = model(xb)
        loss = loss_fn(logits, yb)
        loss.backward()
        optimizer.step()
        running_loss += loss.item() * xb.size(0)
        n_rows += xb.size(0)
    return running_loss / n_rows


def evaluate(model, loader, loss_fn):
    model.eval()
    running_loss = 0.0
    n_rows = 0
    all_probs, all_targets = [], []
    with torch.no_grad():
        for xb, yb in loader:
            logits = model(xb)
            loss = loss_fn(logits, yb)
            running_loss += loss.item() * xb.size(0)
            n_rows += xb.size(0)
            all_probs.append(torch.sigmoid(logits))
            all_targets.append(yb)
    probs = torch.cat(all_probs).numpy().ravel()
    targets = torch.cat(all_targets).numpy().ravel()
    return running_loss / n_rows, probs, targets
""",
            "wp58-403-loop-blank",
            tags=["wp58-activity-loop"],
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp58-403a-check-label"),
        code(
            f"""
# Run this to check your training/evaluation functions on one epoch.
if "train_one_epoch" not in globals() or "evaluate" not in globals():
    print("Not finished yet -- train_one_epoch and/or evaluate are not defined.")
elif not prereqs_ready(["AutismClassifierNet", "train_loader", "val_loader"]):
    print("Not ready yet -- finish Section 2's tensors/DataLoaders blank and/or "
          "Section 3's network definition blank before running this check.")
else:
    try:
        _probe_model = AutismClassifierNet(X_train_s.shape[1], HIDDEN_1, HIDDEN_2, DROPOUT) if "HIDDEN_1" in globals() else AutismClassifierNet(X_train_s.shape[1], {HIDDEN_1!r}, {HIDDEN_2!r}, {DROPOUT!r})
        _probe_loss = nn.BCEWithLogitsLoss()
        _probe_opt = torch.optim.Adam(_probe_model.parameters(), lr=1e-3)
        _train_loss = train_one_epoch(_probe_model, train_loader, _probe_opt, _probe_loss)
        _val_loss, _val_probs, _val_targets = evaluate(_probe_model, val_loader, _probe_loss)
    except Exception as exc:
        print(f"Not quite -- running one epoch raised an error: {{exc}}")
    else:
        problems = []
        if not (0.0 < _train_loss < 5.0):
            problems.append(f"train_one_epoch returned an unusual loss value ({{_train_loss:.4f}}); expected a small positive number.")
        if not (_val_probs.min() >= 0.0 and _val_probs.max() <= 1.0):
            problems.append("evaluate's returned probabilities should all be between 0 and 1 (did you apply sigmoid?).")
        if len(_val_probs) != len(y_val):
            problems.append(f"evaluate returned {{len(_val_probs)}} probabilities; expected one per validation row ({{len(y_val)}}).")
        if problems:
            for p in problems:
                print("Not quite:", p)
        else:
            print(f"Looks good: one training epoch ran (train_loss={{_train_loss:.4f}}), and evaluate() returned {{len(_val_probs)}} valid probabilities.")
""",
            "wp58-404-loop-check",
        ),
        md(
            f"""
🟦 **RUN FIRST** · Train the network with early stopping

### Training with early stopping

The cell below trains the real model for up to `MAX_EPOCHS` epochs, using
your `train_one_epoch` and `evaluate` functions, with a fixed random seed
for reproducibility. Three hyperparameters worth knowing by name:

- **`LEARNING_RATE`** -- how large a step the optimizer takes in the
  direction that reduces the loss, each update. Too large and training can
  overshoot and stay noisy; too small and training barely moves within
  `MAX_EPOCHS`.
- **`WEIGHT_DECAY`** -- a small penalty added to the loss that discourages
  large weights, a second, complementary way (alongside dropout) of
  discouraging the network from fitting the training rows too exactly.
- **`PATIENCE`** -- after every epoch, if validation loss has not improved
  by at least `MIN_DELTA` for `PATIENCE` epochs in a row, training stops
  early, and the model's weights are rolled back to whichever epoch had
  the best (lowest) validation loss -- not necessarily the final epoch.
  This keeps an overfit final state from being reported as "the" trained
  model.

For every epoch, training loss and validation loss are both measured with
`model.eval()` (dropout off) on the same end-of-epoch weights -- training
loss on `train_eval_loader`, validation loss on `val_loader` -- so the two
curves plotted below are directly comparable to each other. This cell
trains the network exactly once per normal run of this notebook -- not on
every edit of the cells above it.
""",
            "wp58-405-train-intro",
        ),
        code(
            f"""
HIDDEN_1 = {HIDDEN_1!r}
HIDDEN_2 = {HIDDEN_2!r}
DROPOUT = {DROPOUT!r}
LEARNING_RATE = {LEARNING_RATE!r}
WEIGHT_DECAY = {WEIGHT_DECAY!r}
MAX_EPOCHS = {MAX_EPOCHS!r}
PATIENCE = {PATIENCE!r}
MIN_DELTA = {MIN_DELTA!r}
LOGREG_C = {LOGREG_C!r}  # used later, in Section 6's baseline comparison

if not prereqs_ready(["AutismClassifierNet", "train_one_epoch", "evaluate", "train_dataset", "train_eval_loader", "val_loader"]):
    print(
        "Not ready yet -- go back and complete the earlier blank(s) in "
        "Sections 2-4 (tensors/DataLoaders, the network class, and the "
        "training/evaluation loops) before running this cell."
    )
    model = train_losses = val_losses = train_accs = val_accs = None
    best_epoch = best_val_loss = stopped_epoch = None
else:
    # A name existing and not being "..." (prereqs_ready, above) only
    # proves a blank was *started* -- train_one_epoch/evaluate/forward()
    # can still have an unfinished "..." left somewhere *inside* their
    # body, which only surfaces once they are actually called below. This
    # try/except is a safety net for exactly that (and for any other
    # genuine bug): it reports the real underlying error -- never
    # suppressed -- with a pointer back to where to look.
    try:
        random.seed({TORCH_SEED!r})
        np.random.seed({TORCH_SEED!r})
        torch.manual_seed({TORCH_SEED!r})

        model = AutismClassifierNet(X_train_s.shape[1], HIDDEN_1, HIDDEN_2, DROPOUT)
        loss_fn = nn.BCEWithLogitsLoss()
        optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)

        # A dedicated, explicitly seeded generator keeps the training
        # batch order reproducible regardless of what other randomness has
        # already run earlier in this notebook (Section 5 reuses this same
        # recipe for its "medium" network, so that comparison run matches
        # this one epoch for epoch).
        _train_generator = torch.Generator()
        _train_generator.manual_seed({TORCH_SEED!r})
        train_loader_seeded = torch.utils.data.DataLoader(
            train_dataset, batch_size=BATCH_SIZE, shuffle=True, generator=_train_generator
        )

        train_losses, val_losses = [], []
        train_accs, val_accs = [], []
        best_val_loss = float("inf")
        best_state = None
        best_epoch = -1
        epochs_no_improve = 0
        stopped_epoch = None

        for epoch in range(MAX_EPOCHS):
            train_one_epoch(model, train_loader_seeded, optimizer, loss_fn)
            train_loss, train_probs, train_targets = evaluate(model, train_eval_loader, loss_fn)
            val_loss, val_probs, val_targets = evaluate(model, val_loader, loss_fn)
            train_losses.append(train_loss)
            val_losses.append(val_loss)
            train_accs.append(float(((train_probs >= 0.5) == train_targets).mean()))
            val_accs.append(float(((val_probs >= 0.5) == val_targets).mean()))

            if val_loss < best_val_loss - MIN_DELTA:
                best_val_loss = val_loss
                best_state = {{k: v.clone() for k, v in model.state_dict().items()}}
                best_epoch = epoch
                epochs_no_improve = 0
            else:
                epochs_no_improve += 1

            if epochs_no_improve >= PATIENCE:
                stopped_epoch = epoch + 1
                print(f"Early stopping after epoch {{stopped_epoch}} (best epoch: {{best_epoch + 1}}, best val_loss: {{best_val_loss:.4f}})")
                break
        else:
            print(f"Reached MAX_EPOCHS={{MAX_EPOCHS}} without triggering early stopping (best epoch: {{best_epoch + 1}})")

        model.load_state_dict(best_state)
        model.eval()
        print(f"Restored weights from epoch {{best_epoch + 1}} (lowest validation loss: {{best_val_loss:.4f}}).")
    except Exception as exc:
        print(
            "Training did not complete. If Section 4's train_one_epoch/evaluate "
            "blank (or Section 3's forward()) still has a 'YOUR CODE HERE' "
            "placeholder left in it, finish that and re-run the CHECK cell "
            f"above first. Underlying error: {{type(exc).__name__}}: {{exc}}"
        )
        model = train_losses = val_losses = train_accs = val_accs = None
        best_epoch = best_val_loss = stopped_epoch = None
""",
            "wp58-406-train-run",
        ),
        md("🟫 **ILLUSTRATE** · Training and validation loss and accuracy curves", "wp58-406a-illustrate-label"),
        code(
            """
if train_losses is None:
    print("Nothing to plot yet -- run the training cell above after its prerequisites are complete.")
else:
    fig, axes = plot_training_curves(train_losses, val_losses, train_accs, val_accs, best_epoch + 1, PATIENCE, stopped_epoch)
    plt.show()

    gap_pts = (train_accs[best_epoch] - val_accs[best_epoch]) * 100
    print(f"Epochs completed: {len(train_losses)}")
    print(f"Selected best epoch: {best_epoch + 1}")
    print(f"Best validation loss: {best_val_loss:.4f}")
    print(f"Training accuracy at selected epoch: {train_accs[best_epoch]:.1%}")
    print(f"Validation accuracy at selected epoch: {val_accs[best_epoch]:.1%}")
    print(f"Generalization gap (accuracy): {gap_pts:.1f} percentage points")
""",
            "wp58-407-plot-curves",
        ),
        md(
            """
**Why doesn't the lowest-loss epoch always have the highest accuracy?**
`BCEWithLogitsLoss` is sensitive to *how confident* a wrong prediction is,
not just whether the 0.5-threshold decision was right -- a network can
become more confidently wrong on a handful of borderline participants
(raising the loss) while its thresholded accuracy stays the same or even
improves slightly, or vice versa. The two curves usually move together but
are not required to peak at exactly the same epoch; this notebook selects
the checkpoint by validation **loss**, the more information-sensitive of
the two.
""",
            "wp58-407b-loss-vs-acc-note",
        ),
        md("🟩 **CHECK** · Run after completing your code", "wp58-407a-check-label"),
        code(
            """
# A quick sanity check on the training run.
if train_losses is None:
    print("Not finished yet -- the training cell above has not completed (see its message).")
else:
    problems = []
    if len(train_losses) < 2:
        problems.append("training ran for fewer than 2 epochs; something stopped it too early.")
    if min(val_losses) < best_val_loss - MIN_DELTA:
        problems.append("best_val_loss does not match the minimum of val_losses (beyond MIN_DELTA); check the early-stopping bookkeeping.")
    if train_losses[-1] >= train_losses[0]:
        problems.append("training loss did not decrease at all from the first to the last epoch run -- check train_one_epoch.")
    if problems:
        for p in problems:
            print("Check this:", p)
    else:
        print(f"Looks good: trained for {len(train_losses)} epoch(s), training loss fell from {train_losses[0]:.4f} to {train_losses[-1]:.4f}, "
              f"and the restored weights are from the best validation epoch ({best_epoch + 1}).")
""",
            "wp58-408-train-check",
        ),
    ]


# --- Section 5: does a larger network perform better? (WP69) ---------------


def _section_5() -> list[dict]:
    cells = [
        md("## 5. Does a Larger Network Perform Better?", "wp58-501-header"),
        md(
            """
🟫 **ILLUSTRATE** · Comparing network capacity

A network's **capacity** -- roughly, how many independent parameters it
has to adjust -- is a double-edged resource. Too little capacity and the
network cannot represent the patterns in the training data at all
(**underfitting**: both training and validation loss stay high). Too much
capacity relative to the amount of training data, and the network can fit
the training rows almost perfectly, including their noise, in ways that do
not transfer to new participants (**overfitting**: training loss keeps
falling while validation loss rises). Somewhere between those extremes is
where validation performance is best.

The network you just trained has 64 and 32 units in its two hidden layers.
Before running the cells below: **which of a much smaller network (8 and 4
units) or a much larger one (512 and 128 units) do you expect to reach a
better validation loss -- and why?**

We will train all three, with everything else held identical (learning
rate, weight decay, dropout, seed, 50 full epochs -- none of the three
stops early here, so you can see what happens on both sides of the best
epoch).
""",
            "wp58-502-capacity-intro",
        ),
        md(
            """
| Network | Hidden 1 | Hidden 2 |
|---|---|---|
| Small   | 8   | 4   |
| Medium (the network trained above) | 64  | 32  |
| Large   | 512 | 128 |
""",
            "wp58-503-arch-table",
        ),
        md(
            """
The cell below (collapsed -- click the `...` to expand it if you are
curious) trains all three networks with your own `AutismClassifierNet`,
`train_one_epoch`, and `evaluate` from Sections 3-4. It never touches
`model`, `train_losses`, `val_losses`, or any other variable from the
training run above -- every architecture gets a completely fresh model,
optimizer, and (identically seeded) batch order, and the test set is never
loaded here.
""",
            "wp58-504-comparison-helper-intro",
        ),
        code(
            f"""
def run_three_architectures():
    results = {{}}
    for i, (label, h1, h2) in enumerate({COMPARISON_ARCHS!r}, start=1):
        print(f"Training {{label}} network ({{i}}/3)...")
        results[label] = run_comparison_architecture(
            AutismClassifierNet, h1, h2, DROPOUT, LEARNING_RATE, WEIGHT_DECAY, {TORCH_SEED!r},
            MAX_EPOCHS, PATIENCE, MIN_DELTA, BATCH_SIZE,
            train_dataset, train_eval_loader, val_loader, X_train_s.shape[1],
            train_one_epoch, evaluate,
        )
    print("Done.")
    return results
""",
            "wp58-505-comparison-helper",
            hidden=True,
        ),
        md("🟦 **RUN FIRST** · Train all three architectures (full 50 epochs each)", "wp58-505a-run-label"),
        code(
            """
if not prereqs_ready(["AutismClassifierNet", "train_one_epoch", "evaluate", "train_dataset", "train_eval_loader", "val_loader"]):
    print(
        "Not ready yet -- this comparison trains your own network, so it "
        "needs Sections 2-4 (tensors/DataLoaders, the network class, and "
        "the training/evaluation loops) completed first."
    )
    comparison_order = comparison_results = None
else:
    # Same safety net as the main training cell: a name existing and not
    # being "..." only proves a blank was started, not that its body is
    # finished -- this reports the real error (never suppressed) if it
    # still has a placeholder left in it somewhere.
    try:
        comparison_order = ["small", "medium", "large"]
        comparison_results = run_three_architectures()
    except Exception as exc:
        print(
            "Training did not complete. If Section 4's train_one_epoch/evaluate "
            "blank (or Section 3's forward()) still has a 'YOUR CODE HERE' "
            "placeholder left in it, finish that and re-run the CHECK cell "
            f"in Section 4 first. Underlying error: {type(exc).__name__}: {exc}"
        )
        comparison_order = comparison_results = None
""",
            "wp58-506-run-comparison",
        ),
        md("🟫 **ILLUSTRATE** · Figure 1 — architecture comparison", "wp58-507a-fig1-label"),
        code(
            """
if comparison_results is None:
    print("Nothing to show yet -- run the training cell above after its prerequisites are complete.")
else:
    fig, axes = architecture_diagram(comparison_results, comparison_order, X_train_s.shape[1])
    plt.show()
""",
            "wp58-507-fig1",
        ),
        md("🟫 **ILLUSTRATE** · Figure 2 — learning curves by network size", "wp58-508a-fig2-label"),
        code(
            """
if comparison_results is None:
    print("Nothing to show yet -- run the training cell above after its prerequisites are complete.")
else:
    fig, axes = plot_comparison_grid(comparison_results, comparison_order)
    plt.show()
""",
            "wp58-508-fig2",
        ),
        md("🟫 **ILLUSTRATE** · Figure 3 — direct validation comparison", "wp58-509a-fig3-label"),
        code(
            """
if comparison_results is None:
    print("Nothing to show yet -- run the training cell above after its prerequisites are complete.")
else:
    fig, axes = plot_direct_comparison(comparison_results, comparison_order)
    plt.show()
""",
            "wp58-509-fig3",
        ),
        md("🟫 **ILLUSTRATE** · Figure 4 — model capacity and performance", "wp58-510a-fig4-label"),
        code(
            """
if comparison_results is None:
    print("Nothing to show yet -- run the training cell above after its prerequisites are complete.")
else:
    fig, axes = plot_capacity_bars(comparison_results, comparison_order)
    plt.show()
""",
            "wp58-510-fig4",
        ),
        md("### Comparison summary table", "wp58-511a-table-label"),
        code(
            """
if comparison_results is None:
    print("Nothing to show yet -- run the training cell above after its prerequisites are complete.")
else:
    comparison_best_df, comparison_final_df = comparison_summary_tables(comparison_results, comparison_order)
    print("At each architecture's own best (lowest validation loss) epoch:")
    display(comparison_best_df)
    print("\\nAt the final (50th) epoch, and training runtime:")
    display(comparison_final_df)
""",
            "wp58-511-table",
        ),
        md(
            """
### Reading this comparison

- **A larger network can reach a lower *training* loss without a lower
  *validation* loss.** More parameters give the optimizer more ways to
  drive down the training loss, including by fitting noise specific to
  these 602 training rows -- noise that, by definition, will not reappear
  for new participants.
- **A flat validation curve is not automatically "good generalization."**
  It can also mean the network has little room left to adapt to the
  training data at all (underfitting) -- check the training curve
  alongside it before drawing that conclusion.
- **Early stopping is useful because it reports the checkpoint the
  validation set actually preferred**, instead of whatever the network
  looks like after an arbitrary, fixed number of epochs -- especially
  important once a network is large enough to overfit quickly.
- **The best epoch can depend on network size.** Figure 4(C) and the table
  above show each architecture's own best epoch; there is no reason to
  expect these to match across architectures.
- **Holding every hyperparameter identical isolates the effect of
  architecture size, but it does not prove any one architecture's *best
  achievable* performance.** Each architecture here used learning
  rate/weight decay/dropout tuned for the medium network; a different
  learning rate might change where the small or large network's own best
  epoch falls, or how low its validation loss gets. Do not conclude that
  one architecture must always win -- only that, *under these particular
  settings*, this is what happened.
""",
            "wp58-512-interpretation",
        ),
        md("🟨 **QUESTION** · Choose an answer and check it", "wp58-512a-question-label"),
        _show_question_call("q-overfitting-evidence", "wp58-513-q7"),
        md("🟨 **QUESTION** · Choose an answer and check it", "wp58-513a-question-label"),
        _show_question_call("q-training-loss-generalization", "wp58-514-q8"),
    ]
    return cells


# --- Section 6: final evaluation and comparison (was Section 5) ------------


def _section_6() -> list[dict]:
    return [
        md("## 6. Final Evaluation and Comparison", "wp58-601-header"),
        md(
            """
🟦 **RUN FIRST** · Fit the baseline models and compare on the test set

Now -- for the first and only time -- evaluate the trained network on
`X_test`/`y_test`. This happens exactly once, after every choice about the
network (architecture, learning rate, number of epochs) was already made
using only the training and validation sets. The small and large networks
from Section 5 are never evaluated here: the medium `[64, 32]` network was
the one chosen in advance for this exercise, and Section 5's comparison is
illustrative, not a search for a better model to substitute in at the last
minute.

We compare three things on the same test participants, with the same 1,440
features: a **dummy baseline** that always predicts the majority class seen
in training, a **regularized logistic regression** fit on the same
train-only-scaled features (its regularization strength was likewise
chosen by checking validation performance across a small grid, never the
test set), and the **trained network**.
""",
            "wp58-602-eval-intro",
        ),
        code(
            """
if model is None:
    print("Not ready yet -- finish Section 4's training first (this evaluation needs the trained network).")
    comparison_table = test_probs_dummy = test_probs_logreg = test_probs_nn = None
else:
    with torch.no_grad():
        test_logits = model(X_test_t)
        test_probs_nn = torch.sigmoid(test_logits).numpy().ravel()

    from sklearn.linear_model import LogisticRegression

    logreg = LogisticRegression(C=LOGREG_C, max_iter=5000, random_state=42).fit(X_train_s, y_train)
    test_probs_logreg = logreg.predict_proba(X_test_s)[:, 1]

    majority_class = 0.0 if (y_train == 0).sum() >= (y_train == 1).sum() else 1.0
    test_probs_dummy = np.full_like(y_test, majority_class)

    rows = [
        classification_report_row("dummy (majority class)", y_test, test_probs_dummy),
        classification_report_row(f"logistic regression (C={LOGREG_C})", y_test, test_probs_logreg),
        classification_report_row("neural network", y_test, test_probs_nn),
    ]
    comparison_table = pd.DataFrame(rows).set_index("model")
comparison_table
""",
            "wp58-603-compare",
        ),
        md("🟫 **ILLUSTRATE** · Bar chart comparing model metrics", "wp58-603a-illustrate-label"),
        code(
            """
if comparison_table is None:
    print("Nothing to show yet -- run the evaluation cell above after its prerequisites are complete.")
else:
    _final_colors = {
        "dummy (majority class)": _COLOR_DUMMY,
        f"logistic regression (C={LOGREG_C})": _COLOR_LOGREG,
        "neural network": _COLOR_NETWORK,
    }
    fig, ax = plot_final_comparison_bar(comparison_table, _final_colors)
    plt.show()
""",
            "wp58-604-compare-plot",
        ),
        md("🟫 **ILLUSTRATE** · Confusion matrices", "wp58-604a-confusion-label"),
        code(
            """
if comparison_table is None:
    print("Nothing to show yet -- run the evaluation cell above after its prerequisites are complete.")
else:
    fig, axes = plot_confusion_matrices(
        [test_probs_dummy, test_probs_logreg, test_probs_nn],
        y_test,
        ["Dummy (majority class)", f"Logistic regression (C={LOGREG_C})", "Neural network"],
    )
    plt.show()
""",
            "wp58-605-confusion",
        ),
        md(
            f"""
### Reading this comparison honestly

Report whatever `comparison_table` actually shows -- do not expect the
network to beat the baseline, and do not expect either model to clear 60%
accuracy. With roughly 600 training participants and 1,440 features, both
models are working with a hard problem: more features than this course's
earlier cortical-thickness-only models had, but not more participants, and
autism spectrum disorder's structural MRI signature is subtle and
heterogeneous across sites and individuals. For context only -- **not** as
a directly controlled comparison, since the feature set, split, and model
all differ -- Exercise 4's cortical-thickness-only logistic regression on
this same `group` target reached {EARLIER_EXERCISE_4_ACCURACY:.1%} test
accuracy (AUC {EARLIER_EXERCISE_4_AUC:.3f}).

**Why can the dummy classifier beat 50% accuracy while having exactly 50%
balanced accuracy?** The training set is not perfectly balanced between
autism and control; always predicting the majority class gets every
majority-class participant right and every minority-class participant
wrong. Raw accuracy reflects the actual class mix (so it lands above 50%
whenever one class is larger), while balanced accuracy averages the
per-class accuracy (100% on the class it always predicts, 0% on the other)
-- exactly 50%, regardless of the class mix.

> **Note on exact numbers.** Every number in this section is computed live
> by the cells above and may differ slightly from one PyTorch version or
> machine to another, even with the fixed random seed used here -- CPU
> floating-point operations are not guaranteed bit-identical across
> hardware/library versions. Expect similar magnitude and direction, not an
> exact digit match to any number printed in this cell's own text.
""",
            "wp58-606-honest-reading",
        ),
    ]


# --- Section 7: interpretation and limits (was Section 6) ------------------


_QUESTIONS = {
    "q-tensor-shape": dict(
        shuffle_seed=3,
        prompt=(
            "X_train_t has shape (602, 1440) and y_train_t has shape (602, 1). "
            "What does the first dimension of each tensor represent, and why "
            "must the two match?"
        ),
        options=[
            "The number of participants in the training set; each row of X_train_t and the matching row of y_train_t describe the same participant, so a prediction can be matched to the right label.",
            "The number of structural features; it must match because PyTorch requires inputs and labels to have the same number of columns.",
            "The batch size used by the DataLoader; it is unrelated to how many participants are in the training set.",
        ],
        correct_index=0,
        feedback_correct="Correct: the first dimension is the number of rows (participants). X and y must agree on it so every feature row lines up with its own label.",
    ),
    "q-logits-loss": dict(
        shuffle_seed=8,
        prompt=(
            "The network's final layer outputs one raw logit per participant, "
            "with no sigmoid applied before BCEWithLogitsLoss. Why?"
        ),
        options=[
            "BCEWithLogitsLoss combines a sigmoid and binary cross-entropy internally, in a way that is more numerically stable than computing sigmoid and the loss as two separate steps.",
            "Logits are required because scikit-learn's LogisticRegression also outputs logits.",
            "Applying a sigmoid before this loss would make the gradients too large for Adam to handle.",
        ],
        correct_index=0,
        feedback_correct="Correct: BCEWithLogitsLoss's internal log-sum-exp formulation avoids the numerical instability of computing sigmoid and log-loss separately.",
    ),
    "q-gradient-update": dict(
        shuffle_seed=13,
        prompt=(
            "Suppose optimizer.zero_grad() were accidentally removed from "
            "train_one_epoch, leaving loss.backward() and optimizer.step() in "
            "place. What would happen across batches?"
        ),
        options=[
            "Gradients from each new batch would accumulate on top of gradients from every previous batch, so each update would reflect more than just the current batch.",
            "Nothing would change; zero_grad() only matters for the very first batch of training.",
            "Training would stop immediately with a shape-mismatch error.",
        ],
        correct_index=0,
        feedback_correct="Correct: PyTorch accumulates gradients by default. Without zero_grad(), .grad keeps growing across batches instead of reflecting only the current one.",
    ),
    "q-train-only-scaling": dict(
        shuffle_seed=21,
        prompt=(
            "SimpleImputer and StandardScaler are both fit on X_train only, "
            "then used only to transform X_val and X_test. Why not fit them on "
            "all 1,004 participants before splitting?"
        ),
        options=[
            "Fitting on the full dataset would let information about validation/test rows (their means and scales) influence what the model trains on, overstating how well it will generalize to genuinely new participants.",
            "Fitting on the full dataset is statistically fine; the course only avoids it to save computation time.",
            "StandardScaler raises an error if it is fit on more than 1,000 rows.",
        ],
        correct_index=0,
        feedback_correct="Correct: fitting preprocessing on rows the model will later be evaluated on is a form of data leakage, even though no label is involved.",
    ),
    "q-overfitting-earlystop": dict(
        shuffle_seed=6,
        prompt=(
            "During training, train_loss kept decreasing every epoch, but "
            "val_loss decreased for a few epochs and then started rising. What "
            "does the early-stopping rule in this notebook do in response?"
        ),
        options=[
            "It keeps the model weights from whichever epoch had the lowest validation loss, rather than the weights from the final epoch -- the rising val_loss after that point indicates the network is starting to overfit the training rows.",
            "It increases the batch size automatically until val_loss also decreases.",
            "It is expected and nothing is done about it; the final epoch's weights are always used regardless of val_loss.",
        ],
        correct_index=0,
        feedback_correct="Correct: a falling train_loss with a rising val_loss is the classic overfitting signature. Restoring the best-validation-epoch weights avoids reporting an overfit final state.",
    ),
    "q-test-set-choices": dict(
        shuffle_seed=17,
        prompt=(
            "This notebook chose the number of epochs (via early stopping) and "
            "the hidden-layer sizes using only X_val/y_val, then evaluated on "
            "X_test exactly once. Why not simply try several configurations and "
            "keep whichever one scores best on X_test?"
        ),
        options=[
            "Using the test set to choose among configurations turns it into another validation set; the reported test score would then overestimate how the chosen model performs on truly new participants.",
            "It would work just as well; the course avoids it only because scikit-learn's train_test_split does not support reusing a split twice.",
            "The test set is too small for this; a larger one could be used to choose hyperparameters safely.",
        ],
        correct_index=0,
        feedback_correct="Correct: any choice made by looking at test performance -- even just picking among a few configurations -- contaminates the test set's role as an honest, one-time check.",
    ),
    "q-overfitting-evidence": dict(
        shuffle_seed=11,
        prompt=(
            "Looking at a network's loss curves, which pattern is the "
            "strongest evidence of overfitting?"
        ),
        options=[
            "Training loss keeps falling while validation loss decreases for a while, then rises.",
            "Both training loss and validation loss fall together and plateau at a similar, low level.",
            "Training loss and validation loss are both high and roughly flat from the very first epoch.",
        ],
        correct_index=0,
        feedback_correct="Correct: a falling training loss alongside a rising validation loss is the signature of the network fitting the training rows in ways that do not transfer to held-out participants. The other two patterns describe good convergence and underfitting, respectively.",
    ),
    "q-training-loss-generalization": dict(
        shuffle_seed=25,
        prompt=(
            "Does a lower training loss necessarily mean a network will "
            "generalize better to unseen participants?"
        ),
        options=[
            "No -- a lower training loss can simply mean the network is fitting the training rows (including whatever noise is specific to them) more closely; only validation/test performance tests whether that fit transfers to new participants.",
            "Yes -- BCEWithLogitsLoss is computed identically on training and validation data, so any improvement in one implies the same improvement in the other.",
            "Yes, but only for networks that do not use dropout.",
        ],
        correct_index=0,
        feedback_correct="Correct: training loss only measures fit to the rows the network has already seen. Section 5's large network reached a very low training loss while its validation loss was worse than the smaller networks' -- exactly this gap.",
    ),
}


# _QUESTIONS and show_question are embedded as literal source into the
# hidden setup cell (see _questions_source_block/_setup_cell) -- a visible
# call like show_question("q-tensor-shape") in a lesson cell never prints or
# displays a correct_index. Every options list above is written with its
# correct answer first, for readability; show_question shuffles the
# DISPLAYED order with a fixed, per-question seed (reproducible across
# reruns of the same cell, different across questions).


def _questions_source_block() -> str:
    questions_json = json.dumps(_QUESTIONS, indent=4)
    return f'''

_QUESTIONS = {questions_json}


def show_question(question_id):
    q = _QUESTIONS[question_id]
    order = list(range(len(q["options"])))
    random.Random(q["shuffle_seed"]).shuffle(order)
    shuffled_options = [q["options"][i] for i in order]
    shuffled_correct = order.index(q["correct_index"])
    display(make_single_choice_question(
        q["prompt"], shuffled_options, shuffled_correct, q.get("feedback_correct", "Correct."),
    ))
'''


def _show_question_call(question_id: str, cell_id: str) -> dict:
    return code(f'show_question("{question_id}")', cell_id)


def _section_7() -> list[dict]:
    cells = [
        md("## 7. Interpretation and Limits", "wp58-701-header"),
        md(
            """
🟨 **QUESTION** · Choose an answer and check it

**Check your understanding.**
""",
            "wp58-702-check-intro",
        ),
    ]
    for qid, cell_id, label_id in [
        ("q-tensor-shape", "wp58-703-q1", None),
        ("q-logits-loss", "wp58-704-q2", "wp58-703a-question-label"),
        ("q-gradient-update", "wp58-705-q3", "wp58-704a-question-label"),
        ("q-train-only-scaling", "wp58-706-q4", "wp58-705a-question-label"),
        ("q-overfitting-earlystop", "wp58-707-q5", "wp58-706a-question-label"),
        ("q-test-set-choices", "wp58-708-q6", "wp58-707a-question-label"),
    ]:
        if label_id is not None:
            cells.append(md("🟨 **QUESTION** · Choose an answer and check it", label_id))
        cells.append(_show_question_call(qid, cell_id))
    cells.append(
        md(
            """
### What this does and does not show

A fully connected network can model nonlinear interactions between
features that a linear model like logistic regression cannot represent
directly, and in principle it can make better use of more data and more
features as both grow. But this cohort is small (1,004 participants spread
across 17 sites) and clinically and biologically heterogeneous, and adding
features without adding participants gives a flexible model more ways to
fit noise in the training set rather than real signal -- Section 5's large
network is a direct demonstration of exactly that failure mode.

Structural MRI measures gathered across many sites and scanners are also
known to carry site/scanner effects that compete with the signal of
interest. Saponaro et al. (2022, *NeuroImage: Clinical*) harmonized 221
structural morphometric features (cortical thickness, grey-matter volume,
white-matter volume, and subcortical volumes from FreeSurfer) across 1,638
participants from 37 sites spanning ABIDE I and II, and found that a
classifier's cross-validated AUC rose from 0.58 before harmonization to
0.67 after it -- the same underlying case-control signal, substantially
easier to recover once multi-site batch effects were removed. This
notebook's data is not harmonized across its 17 sites, which is one
plausible, concrete reason neither model here reaches a high score; it is
a structural-MRI finding, distinct from the motion/data-quality literature
specific to **functional** MRI.

None of this supports a diagnostic or causal claim about autism from these
features, and a middling score here does not mean this general approach
has hit some definitive ceiling -- better harmonization, more
participants, or different features could change these numbers, and
neither does a modest-capacity network outperforming a much larger one
here mean small networks always win: it means that, for this amount of
data, this particular trade-off was favorable. Report what you actually
measured, not what you expected to measure.
""",
            "wp58-709-wrapup",
        )
    )
    return cells


# --- assembly ---------------------------------------------------------------


def build_cells(mode: str) -> list[dict]:
    cells: list[dict] = []
    cells.extend(_title_and_overview())
    cells.append(_run_first_notice())
    cells.append(_setup_cell())
    cells.extend(_section_1())
    for c in _section_2():
        cells.append(c.render(mode) if isinstance(c, Blank) else c)
    for c in _section_3():
        cells.append(c.render(mode) if isinstance(c, Blank) else c)
    for c in _section_4():
        cells.append(c.render(mode) if isinstance(c, Blank) else c)
    cells.extend(_section_5())
    cells.extend(_section_6())
    cells.extend(_section_7())
    return cells


def build_notebook(mode: str) -> "nbformat.NotebookNode":
    nb = new_notebook()
    nb["metadata"] = dict(KERNELSPEC)
    nb["cells"] = build_cells(mode)
    nbformat.validate(nb)
    return nb


def _write_if_changed(nb: "nbformat.NotebookNode", path: Path) -> bool:
    new_text = nbformat.writes(nb, version=4)
    if path.exists() and path.read_text() == new_text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(new_text)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument("--write", action="store_true")
    mode_group.add_argument("--check", action="store_true")
    target_group = parser.add_mutually_exclusive_group()
    target_group.add_argument("--student", action="store_true")
    target_group.add_argument("--reference", action="store_true")
    target_group.add_argument("--all", action="store_true")
    args = parser.parse_args(argv)

    targets = []
    if args.student:
        targets = ["student"]
    elif args.reference:
        targets = ["reference"]
    else:
        targets = ["student", "reference"]

    stale = []
    for target in targets:
        path = PORTABLE_PATH if target == "student" else REFERENCE_PATH
        nb = build_notebook(target)
        if args.write:
            changed = _write_if_changed(nb, path)
            print(f"{'wrote' if changed else 'unchanged'}: {path.relative_to(REPO_ROOT)}")
        else:
            new_text = nbformat.writes(nb, version=4)
            if not path.exists() or path.read_text() != new_text:
                stale.append(path)
    if args.check and stale:
        print("STALE (run with --write to regenerate):", file=sys.stderr)
        for p in stale:
            print(f"  - {p.relative_to(REPO_ROOT)}", file=sys.stderr)
        return 1
    if args.check:
        print("OK: all selected outputs match their generator.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
