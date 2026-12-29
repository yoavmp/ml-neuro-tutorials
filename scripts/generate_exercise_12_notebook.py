#!/usr/bin/env python3
"""Generate Exercise 12's JupyterLite template, portable copy, and reference.

"Common Mistakes and Pitfalls", redesigned in WP74 (which replaced WP57's six
neutrally named cases). Every demonstration follows one pattern:

  1. a prediction question, the expected effect, and a runnable incorrect
     example with the offending line marked in place;
  2. ``baseline_* = keep_copy(...)`` -- an independent copy of its results;
  3. an executable copy of the same incorrect block for the student to repair
     in place, ending with a comparison that refreshes on every rerun;
  4. a checked question and an activity that runs both reference workflows
     independently of the student's edits.

``Repair`` builds the example, the starter, and the solution from ONE source
block, so the starter can never drift from the incorrect example.

The collapsed setup cell embeds, verbatim:
  scripts/exercise_12_simulations.py   data and paired experiments
  scripts/exercise_12_cache_result.json   repeated simulations, precomputed by
                                       scripts/generate_exercise_12_cache.py
  scripts/exercise_12_display.py       checks, comparison figures, activities

Seed policy: the one displayed study always uses seed 12 (the exercise
number); the precomputed repetitions start at 1000; the audit that decides
whether each effect is real (generate_exercise_12_cache.py --audit) starts at
5000. Effects are never chosen by seed.

Outputs:
  book/lite/files/exercise_12.ipynb                    (--student, JupyterLite)
  book/downloads/chapter_12/exercise_12_portable.ipynb (--student, Colab/local)
  book/lite/files/exercise_12_portable.ipynb           (--student, served copy)
  scripts/reference_notebooks/exercise_12_reference.ipynb (--reference)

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
SIMULATIONS_PATH = REPO_ROOT / "scripts" / "exercise_12_simulations.py"
DISPLAY_PATH = REPO_ROOT / "scripts" / "exercise_12_display.py"
CACHE_PATH = REPO_ROOT / "scripts" / "exercise_12_cache_result.json"

LITE_TEMPLATE_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_12.ipynb"
PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_12" / "exercise_12_portable.ipynb"
LITE_FILES_PORTABLE_COPY_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_12_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_12_reference.ipynb"

TEMPLATE_VERSION = 2

KERNELSPEC = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
    "wp41": {"exercise": 12, "templateVersion": TEMPLATE_VERSION},
}

EMBED_MARKER = "# --- EMBED ---\n"
STARTER_COMMENT = "# YOUR CODE HERE — repair the marked line(s)"
MISTAKE = "# ⚠ MISTAKE — "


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


class Repair:
    """An incorrect block, its editable copy, and its repair, from one source.

    ``block`` is the incorrect code. ``keep`` lists the variables both versions
    store. ``fixes`` maps each incorrect line (without its indentation) to the
    corrected line; an empty string removes the line.
    """

    def __init__(self, name: str, block: str, keep: list[str], fixes: dict[str, str], compare_args: str = ""):
        self.name, self.block, self.fixes = name, block.strip(), fixes
        self.keep = ", ".join(f"{k}={k}" for k in keep)
        self.compare_args = compare_args
        for bad in fixes:
            assert self.block.count(bad) == 1, bad
            assert MISTAKE in bad, bad

    @property
    def tag(self) -> str:
        return f"wp74-repair-{self.name}"

    def example_source(self) -> str:
        return f"{self.block}\n\nbaseline_{self.name} = keep_copy({self.keep})"

    def _editable(self, block: str) -> str:
        function = "split" if self.name in ("participants", "conditions") else self.name
        return (
            f"{block}\n\nyour_{self.name} = keep_copy({self.keep})\n"
            f"compare_{function}(baseline_{self.name}, your_{self.name}{self.compare_args})"
        )

    def example(self, cell_id: str) -> dict:
        return code(self.example_source(), cell_id)

    def editable(self, cell_id: str) -> "Editable":
        fixed = self.block
        for bad, good in self.fixes.items():
            fixed = fixed.replace(bad, good)
        return Editable(f"{STARTER_COMMENT}\n" + self._editable(self.block), self._editable(fixed), cell_id, self.tag)


class Editable:
    """The one cell per demonstration that differs between student and reference."""

    def __init__(self, student_source: str, reference_source: str, cell_id: str, tag: str):
        self.student_source, self.reference_source = student_source, reference_source
        self.cell_id, self.tag = cell_id, tag

    def render(self, mode: str) -> dict:
        c = code(self.student_source if mode == "student" else self.reference_source, self.cell_id)
        c["metadata"]["tags"] = [self.tag]
        return c


# --- the shared setup cell (hidden; infrastructure, not teaching narrative) --

SETUP_IMPORTS = '''
import json
import random
import sys
import warnings

warnings.filterwarnings("ignore", message=r"The (width|height|x|y) parameter as float was deprecated")
# Emitted once by threadpoolctl (a scikit-learn dependency), only inside the
# browser's Pyodide kernel; harmless and unrelated to anything in this lesson.
warnings.filterwarnings("ignore", message=r".*JsProxy\\.as_object_map\\(\\) is deprecated.*", category=RuntimeWarning)

if sys.platform == "emscripten":
    # Running in the browser (JupyterLite). ipywidgets has no prebuilt
    # Pyodide package, so it is fetched here instead of by an install cell.
    # Local Jupyter and Colab already have ipywidgets installed.
    import micropip

    await micropip.install(["ipywidgets"])

import ipywidgets as widgets
from IPython.display import HTML, display
'''.strip()

SETUP_QUESTIONS = '''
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
.widget-controls-row .widget-inline-hbox { width: auto !important; flex-wrap: nowrap; }
.widget-controls-row .widget-hslider { width: 420px !important; }
.widget-controls-row .widget-hslider .slider-container { min-width: 110px; }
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
    fully correct, fully wrong, or partial selection, without revealing
    which specific statements were right or wrong."""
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


# Question content lives here, not in the visible cell that displays it.
# Every list below is written with its correct answer(s) first, for
# readability; show_question shuffles the displayed order with a fixed,
# per-question seed.
_QUESTIONS = {
    "q-scaler-leakage": dict(
        type="single",
        shuffle_seed=2,
        prompt="The incorrect version never showed the memory scores to the scaler. Why is it still leakage?",
        options=[
            "The learned mean and SD contain information about the validation rows, so preprocessing was tuned to the rows that later score the model.",
            "It is not leakage, because StandardScaler never looks at the outcome column.",
            "The validation memory scores were copied into the training outcomes.",
        ],
        correct_index=0,
        feedback_correct="Correct: the fitted mean and SD depend on which rows were used. The validation rows shaped their own preprocessing, even though no outcome was involved.",
    ),
    "q-pca-rows": dict(
        type="single",
        shuffle_seed=4,
        prompt="Fitting PCA with the validation rows lowered their reconstruction MSE. What does that show?",
        options=[
            "The directions were partly fitted to those rows. It says little about new participants and does not mean the outcome is predicted better.",
            "The model will also predict anxiety scores better, because reconstruction and prediction measure the same thing.",
            "PCA used the validation anxiety scores to choose its directions.",
        ],
        correct_index=0,
        feedback_correct="Correct: reconstruction measures how well the regions are rebuilt. Prediction measures how well the outcome is estimated. An improvement in the first can come with no improvement, or a loss, in the second.",
    ),
    "q-selection": dict(
        type="single",
        shuffle_seed=9,
        prompt="The labels were random. How could cross-validation report an accuracy far above 50%?",
        options=[
            "The voxels were chosen with every label, including the labels of the validation folds, so they already matched those rows by chance.",
            "With 10,000 voxels, some of them must truly carry information about random labels.",
            "Five folds are too few, and more folds would remove the problem.",
        ],
        correct_index=0,
        feedback_correct="Correct: some noise voxels match any set of labels by chance. Choosing them with all labels, and then testing on the same labels, is circular. More folds would not help.",
    ),
    "q-target-column": dict(
        type="single",
        shuffle_seed=3,
        prompt="The incorrect model has an almost perfect test score on rows it was not trained on. Why can it not be used?",
        options=[
            "To predict a new participant's reaction time, it would need that same reaction time as an input.",
            "It needs more training rows before its score can be trusted.",
            "It overfitted the training rows, and stronger regularization would fix it.",
        ],
        correct_index=0,
        feedback_correct="Correct: the split was fine and the score was computed on held-out rows, but the input list requires the answer.",
    ),
    "q-pca-deployment": dict(
        type="single",
        shuffle_seed=5,
        prompt="Suppose the incorrect pipeline receives a new participant whose attention score is unknown. What does it need that you would not have?",
        options=[
            "The new participant's own attention score, because it is one of the columns that the scaler and PCA transform.",
            "Nothing extra: the fitted PCA only needs the four network measurements.",
            "A larger sample, because PCA cannot transform a single new row.",
        ],
        correct_index=0,
        feedback_correct="Correct: both transforms expect the outcome as an input column. Fitting them on training rows only cannot repair an invalid list of inputs.",
    ),
    "q-train-vs-val-select": dict(
        type="single",
        shuffle_seed=14,
        prompt="Why is training MSE a poor way to choose among model settings?",
        options=[
            "A more flexible model can always fit the training rows more closely, so the lowest training MSE often just marks the most flexible setting.",
            "scikit-learn computes training MSE incorrectly for decision trees.",
            "Training MSE and validation MSE always choose the same setting, so either one is fine.",
        ],
        correct_index=0,
        feedback_correct="Correct: a deep tree can memorize the training rows, including their noise.",
    ),
    "q-tree-deploy": dict(
        type="single",
        shuffle_seed=5,
        prompt="Both chosen depths were then scored on independent data. What does this comparison show?",
        options=[
            "The depth chosen by training error can perform clearly worse on new data. Validation error is the better basis for the choice, although it does not win in every sample.",
            "The independent data must be faulty, because the tree with the lower training error should always do better.",
            "The problem is specific to decision trees and cannot happen with other models.",
        ],
        correct_index=0,
        feedback_correct="Correct: validation error estimates performance on rows the model did not see. It is not a guarantee, but it measures the right thing.",
    ),
    "q-test-peeking": dict(
        type="single",
        shuffle_seed=7,
        prompt="At which point did the test set stop being an untouched, final evaluation?",
        options=[
            "As soon as its score was used to decide which alpha to keep.",
            "Only when the final test MSE was printed.",
            "Never, because the test rows themselves were not modified.",
        ],
        correct_index=0,
        feedback_correct="Correct: once a score guides a decision, it is part of model selection. If a final score makes you change the model, you need new data for the next final score.",
    ),
    "q-winning-cv": dict(
        type="single",
        shuffle_seed=11,
        prompt="No test set was touched here. Why is the winning cross-validation score still too optimistic?",
        options=[
            "The winner is partly the candidate that was luckiest in these folds, and the reported score includes that luck.",
            "Cross-validation always trains on the validation fold.",
            "Cross-validation can only be used with classification models.",
        ],
        correct_index=0,
        feedback_correct="Correct: choosing the best of many noisy scores favors good luck. Independent test rows, or the outer folds of nested cross-validation, played no part in the choice.",
    ),
    "q-split-participants": dict(
        type="single",
        shuffle_seed=2,
        prompt="Question 1: How well will the model predict NEW participants doing FAMILIAR conditions? Which rows should be held out?",
        options=[
            "All rows of some participants",
            "All rows of some conditions, for every participant",
            "Random participant-condition cells",
        ],
        correct_index=0,
        feedback_correct="Correct: no test participant may appear in training, while every condition stays represented there.",
        feedback_incorrect="Not quite. What will be new about the future rows: the person, the condition, or neither?",
    ),
    "q-split-conditions": dict(
        type="single",
        shuffle_seed=6,
        prompt="Question 2: How well will the model predict FAMILIAR participants doing NEW conditions? Which rows should be held out?",
        options=[
            "All rows of some conditions, for every participant",
            "All rows of some participants",
            "Random participant-condition cells",
        ],
        correct_index=0,
        feedback_correct="Correct: no test condition may appear in training, while every participant stays represented there.",
        feedback_incorrect="Not quite. What will be new about the future rows: the person, the condition, or neither?",
    ),
    "q-split-cells": dict(
        type="single",
        shuffle_seed=9,
        prompt="Question 3: How well will the model fill in MISSING observations when both the participant and the condition are familiar? Which rows should be held out?",
        options=[
            "Random participant-condition cells",
            "All rows of some participants",
            "All rows of some conditions, for every participant",
        ],
        correct_index=0,
        feedback_correct="Correct: here a random split is valid, because future rows will also come from familiar participants and familiar conditions.",
        feedback_incorrect="Not quite. What will be new about the future rows: the person, the condition, or neither?",
    ),
    "q-sleep-groups": dict(
        type="single",
        shuffle_seed=8,
        prompt="In Homework 4, 12 people form the training set and three people are held out. You tune a sleep-stage model by cross-validation within the 12. How should those inner folds be made?",
        options=[
            "By participant, so that every inner validation fold contains only people who are absent from its training folds.",
            "By random 30-second epochs, because the three test people are already kept apart.",
            "By sleep stage, holding out one complete stage in each fold.",
        ],
        correct_index=0,
        feedback_correct="Correct: the inner folds should ask the same question as the final test. Random epochs would let the same person's neighboring epochs guide the tuning.",
    ),
    "q-feature-scale": dict(
        type="multi",
        shuffle_seed=18,
        prompt="Which statements about the scale experiment are true?",
        statements=[
            "KNN became worse because the large-unit noise feature dominated the distances.",
            "The linear regression predictions stayed the same, but its coefficient for the rescaled feature changed units.",
            "The decision tree was almost unaffected, because multiplying a feature by a positive number keeps the order of its values.",
            "Every linear model, including Ridge, gives the same predictions whatever the feature units are.",
            "The scaler should be fitted on the training and validation rows together to get the best estimate of the spread.",
        ],
        correct_indices={0, 1, 2},
        feedback_correct="Correct: distances depend on units, ordinary least squares adjusts its coefficients, and tree splits follow order. Ridge penalizes coefficient size, so its predictions do depend on units. The scaler is still fitted on training rows only.",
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


def _embedded(path: Path) -> str:
    return path.read_text(encoding="utf-8").split(EMBED_MARKER, 1)[1].strip()


def _cache_literal() -> str:
    """The repeated-simulation summaries, four significant digits, one line per demonstration."""
    summary = json.loads(CACHE_PATH.read_text(encoding="utf-8"))["summary"]
    lines = [
        json.dumps(demo)
        + ": "
        + json.dumps({k: {m: [float(f"{x:.4g}") for x in v] for m, v in metrics.items()} for k, metrics in by_setting.items()})
        for demo, by_setting in summary.items()
    ]
    return (
        "# Mean and SD of repeated simulated studies, computed in advance with the\n"
        "# same functions as above so that the activities respond immediately.\n"
        'REPEATED = json.loads("""{\n' + ",\n".join(lines) + '\n}""")'
    )


def _setup_cell(mode: str) -> dict:
    parts = [SETUP_IMPORTS, _embedded(SIMULATIONS_PATH), SETUP_QUESTIONS, _cache_literal(), _embedded(DISPLAY_PATH)]
    return code("\n\n\n".join(parts), "wp74-000-setup", hidden=True)


def _run_first_notice() -> dict:
    return md(
        """
🟦 **RUN FIRST** · One-time setup, collapsed below

**Run the cell below first.** Its code is collapsed (click the `...` to
expand it) because it is one-time setup, not part of the lesson. It creates
the simulated data, the questions, and the activities. It has to run once
before anything else, or later cells will fail with `NameError`.
""",
        "wp74-000a-run-first",
    )


def _question(prompt_id: str, cell_id: str) -> list[dict]:
    return [
        md("🟨 **QUESTION** · Choose an answer and check it", f"{cell_id}-label"),
        code(f'show_question("{prompt_id}")', cell_id),
    ]


def _explore(description: str, body: str, call: str, cell_id: str) -> list[dict]:
    return [md(f"🟪 **EXPLORE** · {description}\n\n{body.strip()}", f"{cell_id}-label"), code(call, cell_id)]


def _your_code(description: str, hint: str, cell_id: str) -> dict:
    return md(
        f"""
🟧 **YOUR CODE** · {description}

**YOUR CODE HERE — repair the marked line(s)**

{hint.strip()}

The cell is a working copy of the mistake. Overwrite the marked line(s) in
place and run it again; the comparison below it refreshes each time, and the
baseline stays as it was. Before you edit, both versions agree.
""",
        cell_id,
    )


# --- title and overview -------------------------------------------------------


def _title_and_overview() -> list[dict]:
    return [
        md("# Exercise 12: Common Mistakes and Pitfalls", "wp74-001-title"),
        md(
            """
> **Every mistake in this notebook runs without an error and can produce a plausible result.** Before trusting a score, ask what information the model used and which future observations the score represents.
""",
            "wp74-002-callout",
        ),
        md(
            """
## What this notebook covers

This is Exercise 12 of the Machine Learning for Neuroscience practice
series. In this notebook, you will:

1. Find and repair leaky pipelines:
   - **1.1 Preprocessing leakage:** a scaler, a PCA, and a feature selector fitted on the wrong rows
   - **1.2 Target leakage:** the outcome among the inputs, directly or through PCA
   - **1.3 Model selection mistakes:** choosing by training error, peeking at the test set, and reporting the winning cross-validation score
   - **1.4 Participant leakage and the wrong split for the question**
2. See what happens when feature scale is ignored

### How each demonstration works

1. Read the prediction question and run the incorrect example. The offending
   line is marked with `# ⚠ MISTAKE`.
2. Repair a copy of the same code by overwriting the marked line(s).
3. Compare both versions, answer a question, and try the activity. The
   activities show both workflows even if you skip a repair.

All data are **simulated**, so we know the truth and can draw as many new
participants as we need. Your version is checked by what it did (which rows,
columns, or participants it used), not by its score.

**Prerequisites:** Exercise 2 (regression), Exercise 3 (validation and
cross-validation), Exercise 5 (regularization), Exercise 6 (decision trees),
and Exercise 8 (PCA).
""",
            "wp74-003-overview",
        ),
    ]


# --- 1.1 Preprocessing leakage --------------------------------------------------

SCALER = Repair(
    "scaler",
    """
X_train_val_memory = np.vstack([X_train_memory, X_val_memory])
scaler = StandardScaler().fit(X_train_val_memory)  # ⚠ MISTAKE — validation rows influence the fitted mean and SD

knn = KNeighborsRegressor(n_neighbors=5).fit(scaler.transform(X_train_memory), y_train_memory)
predicted = knn.predict(scaler.transform(X_val_memory))
val_mse = mean_squared_error(y_val_memory, predicted)
print(f"Scaler fitted on {scaler.n_samples_seen_:.0f} rows. Validation MSE: {val_mse:.1f} points²")
""",
    ["scaler", "knn", "val_mse"],
    {
        "scaler = StandardScaler().fit(X_train_val_memory)  # ⚠ MISTAKE — validation rows influence the fitted mean and SD": "scaler = StandardScaler().fit(X_train_memory)  # training rows only"
    },
)

PCA_ROWS = Repair(
    "pca_rows",
    """
X_train_val_regions = np.vstack([X_train_regions, X_val_regions])
pca = PCA(n_components=10, svd_solver="full").fit(X_train_val_regions)  # ⚠ MISTAKE — validation rows help choose the directions

model = LinearRegression().fit(pca.transform(X_train_regions), y_train_regions)
val_scores = pca.transform(X_val_regions)
reconstruction_mse = mean_squared_error(X_val_regions, pca.inverse_transform(val_scores))
prediction_mse = mean_squared_error(y_val_regions, model.predict(val_scores))
print(f"PCA fitted on {pca.n_samples_} rows")
print(f"Validation reconstruction MSE: {reconstruction_mse:.3f}   Validation prediction MSE: {prediction_mse:.1f} points²")
""",
    ["pca", "model"],
    {
        'pca = PCA(n_components=10, svd_solver="full").fit(X_train_val_regions)  # ⚠ MISTAKE — validation rows help choose the directions': 'pca = PCA(n_components=10, svd_solver="full").fit(X_train_regions)  # training rows only'
    },
)

SELECTION = Repair(
    "selection",
    """
voxel_selector = SelectKBest(f_classif, k=20)
cv_inputs = voxel_selector.fit_transform(voxels, task_labels)  # ⚠ MISTAKE — validation labels help choose the voxels
cv_model = make_pipeline(LogisticRegression(max_iter=1000))  # ⚠ MISTAKE — the folds never refit the selector

fold_accuracy = cross_val_score(cv_model, cv_inputs, task_labels, cv=folds)
print(f"Cross-validated accuracy: {fold_accuracy.mean():.0%}")
""",
    ["cv_model", "cv_inputs", "fold_accuracy"],
    {
        "cv_inputs = voxel_selector.fit_transform(voxels, task_labels)  # ⚠ MISTAKE — validation labels help choose the voxels": "cv_inputs = voxels  # all 10,000 voxels go into cross-validation",
        "cv_model = make_pipeline(LogisticRegression(max_iter=1000))  # ⚠ MISTAKE — the folds never refit the selector": "cv_model = make_pipeline(voxel_selector, LogisticRegression(max_iter=1000))  # selection is refitted in every fold",
    },
)


def _section_11() -> list:
    return [
        md(
            """
## 1. Leaky Pipelines

**Leakage** means that information which will not be available for a future
prediction influenced the model or its evaluation.
""",
            "wp74-100-header",
        ),
        md(
            """
### 1.1 Preprocessing leakage

A transformation such as scaling, PCA, or feature selection *learns* from the
rows it is fitted on. If those rows include validation rows, the validation
score no longer describes truly new data.
""",
            "wp74-110-header",
        ),
        md(
            """
#### 1.1.1 Fitting a scaler on training and validation rows

**Prediction question:** can hippocampal volume and a baseline EEG voltage
predict the memory score of participants from a *later recording session*?

**In these simulated data,** memory depends on hippocampal volume only.
Voltage is irrelevant, and its spread is four times larger in the later
session. We use KNN because it depends on distances, and distances depend on
scaling.

**What to expect:** a scaler that has seen the later session learns a larger
voltage SD, shrinks that noisy feature, and makes the validation error look
too good.

🟦 **RUN FIRST** · Simulate the two sessions
""",
            "wp74-111-intro",
        ),
        code(
            """
from sklearn.metrics import mean_squared_error
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler

X_train_memory, X_val_memory, y_train_memory, y_val_memory = make_scaler_data(seed=12, spread_shift=4)

display(
    pd.DataFrame(
        {"training SD": X_train_memory.std(axis=0), "validation SD": X_val_memory.std(axis=0)},
        index=["hippocampal volume (mm³)", "baseline voltage (µV)"],
    ).round(1)
)
print(f"{len(X_train_memory)} training rows, {len(X_val_memory)} validation rows")
""",
            "wp74-111-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The mistake is **`.fit(X_train_val_memory)`**: the scaler learns its mean and
SD from both sets. The validation rows then influence how they are measured
themselves.
""",
            "wp74-111-example-label",
        ),
        SCALER.example("wp74-111-example"),
        _your_code("Fit the scaler on the correct rows", "Which rows would exist before the later session was recorded?", "wp74-111-repair-label"),
        SCALER.editable("wp74-111-repair"),
        *_question("q-scaler-leakage", "wp74-111-question"),
        *_explore(
            "How strongly do the two sessions differ?",
            """
Move the slider to change how much more the voltage varies in the validation
session. At 1 the sessions are alike, and the mistake makes almost no
difference to the score. It is still leakage: the workflow used rows that
should not have been available.
""",
            "explore_scaler()",
            "wp74-111-activity",
        ),
        md(
            """
After the repair the error is *higher*, and that is the useful answer: this
model would have struggled in the later session. The leak hid the problem.

Ordinary linear regression with an intercept would hide this mistake
completely. Its predictions do not change when a feature is rescaled, so both
scalers would give the same score.
""",
            "wp74-111-summary",
        ),
        md(
            """
#### 1.1.2 Fitting PCA on training and validation rows

**Prediction question:** can activity in 50 brain regions, reduced to 10
principal components, predict the anxiety score of new participants?

**What to expect:** PCA fitted on both sets rebuilds the validation rows more
accurately, because its directions were partly fitted to them. This is
**reconstruction**. Whether the **prediction** of the anxiety score improves
is a separate question, and it can go either way.

Scaling uses training rows only in both versions, so only the PCA rows
differ. We also simulate 1,000 independent participants to see whether any
gain transfers.

🟦 **RUN FIRST** · Simulate the brain regions
""",
            "wp74-112-intro",
        ),
        code(
            """
from sklearn.decomposition import PCA
from sklearn.linear_model import LinearRegression

regions = make_region_data(seed=12)
raw_train_regions, raw_val_regions, raw_fresh_regions = regions[:3]
y_train_regions, y_val_regions, y_fresh_regions = regions[3:]

region_scaler = StandardScaler().fit(raw_train_regions)  # training rows only, in both versions
X_train_regions = region_scaler.transform(raw_train_regions)
X_val_regions = region_scaler.transform(raw_val_regions)
print("training:", X_train_regions.shape, "  validation:", X_val_regions.shape, "  independent:", raw_fresh_regions.shape)
""",
            "wp74-112-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The mistake is **`.fit(X_train_val_regions)`**: the validation participants
help to choose the directions that are later used to describe them.
""",
            "wp74-112-example-label",
        ),
        PCA_ROWS.example("wp74-112-example"),
        _your_code("Fit PCA on the correct rows", "Keep 10 components, and use the same fitted PCA for both sets.", "wp74-112-repair-label"),
        PCA_ROWS.editable("wp74-112-repair"),
        *_question("q-pca-rows", "wp74-112-question"),
        *_explore(
            "Components and training size",
            """
Compare the size of the gain on the validation rows with the gain on
independent rows. Some of it does transfer, because PCA simply had more rows
to learn from. The rest exists only for the rows that were used in the fit.
""",
            "explore_pca_rows()",
            "wp74-112-activity",
        ),
        md(
            """
#### 1.1.3 Selecting features before cross-validation

**Prediction question:** can voxel activity tell which of two tasks a person
performed, for 100 independent observations?

**In these simulated data the answer is no.** The labels are random and all
10,000 voxels are independent noise, so honest accuracy is close to 50%.

**What to expect:** choosing the 20 "best" voxels with all the labels, and
cross-validating afterwards, produces an impressive accuracy from nothing.

🟦 **RUN FIRST** · Simulate noise voxels and random labels
""",
            "wp74-113-intro",
        ),
        code(
            """
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline

voxels, task_labels = make_voxel_noise(seed=12)
folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)  # the same folds for both versions
print("voxel table:", voxels.shape, "  observations per label:", np.bincount(task_labels))
""",
            "wp74-113-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The mistake is **`voxel_selector.fit_transform(voxels, task_labels)`** before
cross-validation. The selector sees the labels of every row, including the
rows that each fold later uses for validation. As a consequence, the
cross-validated model never repeats the selection.
""",
            "wp74-113-example-label",
        ),
        SELECTION.example("wp74-113-example"),
        _your_code(
            "Move the selection inside cross-validation",
            "Two lines need a change: what cross-validation receives, and which steps it refits in every fold. `make_pipeline` accepts several steps in order.",
            "wp74-113-repair-label",
        ),
        SELECTION.editable("wp74-113-repair"),
        *_question("q-selection", "wp74-113-question"),
        *_explore(
            "How many voxels are available?",
            """
Increase the number of available noise voxels. Then choose 10 available
voxels and select 10 or more: nothing is left to select, and both workflows
agree.
""",
            "explore_selection()",
            "wp74-113-activity",
        ),
        md(
            """
This is known as **circular analysis** or "double dipping". It happens when
voxels are chosen for responding to a contrast and the same data are then used
to test that contrast.

The scaler and PCA examples were **unsupervised** leaks, since only the
validation *inputs* were used. Here the validation *labels* were used, a
**supervised** leak, and it can create accuracy where no signal exists.
""",
            "wp74-113-summary",
        ),
    ]


# --- 1.2 Target leakage -----------------------------------------------------------

TARGET_COLUMN = Repair(
    "target_column",
    """
feature_columns = [
    "sleep_hours", "caffeine_mg", "age_years", "alpha_power_uV2",
    "reaction_time_ms",  # ⚠ MISTAKE — this is the outcome itself
]

model = LinearRegression().fit(sleep_train[feature_columns], sleep_train["reaction_time_ms"])
predicted = model.predict(sleep_test[feature_columns])
print(f"Test R²: {r2_score(sleep_test['reaction_time_ms'], predicted):.3f}")
""",
    ["feature_columns", "model", "predicted"],
    {
        '"reaction_time_ms",  # ⚠ MISTAKE — this is the outcome itself': '# reaction_time_ms is the outcome, so it is not an input'
    },
)

TARGET_PCA = Repair(
    "target_pca",
    """
feature_columns = [
    "frontal", "parietal", "temporal", "occipital",
    "attention_score",  # ⚠ MISTAKE — this is the outcome itself
]

scaler = StandardScaler().fit(network_train[feature_columns])  # training rows only
pca = PCA(n_components=1).fit(scaler.transform(network_train[feature_columns]))  # training rows only
train_component = pca.transform(scaler.transform(network_train[feature_columns]))
test_component = pca.transform(scaler.transform(network_test[feature_columns]))

model = LinearRegression().fit(train_component, network_train["attention_score"])
predicted = model.predict(test_component)
print(f"Test R²: {r2_score(network_test['attention_score'], predicted):.3f}")
""",
    ["feature_columns", "scaler", "pca", "predicted"],
    {
        '"attention_score",  # ⚠ MISTAKE — this is the outcome itself': '# attention_score is the outcome, so it is not an input'
    },
)


def _section_12() -> list:
    return [
        md(
            """
### 1.2 Target leakage

The rows can be split perfectly and the result can still be useless, if one
of the *columns* contains the answer.
""",
            "wp74-120-header",
        ),
        md(
            """
#### 1.2.1 Including y directly in X

**Prediction question:** can sleep, caffeine, age, and EEG alpha power predict
a person's reaction time?

**What to expect:** if the measured reaction time stays among the inputs, the
model copies it and scores almost perfectly, even on held-out rows.

🟦 **RUN FIRST** · Simulate the sleep study
""",
            "wp74-121-intro",
        ),
        code(
            """
from sklearn.metrics import r2_score

sleep_table = make_sleep_table(seed=12)  # reaction_time_ms, the outcome, is already a column
sleep_train, sleep_test = sleep_table.iloc[:140], sleep_table.iloc[140:]
display(sleep_table.head().round(1))
print(f"{len(sleep_train)} training rows, {len(sleep_test)} test rows")
""",
            "wp74-121-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The mistake is **`"reaction_time_ms"`** in the feature list. To use this model
for a new person, we would have to know the reaction time we want to predict.
""",
            "wp74-121-example-label",
        ),
        TARGET_COLUMN.example("wp74-121-example"),
        _your_code("Repair the feature list", "The same list is used for the training and the test rows, so one change repairs both. A repair can also mean deleting a line.", "wp74-121-repair-label"),
        TARGET_COLUMN.editable("wp74-121-repair"),
        *_question("q-target-column", "wp74-121-question"),
        *_explore(
            "Make reaction time harder to predict",
            """
Add noise to reaction time. Honest performance falls, as it should. The
leaking model stays almost perfect whatever the noise. A score that never
reacts to the difficulty of the problem is a warning sign.
""",
            "explore_target_column()",
            "wp74-121-activity",
        ),
        md(
            """
#### 1.2.2 Including y before PCA

**Prediction question:** can the activity of four correlated brain networks,
summarized by **one** principal component, predict an attention score?

**What to expect:** the outcome is now hidden inside a component, so no column
looks suspicious. The component still carries it, and performance is too good.
Scaling and PCA are fitted on training rows only in both versions, so careful
row handling does not protect us here.

🟦 **RUN FIRST** · Simulate the network data
""",
            "wp74-122-intro",
        ),
        code(
            """
network_table = make_network_table(seed=12)
network_train, network_test = network_table.iloc[:140], network_table.iloc[140:]
display(network_table.head().round(2))
print(f"{len(network_train)} training rows, {len(network_test)} test rows")
""",
            "wp74-122-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The mistake is **`"attention_score"`** in the list of columns given to the
scaler and PCA. Every row then needs its own outcome before it can be
transformed, including each test row.
""",
            "wp74-122-example-label",
        ),
        TARGET_PCA.example("wp74-122-example"),
        _your_code("Remove the outcome before both transforms", "Keep one component, and compare the loadings afterwards.", "wp74-122-repair-label"),
        TARGET_PCA.editable("wp74-122-repair"),
        *_question("q-pca-deployment", "wp74-122-question"),
        *_explore(
            "A result that knows the answer",
            """
Change the number of components kept. The orange bar is the weight of the
outcome in component 1.
""",
            "explore_target_pca()",
            "wp74-122-activity",
        ),
    ]


# --- 1.3 Model selection mistakes ----------------------------------------------------

TREE = Repair(
    "tree",
    """
train_mse_by_depth, val_mse_by_depth = [], []
for depth in depth_grid:
    tree = DecisionTreeRegressor(max_depth=depth, random_state=0).fit(X_train_firing, y_train_firing)
    train_mse_by_depth.append(mean_squared_error(y_train_firing, tree.predict(X_train_firing)))
    val_mse_by_depth.append(mean_squared_error(y_val_firing, tree.predict(X_val_firing)))

best_index = int(np.argmin(train_mse_by_depth))  # ⚠ MISTAKE — training error rewards memorizing the training rows
selected_depth = depth_grid[best_index]
print(f"Selected depth: {selected_depth}")
""",
    ["train_mse_by_depth", "val_mse_by_depth", "selected_depth"],
    {
        "best_index = int(np.argmin(train_mse_by_depth))  # ⚠ MISTAKE — training error rewards memorizing the training rows": "best_index = int(np.argmin(val_mse_by_depth))  # lowest validation error"
    },
)

ALPHA = Repair(
    "alpha",
    """
selection_mse = []
for alpha in alpha_candidates:
    candidate = Ridge(alpha=alpha).fit(X_train_ridge, y_train_ridge)
    candidate_mse = mean_squared_error(y_test_ridge, candidate.predict(X_test_ridge))  # ⚠ MISTAKE — the test rows choose alpha
    selection_mse.append(candidate_mse)

selected_alpha = alpha_candidates[int(np.argmin(selection_mse))]
selected_model = Ridge(alpha=selected_alpha).fit(X_train_ridge, y_train_ridge)
reported_test_mse = mean_squared_error(y_test_ridge, selected_model.predict(X_test_ridge))
print(f"Selected alpha: {selected_alpha:.3g}   Reported test MSE: {reported_test_mse:.1f} points²")
""",
    ["selection_mse", "selected_alpha", "reported_test_mse"],
    {
        "candidate_mse = mean_squared_error(y_test_ridge, candidate.predict(X_test_ridge))  # ⚠ MISTAKE — the test rows choose alpha": "candidate_mse = mean_squared_error(y_val_ridge, candidate.predict(X_val_ridge))  # validation rows choose alpha"
    },
)

WINNING_CV = Repair(
    "winning_cv",
    """
inner_cv_mse = []
for columns in candidate_region_sets:
    fold_scores = cross_val_score(
        LinearRegression(), X_dev[:, columns], y_dev, cv=cv_folds, scoring="neg_mean_squared_error"
    )
    inner_cv_mse.append(-fold_scores.mean())  # MSE: lower is better

winner = int(np.argmin(inner_cv_mse))
winning_columns = candidate_region_sets[winner]
winning_model = LinearRegression().fit(X_dev[:, winning_columns], y_dev)
reported_mse = inner_cv_mse[winner]  # ⚠ MISTAKE — this score already chose the winner, so it includes good luck
print(f"Winning region set: number {winner + 1}   Reported MSE: {reported_mse:.1f} points²")
""",
    ["inner_cv_mse", "winner", "winning_columns", "reported_mse"],
    {
        "reported_mse = inner_cv_mse[winner]  # ⚠ MISTAKE — this score already chose the winner, so it includes good luck": "reported_mse = mean_squared_error(y_independent, winning_model.predict(X_independent[:, winning_columns]))  # rows that played no part in the choice"
    },
)


def _section_13() -> list:
    return [
        md(
            """
### 1.3 Model selection mistakes

Choosing a model setting is also a form of learning from data. The rows that
make the choice cannot also provide the final score.
""",
            "wp74-130-header",
        ),
        md(
            """
#### 1.3.1 Selecting tree depth by training MSE

**Prediction question:** can a decision tree predict a neuron's firing rate
from stimulus contrast?

**What to expect:** training error keeps falling as the tree gets deeper, so
it chooses the deepest tree. Validation error stops improving once the tree
starts to fit noise.

🟦 **RUN FIRST** · Simulate a noisy, curved response
""",
            "wp74-131-intro",
        ),
        code(
            """
from sklearn.tree import DecisionTreeRegressor

X_train_firing, X_val_firing, X_fresh_firing, y_train_firing, y_val_firing, y_fresh_firing = make_curve_data(seed=12)
depth_grid = [1, 2, 3, 4, 5, 6, 8, 10, 15]
print(f"{len(X_train_firing)} training, {len(X_val_firing)} validation, and {len(X_fresh_firing):,} independent rows")
""",
            "wp74-131-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The loop stores both errors, but the choice uses the wrong one. The mistake is
**`np.argmin(train_mse_by_depth)`**: the lowest training error marks the tree
that memorized the most.
""",
            "wp74-131-example-label",
        ),
        TREE.example("wp74-131-example"),
        _your_code("Repair the selection rule", "Everything you need is already stored by the loop.", "wp74-131-repair-label"),
        TREE.editable("wp74-131-repair"),
        *_question("q-train-vs-val-select", "wp74-131-question-select"),
        *_explore(
            "Which tree gets deployed?",
            """
Switch between the two selection rules, and change the noise in the firing
rate. The right panel scores each frozen choice on independent data.
""",
            "explore_tree()",
            "wp74-131-activity",
        ),
        *_question("q-tree-deploy", "wp74-131-question-deploy"),
        md(
            """
#### 1.3.2 Test-set peeking

**Prediction question:** how well will a Ridge regression, with a chosen
`alpha`, predict the symptom scores of future patients?

**What to expect:** if the test rows choose `alpha`, the winning test MSE is
lower, on average, than the error on truly new patients. In a single study the
two can differ in either direction, because 20 test rows give a noisy score.
The activity therefore averages over 300 simulated studies.

🟦 **RUN FIRST** · Simulate the patients
""",
            "wp74-132-intro",
        ),
        code(
            """
from sklearn.linear_model import Ridge

X_parts, y_parts = make_ridge_data(seed=12)
X_train_ridge, X_val_ridge, X_test_ridge, X_fresh_ridge = X_parts
y_train_ridge, y_val_ridge, y_test_ridge, y_fresh_ridge = y_parts
alpha_candidates = np.logspace(-1, 3, 17)
print(f"{len(X_train_ridge)} training, {len(X_val_ridge)} validation, and {len(X_test_ridge)} test rows; {len(alpha_candidates)} candidate alphas")
""",
            "wp74-132-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The mistake is **`mean_squared_error(y_test_ridge, candidate.predict(X_test_ridge))`**
inside the search. All 17 candidates look at the final test rows, and the best
of those looks is then reported as if it were a single, final one.
""",
            "wp74-132-example-label",
        ),
        ALPHA.example("wp74-132-example"),
        _your_code(
            "Search without the test rows",
            "Which rows may be looked at 17 times? Change both the inputs and the outcomes in the marked line. The last lines then use the test rows once, for the frozen choice.",
            "wp74-132-repair-label",
        ),
        ALPHA.editable("wp74-132-repair"),
        *_question("q-test-peeking", "wp74-132-question"),
        *_explore(
            "Try more and more alphas",
            """
The list of candidates grows outward from `alpha = 10`. With one candidate
there is no choice, and so no optimism. Watch the gap between the two lines as
the search becomes broader.

Peeking does not have to choose a *worse* alpha. In the single study above it
may even choose a better one. What peeking always damages is the **report**:
the winning test MSE is too low as an estimate for new patients.
""",
            "explore_alpha()",
            "wp74-132-activity",
        ),
        md(
            """
If you change a decision after seeing the final score, that score has become
part of model selection. The next final score needs **fresh evaluation data**.
""",
            "wp74-132-summary",
        ),
        md(
            """
#### 1.3.3 Reporting the winning CV score as final performance

**Prediction question:** 30 region sets were proposed in advance. How well will
the best one predict the symptom scores of new patients?

**What to expect:** with cross-validation the test rows stay untouched, but the
*winning* score is still too optimistic. The winner of 30 noisy comparisons is
partly the luckiest one. All scores are MSE, so **lower is better**. As before,
one study can differ from the average, so the activity repeats it 300 times.

🟦 **RUN FIRST** · Simulate the patients and the candidates
""",
            "wp74-133-intro",
        ),
        code(
            """
from sklearn.model_selection import KFold

(X_dev, X_independent, _), (y_dev, y_independent, _) = make_candidate_data(seed=12)
candidate_region_sets = make_candidate_sets()  # 30 fixed sets of 5 regions, chosen without looking at data
cv_folds = KFold(n_splits=5, shuffle=True, random_state=0)
print(f"{len(X_dev)} development rows, {len(X_independent)} untouched test rows, {len(candidate_region_sets)} candidate region sets")
""",
            "wp74-133-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The mistake is **`reported_mse = inner_cv_mse[winner]`**. The score was used to
choose the winner, so it cannot also be an unbiased report of how good the
winner is.
""",
            "wp74-133-example-label",
        ),
        WINNING_CV.example("wp74-133-example"),
        _your_code("Report an independent score", "`winning_model` is already fitted. Score it on `X_independent` and `y_independent`, using the winning columns.", "wp74-133-repair-label"),
        WINNING_CV.editable("wp74-133-repair"),
        md(
            """
🔷 **INSPECT** · Nested cross-validation, when no separate test set is available

Each outer fold repeats the **whole search** inside its own training part, and
then scores that fold's winner on rows the search never saw.
""",
            "wp74-133-nested-label",
        ),
        code(
            """
outer_mse = []
for outer_train, outer_val in KFold(n_splits=5, shuffle=True, random_state=1).split(X_dev):
    X_search, y_search = X_dev[outer_train], y_dev[outer_train]
    # cv_mse gives the same 5-fold score as cross_val_score above, only faster
    search_scores = [cv_mse(X_search, y_search, columns) for columns in candidate_region_sets]
    fold_columns = candidate_region_sets[int(np.argmin(search_scores))]
    fold_model = LinearRegression().fit(X_search[:, fold_columns], y_search)
    outer_mse.append(mean_squared_error(y_dev[outer_val], fold_model.predict(X_dev[outer_val][:, fold_columns])))

print(f"Winning CV score: {min(baseline_winning_cv['inner_cv_mse']):.1f} points²")
print(f"Nested CV score:  {np.mean(outer_mse):.1f} points²")
""",
            "wp74-133-nested",
        ),
        *_question("q-winning-cv", "wp74-133-question"),
        *_explore(
            "More candidates, more optimism",
            """
Each larger set of candidates contains the smaller ones. Nested CV is
somewhat pessimistic here, because each of its models is trained on fewer rows.
""",
            "explore_winning_cv()",
            "wp74-133-activity",
        ),
        md(
            """
**How is this different from test-set peeking?** There, the final test rows
made the choice, so no honest score was left. Here, the choice was made
properly by cross-validation, and the only mistake was to report the score of
that choice as final performance.
""",
            "wp74-133-summary",
        ),
    ]


# --- 1.4 Participants and conditions ---------------------------------------------------


def _split_repair(name: str, factor: str, held: str, levels: str) -> Repair:
    bad_choice = f"held_out_rows = split_rng.choice(len(trials), size=80, replace=False)  # ⚠ MISTAKE — random rows ignore the {factor}"
    bad_mask = f"is_test = np.isin(np.arange(len(trials)), held_out_rows)  # ⚠ MISTAKE — {factor}s end up in both sets"
    return Repair(
        name,
        f"""
split_rng = np.random.default_rng(12)
{bad_choice}
{bad_mask}

train_trials, test_trials = trials[~is_test], trials[is_test]
model = FamiliarPatternModel().fit(train_trials[feature_columns_trials], train_trials["reaction_time_ms"])
predicted = model.predict(test_trials[feature_columns_trials])
test_rmse_ms = mean_squared_error(test_trials["reaction_time_ms"], predicted) ** 0.5
shared = set(test_trials["{factor}"]) & set(train_trials["{factor}"])
print(f"{{is_test.sum()}} test rows   {factor}s in both sets: {{len(shared)}}   Test RMSE: {{test_rmse_ms:.1f}} ms")
""",
        ["is_test", "model", "test_rmse_ms"],
        {
            bad_choice: f"{held} = split_rng.choice({levels}, replace=False)",
            bad_mask: f'is_test = trials["{factor}"].isin({held}).to_numpy()  # every row of the chosen {factor}s',
        },
        compare_args=f', "{factor}"',
    )


PARTICIPANTS = _split_repair("participants", "participant", "held_out_participants", 'trials["participant"].unique(), size=10')
CONDITIONS_SPLIT = _split_repair("conditions", "condition", "held_out_conditions", 'trials["condition"].unique(), size=2')


def _section_14() -> list:
    return [
        md(
            """
### 1.4 Participant leakage and the wrong split for the question

In a simulated reaction-time experiment, 40 participants each complete eight
conditions, A to H, once. That gives 320 rows, sorted by participant and then
condition.

People differ in their EEG patterns and in their speed. Conditions also differ
in both. A model can therefore learn "this pattern belongs to P07, who is
slow". Is that useful or misleading? **It depends on the prediction
question.**

🟦 **RUN FIRST** · Simulate the experiment
""",
            "wp74-140-header",
        ),
        code(
            """
trials = make_trials(seed=12, participant_effect_ms=40, condition_effect_ms=20)
feature_columns_trials = [c for c in trials.columns if c not in ("participant", "condition", "reaction_time_ms")]

display(trials.head(10)[["participant", "condition", "person_eeg_1_uV", "task_eeg_1_uV", "arousal_z", "reaction_time_ms"]].round(1))
print(f"{len(trials)} rows, {trials['participant'].nunique()} participants, {trials['condition'].nunique()} conditions")
print(f"{len(feature_columns_trials)} neural features (six person_eeg, six task_eeg, one arousal). The two ID columns are not features.")
""",
            "wp74-140-data",
        ),
        md(
            """
P01 fills the first eight rows, one per condition, and P02 starts in row nine.

The model compares EEG patterns. For a familiar person or a familiar condition
it recalls the reaction-time difference it has learned. For an unfamiliar one
it falls back to the average, and only the arousal signal still helps.

🟨 **QUESTION** · Choose an answer and check it

**Match each prediction question to a split before you look at any score.**
""",
            "wp74-141-match-label",
        ),
        code(
            """
for question_id in ("q-split-participants", "q-split-conditions", "q-split-cells"):
    show_question(question_id)
""",
            "wp74-141-match",
        ),
        md(
            """
🟫 **ILLUSTRATE** · Three ways to hold out 80 of the 320 cells

| Question | What to hold out | What to check |
|---|---|---|
| New participants doing familiar conditions | Entire participant rows | Zero shared participants, all conditions in training |
| Familiar participants doing new conditions | Entire condition columns, for everyone | Zero shared conditions, all participants in training |
| Missing observations from familiar participants and conditions | Random cells | Both the participant and the condition of every test cell occur in training |

Training cells are blue and test cells are orange.
""",
            "wp74-142-grids-label",
        ),
        code("draw_split_grids(trials)", "wp74-142-grids"),
        md(
            """
#### Repair 1: predicting new participants

**Prediction question:** how well will the model predict people it has never
seen, doing the same eight conditions?

🟦 **RUN FIRST** · The incorrect example

The mistake is **`split_rng.choice(len(trials), size=80, replace=False)`**. It
draws random *rows*, so almost every test participant also has training rows.
The score then describes familiar people.
""",
            "wp74-143-example-label",
        ),
        PARTICIPANTS.example("wp74-143-example"),
        _your_code(
            "Hold out whole participants",
            'Draw 10 participants instead of 80 rows, from `trials["participant"].unique()`. Then mark every row that belongs to them; `.isin(...)` is useful here.',
            "wp74-143-repair-label",
        ),
        PARTICIPANTS.editable("wp74-143-repair"),
        md(
            """
#### Repair 2: predicting new conditions

**Prediction question:** how well will the model predict the same 40 people in
conditions that were never part of training?

🟦 **RUN FIRST** · The incorrect example

It is the same split and the same mistake, **`split_rng.choice(len(trials), size=80, replace=False)`**,
but now the problem is that every test *condition* also occurs in training.
""",
            "wp74-144-example-label",
        ),
        CONDITIONS_SPLIT.example("wp74-144-example"),
        _your_code("Hold out whole conditions", "Two complete conditions, across all 40 participants, also give 80 test rows.", "wp74-144-repair-label"),
        CONDITIONS_SPLIT.editable("wp74-144-repair"),
        *_explore(
            "Match the question, the split, and the effects",
            """
Choose a prediction question and a split. Then change how strongly
participants and conditions differ. The random draws stay the same, so only
the strength of the effects changes. Try these:

- Raise only the participant effect. Which split becomes harder?
- Raise only the condition effect. Which split becomes harder now?
- Set both to 0. Do the three splits still differ much?
""",
            "explore_splits()",
            "wp74-145-activity",
        ),
        md(
            """
The three errors estimate **different quantities**. The lowest one is not the
best split; it answers an easier question. A random split is valid when future
rows really will come from familiar participants and familiar conditions.

**Connection to Homework 4.** There, each row is a 30-second EEG epoch, 12
people form the training set, and three people are held out. Any
cross-validation used for tuning must also group the epochs by participant.

One difference matters. Our conditions are part of the *context* in which we
predict reaction time, so a new condition is a sensible question. In sleep
staging, the stages are the *classes* to be predicted. Holding out a complete
stage would ask a standard classifier to name a class it has never seen.
""",
            "wp74-146-summary",
        ),
        *_question("q-sleep-groups", "wp74-146-question"),
    ]


# --- 2 Ignoring feature scale -------------------------------------------------------------

SCALING = Repair(
    "scaling",
    """
knn = KNeighborsRegressor(n_neighbors=10)  # ⚠ MISTAKE — raw units let the noise feature dominate every distance

knn.fit(X_train_age, y_train_age)
predicted = knn.predict(X_val_age)
print(f"Validation MSE: {mean_squared_error(y_val_age, predicted):.1f} years²")
""",
    ["knn", "predicted"],
    {
        "knn = KNeighborsRegressor(n_neighbors=10)  # ⚠ MISTAKE — raw units let the noise feature dominate every distance": "knn = make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=10))  # comparable units, learned from training rows"
    },
)


def _section_2() -> list:
    return [
        md(
            """
## 2. Ignoring Feature Scale

**Prediction question:** can cortical thickness predict age, when the table
also contains one irrelevant feature recorded in large units?

**In these simulated data,** thickness (mm) is a strong predictor, and the
second feature is pure noise. We multiply only that noise feature by 100, as
if it had been stored in a different unit. No information is added or
removed.

**What to expect:** KNN gets much worse, because it measures distance across
all features. Ordinary linear regression and a decision tree barely notice.

🟦 **RUN FIRST** · Simulate the ageing study
""",
            "wp74-200-header",
        ),
        code(
            """
X_train_age, X_val_age, y_train_age, y_val_age = make_scale_data(seed=12, noise_multiplier=100)

display(
    pd.DataFrame(
        {"smallest": X_train_age.min(axis=0), "largest": X_train_age.max(axis=0), "SD": X_train_age.std(axis=0)},
        index=["cortical thickness (mm)", "irrelevant feature (arbitrary units)"],
    ).round(2)
)
""",
            "wp74-200-data",
        ),
        md(
            """
🟦 **RUN FIRST** · The incorrect example

The mistake is using **`KNeighborsRegressor(n_neighbors=10)`** directly on raw
units. A difference of 0.2 mm in thickness is important but numerically tiny
next to a difference of 20 units in noise.
""",
            "wp74-201-example-label",
        ),
        SCALING.example("wp74-201-example"),
        _your_code("Put both features on a comparable scale", "`make_pipeline` can standardize before KNN. Calling `fit` on the pipeline then learns the scaling from the training rows only.", "wp74-201-repair-label"),
        SCALING.editable("wp74-201-repair"),
        *_explore(
            "Rescale the noise feature",
            """
Move the slider from 1 to 1,000. The same participants, noise values, and model
settings are used throughout. The right panel follows one participant and shows
who counts as a neighbor; its axes always use SD units, so the points stay in
place.
""",
            "explore_scaling()",
            "wp74-202-activity",
        ),
        *_question("q-feature-scale", "wp74-203-question"),
        md(
            """
**Why do the models react differently?**

- **KNN** adds up differences across features, so the feature with the largest
  numbers dominates. Standardizing makes its result stable.
- **Ordinary linear regression** with an intercept gives the same predictions
  after rescaling, as long as no feature is redundant. The coefficient changes
  instead: multiply a feature by 100, and its coefficient is divided by 100.
- **Decision trees** split by order, and multiplying by a positive number keeps
  the order.

This is not true of all linear models. Ridge and Lasso penalize the size of the
coefficients, so their predictions do depend on units. Whenever you
standardize, remember Section 1.1.1: **fit the scaler on training rows only**.
""",
            "wp74-204-summary",
        ),
    ]


def _closing() -> list:
    return [
        md(
            """
## Closing

> **Every incorrect example ran successfully and could produce a convincing result.** Before trusting your next analysis, check what was available at prediction time, where each transformation was fitted, how the model was chosen, who or what was held out, and whether feature units affected the fit.
""",
            "wp74-300-closing",
        ),
        md(
            """
### Your own check

> **Which one check from this notebook will you add to your own workflow, and at which step will you do it?**

Double-click this cell to write your answer below, then press Shift+Enter. It
is saved with the rest of your notebook.
""",
            "wp74-301-reflection",
        ),
    ]


# --- assembly -------------------------------------------------------------------------------

REPAIRS = [SCALER, PCA_ROWS, SELECTION, TARGET_COLUMN, TARGET_PCA, TREE, ALPHA, WINNING_CV, PARTICIPANTS, CONDITIONS_SPLIT, SCALING]


def _all_specs(mode: str) -> list:
    return [
        *_title_and_overview(),
        _run_first_notice(),
        _setup_cell(mode),
        *_section_11(),
        *_section_12(),
        *_section_13(),
        *_section_14(),
        *_section_2(),
        *_closing(),
    ]


def build_notebook(mode: str) -> nbformat.NotebookNode:
    nb = new_notebook()
    nb["metadata"] = dict(KERNELSPEC)
    nb["cells"] = [spec.render(mode) if isinstance(spec, Editable) else spec for spec in _all_specs(mode)]
    return nb


def _serialize(mode: str) -> str:
    return nbformat.writes(build_notebook(mode), version=4)


def _write_or_check(path: Path, text: str, write: bool) -> bool:
    if write:
        if path.exists() and path.read_text() == text:
            print(f"up to date: {path.relative_to(REPO_ROOT)}")
            return True
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(f"wrote {path.relative_to(REPO_ROOT)}")
        return True
    else:
        if not path.exists() or path.read_text() != text:
            print(f"stale (run --write): {path.relative_to(REPO_ROOT)}")
            return False
        print(f"OK: up to date: {path.relative_to(REPO_ROOT)}")
        return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument("--write", action="store_true")
    mode_group.add_argument("--check", action="store_true")
    target_group = parser.add_mutually_exclusive_group()
    target_group.add_argument("--student", action="store_true")
    target_group.add_argument("--reference", action="store_true")
    target_group.add_argument("--all", action="store_true")
    args = parser.parse_args()

    do_student = args.student or args.all or not (args.student or args.reference)
    do_reference = args.reference or args.all or not (args.student or args.reference)

    write = args.write
    ok = True
    if do_student:
        text = _serialize("student")
        ok &= _write_or_check(LITE_TEMPLATE_PATH, text, write)
        ok &= _write_or_check(PORTABLE_PATH, text, write)
        ok &= _write_or_check(LITE_FILES_PORTABLE_COPY_PATH, text, write)
    if do_reference:
        text = _serialize("reference")
        ok &= _write_or_check(REFERENCE_PATH, text, write)

    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
