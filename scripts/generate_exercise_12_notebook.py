#!/usr/bin/env python3
"""Generate Exercise 12's JupyterLite template, portable copy, and reference.

"Common Mistakes and Pitfalls" (WP75): nine mistakes on the course ABIDE data,
all predicting age. Every example follows one pattern:

  1. a runnable incorrect example with the offending line marked in place;
  2. ``mistake_* = freeze(...)`` -- an independent copy of its results;
  3. an executable copy of the same block for the student to repair in place,
     ending with a comparison that draws the example's ONE graph;
  4. one checked question.

``Repair`` builds the example, the starter, and the solution from ONE source
block, so the starter can never drift from the incorrect example.

The collapsed setup cell embeds:
  scripts/exercise_12_display.py                  loader, checks, and graphs
  scripts/exercise_12_reference_results.json      results of the repaired code,
      computed by scripts/generate_exercise_12_reference_results.py. They are
      shown, labeled, only while a repair is unverified. The student copy holds
      these numbers instead of the solution code.

Every split uses seed 12 (the exercise number). Seeds, sample sizes, candidate
lists, and the cortical subset were fixed before any result was looked at.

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
import textwrap
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

REPO_ROOT = Path(__file__).resolve().parents[1]
DISPLAY_PATH = REPO_ROOT / "scripts" / "exercise_12_display.py"
COLUMNS_PATH = REPO_ROOT / "book" / "lite" / "files" / "data" / "abide_age_brain.manifest.json"
RESULTS_PATH = REPO_ROOT / "scripts" / "exercise_12_reference_results.json"

LITE_TEMPLATE_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_12.ipynb"
PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_12" / "exercise_12_portable.ipynb"
LITE_FILES_PORTABLE_COPY_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_12_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_12_reference.ipynb"

TEMPLATE_VERSION = 3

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

    ``block`` is the incorrect code and ``result`` the expression both versions
    freeze. ``fixes`` maps each incorrect line (without its indentation) to the
    corrected line(s).
    """

    def __init__(self, name: str, block: str, result: str, fixes: dict[str, str]):
        self.name, self.block, self.result, self.fixes = name, block.strip(), result, fixes
        for bad in fixes:
            assert self.block.count(bad) == 1 and MISTAKE in bad, bad

    @property
    def tag(self) -> str:
        return f"wp75-repair-{self.name}"

    def _editable(self, block: str) -> str:
        return f"{block}\n\nyour_{self.name} = {self.result}\ncompare_{self.name}(mistake_{self.name}, your_{self.name})"

    @property
    def fixed_block(self) -> str:
        fixed = self.block
        for bad, good in self.fixes.items():
            fixed = fixed.replace(bad, good)
        return fixed

    def example(self, cell_id: str) -> dict:
        return code(f"{self.block}\n\nmistake_{self.name} = {self.result}", cell_id)

    def editable(self, cell_id: str) -> "Editable":
        return Editable(f"{STARTER_COMMENT}\n" + self._editable(self.block), self._editable(self.fixed_block), cell_id, self.tag)


class Editable:
    """The one cell per example that differs between student and reference."""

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


# Question content lives here, not in the visible cell that displays it.
# Every option list has its correct answer first; show_question shuffles the
# displayed order with a fixed, per-question seed.
_QUESTIONS = {
    "q-scaler": dict(
        shuffle_seed=2,
        prompt="The scaler never saw anyone's age. Why is fitting it on the validation rows still a mistake?",
        options=[
            "Its mean and SD depend on the participants who later score the model, so the evaluation is no longer separate.",
            "It is not a mistake, because only the outcome can leak.",
            "The validation ages were copied into the training rows.",
        ],
        correct_index=0,
        feedback_correct="Correct: any step that learns from data belongs to the training rows, even when the resulting change in MSE is small.",
    ),
    "q-pca": dict(
        shuffle_seed=4,
        prompt="Which rows may PCA use when it learns its components?",
        options=[
            "Only the training rows. The validation rows are transformed with components that are already fixed.",
            "All rows, because PCA does not use age.",
            "Only the validation rows, because they are the ones being scored.",
        ],
        correct_index=0,
        feedback_correct="Correct: split first, fit PCA on the training rows, and then only transform the validation rows.",
    ),
    "q-selection": dict(
        shuffle_seed=9,
        prompt="Which information did the incorrect ranking use that a fair evaluation must hide?",
        options=[
            "The ages of the validation participants.",
            "The cortical thickness of the training participants.",
            "The number of features that were kept.",
        ],
        correct_index=0,
        feedback_correct="Correct: features were chosen partly because they match the ages that later score the model.",
    ),
    "q-target-column": dict(
        shuffle_seed=3,
        prompt="You want to predict the age of a new person from a brain scan. Where would the AGE_AT_SCAN input come from?",
        options=[
            "Nowhere: it is exactly what we want to predict, so the model cannot be used.",
            "From the training participants' average age.",
            "From the scaler, once it is fitted on the training rows.",
        ],
        correct_index=0,
        feedback_correct="Correct: an almost perfect score that needs the answer as an input says nothing about prediction.",
    ),
    "q-target-pca": dict(
        shuffle_seed=5,
        prompt="The scaler and PCA were fitted on training rows only. Why did that not prevent this mistake?",
        options=[
            "Every validation row still carries its own age into the components, whichever rows the PCA was fitted on.",
            "PCA should have been fitted on all rows.",
            "Five components are too few to hide age.",
        ],
        correct_index=0,
        feedback_correct="Correct: fitting on training rows protects against one kind of leak. The list of inputs must be valid too.",
    ),
    "q-tree": dict(
        shuffle_seed=14,
        prompt="Why did training MSE choose such a deep tree?",
        options=[
            "A deeper tree can always fit the training participants more closely, including their noise.",
            "Deep trees always predict new participants better.",
            "The test participants were used to choose the depth.",
        ],
        correct_index=0,
        feedback_correct="Correct: training error keeps falling with depth. Validation error shows when the extra depth stops helping.",
    ),
    "q-alpha": dict(
        shuffle_seed=7,
        prompt="When did the test set stop being a fair final evaluation?",
        options=[
            "As soon as its scores were used to choose alpha.",
            "Only when the final MSE was printed.",
            "Never, because no model was fitted on the test rows.",
        ],
        correct_index=0,
        feedback_correct="Correct: a score that guides a choice is part of model selection. The chosen model may still be good, but its reported score is no longer independent.",
    ),
    "q-winning-cv": dict(
        shuffle_seed=11,
        prompt="The test participants were never touched here. Why can the winning CV score still be too optimistic?",
        options=[
            "The winner is partly the candidate that was luckiest in these folds, and its score includes that luck.",
            "Cross-validation always trains on the validation fold.",
            "The scaler was fitted outside the folds.",
        ],
        correct_index=0,
        feedback_correct="Correct: the best of several noisy scores tends to be a lucky one. Participants who played no part in the choice give a fair report.",
    ),
    "q-scaling": dict(
        shuffle_seed=18,
        prompt="Which models changed after standardization, and why?",
        options=[
            "KNN changed because its distances depend on units. The linear regression and tree predictions stayed the same or almost the same.",
            "All three changed, because every model needs features on the same scale.",
            "None changed, because standardization keeps the order of the values.",
        ],
        correct_index=0,
        feedback_correct="Correct: KNN adds up differences across features. Ordinary regression adjusts its coefficients, and trees split by order.",
    ),
}


def show_question(question_id):
    q = _QUESTIONS[question_id]
    seed = q["shuffle_seed"]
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


def _results_literal() -> str:
    results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))["results"]
    return (
        "# Results of the correct version of each example, computed in advance on\n"
        "# the same ABIDE participants. Shown only until your own repair is verified.\n"
        'CORRECT_REFERENCE = json.loads("""' + json.dumps(results, separators=(",", ":")).replace('],"', '],\n"') + '""")'
    )


def _columns_literal() -> str:
    """The course's 360 cortical-thickness columns, in the course's own order."""
    names = json.loads(COLUMNS_PATH.read_text(encoding="utf-8"))["predictor_columns"]
    return 'CORTICAL_COLUMNS = """\n' + textwrap.fill(" ".join(names), 110, break_on_hyphens=False) + '\n""".split()'


def _setup_cell(mode: str) -> dict:
    parts = [SETUP_IMPORTS, SETUP_QUESTIONS, _results_literal(), _columns_literal(), _embedded(DISPLAY_PATH)]
    return code("\n\n\n".join(parts), "wp75-000-setup", hidden=True)


def _question(question_id: str, cell_id: str) -> list[dict]:
    return [
        md("🟨 **QUESTION** · Choose an answer and check it", f"{cell_id}-label"),
        code(f'show_question("{question_id}")', cell_id),
    ]


def _example_label(text: str, cell_id: str) -> dict:
    return md(f"🟦 **RUN FIRST** · The incorrect example\n\n{text.strip()}", cell_id)


def _your_code(description: str, hint: str, cell_id: str) -> dict:
    return md(
        f"""
🟧 **YOUR CODE** · {description}

**YOUR CODE HERE — repair the marked line(s).** This is a working copy of the
mistake. {hint.strip()}
""",
        cell_id,
    )


# --- opening ------------------------------------------------------------------


def _opening(mode: str) -> list:
    return [
        md("# Exercise 12: Common Mistakes and Pitfalls", "wp75-001-title"),
        md(
            """
> **Every mistake here runs successfully and can produce a plausible score. We will predict age from ABIDE and change one decision at a time.**
""",
            "wp75-002-callout",
        ),
        md(
            """
## What this notebook covers

1. **Leaky pipelines:** preprocessing leakage, target leakage, and model selection mistakes
2. **Ignoring feature scales**

For each mistake:

1. Run the incorrect example. The offending line is marked `# ⚠ MISTAKE`.
2. In the copy below it, overwrite only the marked line(s) and run the cell again.
3. Compare both versions in the graph, and answer one question.

Until your repair is verified, the graph shows a **correct reference** that was
computed in advance. After that, it shows **your own results**. Your code is
checked by what it did, not by its score: a correct pipeline can have the same
MSE as the mistake, or a worse one.

**Prerequisites:** Exercises 2, 3, 5, 6, and 8.
""",
            "wp75-003-overview",
        ),
        md(
            """
🟦 **RUN FIRST** · One-time setup, collapsed below

This cell loads the questions, graphs, and checks. Click the `...` to see it.
""",
            "wp75-000a-run-first",
        ),
        _setup_cell(mode),
        md(
            """
🟦 **RUN FIRST** · Load the ABIDE data

Each row is one participant. We predict `AGE_AT_SCAN` in years from the
thickness of 360 cortical regions (mm). All scores are **MSE in years²: lower
is better**.
""",
            "wp75-010-data-label",
        ),
        code(
            """
import math

import numpy as np
import pandas as pd

from sklearn.decomposition import PCA
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

abide = load_abide_table()
cortical_columns = [column for column in abide.columns if column.startswith("fsCT_")]
X = abide[cortical_columns].to_numpy()
y = abide["AGE_AT_SCAN"].to_numpy()


def random_splits(sizes, n_splits):
    \"\"\"Draw separate groups of row numbers, without repeating a participant within a split.\"\"\"
    rng = np.random.default_rng(12)
    for _ in range(n_splits):
        shuffled_rows = rng.permutation(len(abide))[: sum(sizes)]
        yield np.split(shuffled_rows, np.cumsum(sizes)[:-1])


print(f"{len(abide)} participants, {len(cortical_columns)} cortical features, ages {y.min():.1f} to {y.max():.1f} years")
""",
            "wp75-010-data",
        ),
    ]


# --- 1.1 Preprocessing leakage --------------------------------------------------

SCALER = Repair(
    "scaler",
    """
def knn_on_one_split(train_rows, validation_rows):
    X_train, X_validation = X[train_rows], X[validation_rows]
    y_train, y_validation = y[train_rows], y[validation_rows]

    scaler = StandardScaler().fit(np.vstack([X_train, X_validation]))  # ⚠ MISTAKE — validation rows set the mean and SD
    knn = KNeighborsRegressor(n_neighbors=5).fit(scaler.transform(X_train), y_train)
    predicted_age = knn.predict(scaler.transform(X_validation))
    return scaler, knn, mean_squared_error(y_validation, predicted_age)


mse_by_size = {size: [knn_on_one_split(*split)[-1] for split in splits] for size, splits in splits_by_size.items()}
print(f"50 training participants: mean validation MSE {np.mean(mse_by_size[50]):.2f} years²")
""",
    "freeze(dict(function=knn_on_one_split, mse=mse_by_size))",
    {
        "scaler = StandardScaler().fit(np.vstack([X_train, X_validation]))  # ⚠ MISTAKE — validation rows set the mean and SD": "scaler = StandardScaler().fit(X_train)  # training rows only",
    },
)

PCA_REPAIR = Repair(
    "pca",
    """
def predict_age_with_pca(n_components):
    pca = PCA(n_components=n_components, svd_solver="full")
    component_scores = pca.fit_transform(X_train_val)  # ⚠ MISTAKE — PCA learns from every row
    train_scores, validation_scores, train_ages, validation_ages = train_test_split(  # ⚠ MISTAKE — the split comes too late
        component_scores, y_train_val, test_size=0.25, random_state=12
    )
    model = LinearRegression().fit(train_scores, train_ages)
    return pca, model, model.predict(validation_scores)


pca_results = {n_components: predict_age_with_pca(n_components) for n_components in component_counts}
print(f"10 components: validation MSE {mean_squared_error(y_validation, pca_results[10][-1]):.2f} years²")
""",
    "freeze(pca_results)",
    {
        """component_scores = pca.fit_transform(X_train_val)  # ⚠ MISTAKE — PCA learns from every row
    train_scores, validation_scores, train_ages, validation_ages = train_test_split(  # ⚠ MISTAKE — the split comes too late
        component_scores, y_train_val, test_size=0.25, random_state=12
    )""": """raw_train, raw_validation, train_ages, validation_ages = train_test_split(
        X_train_val, y_train_val, test_size=0.25, random_state=12
    )
    train_scores = pca.fit_transform(raw_train)
    validation_scores = pca.transform(raw_validation)"""
    },
)

SELECTION = Repair(
    "selection",
    """
def predict_age_with_top_features(top_percent):
    correlations = X_train_val.corrwith(y_train_val).abs()  # ⚠ MISTAKE — validation ages influence the ranking
    ranked_columns = correlations.dropna().sort_values(ascending=False, kind="stable").index
    n_selected = math.ceil(len(cortical_columns) * top_percent / 100)
    strongest = set(ranked_columns[:n_selected])
    selected_columns = [column for column in cortical_columns if column in strongest]

    model = make_pipeline(StandardScaler(), Ridge(alpha=10)).fit(X_train[selected_columns], y_train)
    return correlations, selected_columns, model, model.predict(X_validation[selected_columns])


selection_results = {top_percent: predict_age_with_top_features(top_percent) for top_percent in top_percents}
print(f"Top 10% of features: validation MSE {mean_squared_error(y_validation, selection_results[10][-1]):.2f} years²")
""",
    "freeze(selection_results)",
    {
        "correlations = X_train_val.corrwith(y_train_val).abs()  # ⚠ MISTAKE — validation ages influence the ranking": "correlations = X_train.corrwith(y_train).abs()  # training rows only",
    },
)


def _section_11() -> list:
    return [
        md(
            """
## 1. Leaky Pipelines

A pipeline leaks when a decision uses information that would not be available
for a new participant.

### 1.1 Preprocessing leakage

#### 1.1.1 Fitting the scaler before splitting

KNN predicts age from the five most similar participants, so features are
standardized first. **Which rows should set the mean and SD?**

🟦 **RUN FIRST** · Draw 100 random splits for each training size

Each split has one validation participant for every four training participants.
Both versions use exactly the same splits.
""",
            "wp75-111-intro",
        ),
        code(
            """
training_sizes = [20, 50, 100, 200, 500]
splits_by_size = {size: list(random_splits([size, size // 4], n_splits=100)) for size in training_sizes}
""",
            "wp75-111-data",
        ),
        _example_label("The mistake is **`.fit(np.vstack([X_train, X_validation]))`**: the scaler also learns from the validation rows.", "wp75-111-example-label"),
        SCALER.example("wp75-111-example"),
        _your_code(
            "Fit the scaler on the right rows",
            """
Then move the slider to change the number of training participants.

Each point is one split. A point **below** the line means that the mistake had
the lower MSE, so it looked better than the correct version. **Do the points move closer to the line as
the sample grows?** Small samples also have few validation participants, so
their scores are noisier.""",
            "wp75-111-repair-label",
        ),
        SCALER.editable("wp75-111-repair"),
        *_question("q-scaler", "wp75-111-question"),
        md(
            """
#### 1.1.2 Fitting PCA before splitting

PCA summarizes the 360 regions with a few components, and linear regression
predicts age from them. All regions are already in mm, so PCA is the only
fitted preprocessing step.

🟦 **RUN FIRST** · One shared split for Sections 1.1.2 to 1.2.2
""",
            "wp75-112-intro",
        ),
        code(
            """
X_train_val, y_train_val = abide[cortical_columns], abide["AGE_AT_SCAN"]
train_rows, validation_rows = train_test_split(np.arange(len(abide)), test_size=0.25, random_state=12)
X_train, X_validation = X_train_val.iloc[train_rows], X_train_val.iloc[validation_rows]
y_train, y_validation = y_train_val.iloc[train_rows], y_train_val.iloc[validation_rows]

component_counts = [2, 5, 10, 20, 50]
print(f"{len(train_rows)} training participants, {len(validation_rows)} validation participants")
""",
            "wp75-112-data",
        ),
        _example_label("The mistake is the order: **`pca.fit_transform(X_train_val)`** runs before the rows are split.", "wp75-112-example-label"),
        PCA_REPAIR.example("wp75-112-example"),
        _your_code(
            "Split first, then fit PCA",
            """
Overwrite everything from the first marked line to the closing bracket. Split
`X_train_val` with the same `test_size` and `random_state`. The next lines need
`train_scores`, `validation_scores`, and `train_ages`.

With this many participants the two versions can be very close. **Does the
mistake always have the lower MSE?**""",
            "wp75-112-repair-label",
        ),
        PCA_REPAIR.editable("wp75-112-repair"),
        *_question("q-pca", "wp75-112-question"),
        md(
            """
#### 1.1.3 Selecting features using validation labels

Instead of using all 360 regions, we keep those with the strongest correlation
with age, and then fit Ridge regression. **Whose ages may decide which regions
are kept?**

🟦 **RUN FIRST** · The percentages to compare
""",
            "wp75-113-intro",
        ),
        code("top_percents = [1, 5, 10, 20, 50, 100]", "wp75-113-data"),
        _example_label("The mistake is **`X_train_val.corrwith(y_train_val)`**: the ranking uses the ages of the validation participants.", "wp75-113-example-label"),
        SELECTION.example("wp75-113-example"),
        _your_code("Rank the features without the validation ages", "Then move the slider. **Why must both versions agree at 100%?**", "wp75-113-repair-label"),
        SELECTION.editable("wp75-113-repair"),
        *_question("q-selection", "wp75-113-question"),
    ]


# --- 1.2 Target leakage ------------------------------------------------------------

TARGET_COLUMN = Repair(
    "target_column",
    """
input_columns = cortical_columns + ["AGE_AT_SCAN"]  # ⚠ MISTAKE — the answer is one of the inputs

model = LinearRegression().fit(abide.loc[train_rows, input_columns], y_train)
predicted_age = model.predict(abide.loc[validation_rows, input_columns])
print(f"Validation MSE: {mean_squared_error(y_validation, predicted_age):.2f} years²")
""",
    "freeze(dict(input_columns=input_columns, model=model, predicted_age=predicted_age))",
    {'input_columns = cortical_columns + ["AGE_AT_SCAN"]  # ⚠ MISTAKE — the answer is one of the inputs': "input_columns = cortical_columns"},
)

TARGET_PCA = Repair(
    "target_pca",
    """
input_columns = cortical_subset + ["AGE_AT_SCAN"]  # ⚠ MISTAKE — age enters the components

model = make_pipeline(StandardScaler(), PCA(n_components=5, svd_solver="full"), LinearRegression())
model.fit(abide.loc[train_rows, input_columns], y_train)  # every step is fitted on training rows only
predicted_age = model.predict(abide.loc[validation_rows, input_columns])
print(f"Validation MSE: {mean_squared_error(y_validation, predicted_age):.2f} years²")
""",
    "freeze(dict(input_columns=input_columns, model=model, predicted_age=predicted_age))",
    {'input_columns = cortical_subset + ["AGE_AT_SCAN"]  # ⚠ MISTAKE — age enters the components': "input_columns = cortical_subset"},
)


def _section_12() -> list:
    return [
        md(
            """
### 1.2 Target leakage

#### 1.2.1 Including age in X

The rows are now split correctly. **What if the list of inputs contains the
answer?**
""",
            "wp75-121-intro",
        ),
        _example_label('The mistake is **`+ ["AGE_AT_SCAN"]`**: the model receives the age that it should predict.', "wp75-121-example-label"),
        TARGET_COLUMN.example("wp75-121-example"),
        _your_code("Remove the answer from the inputs", "Expect a worse score, and a model that can actually be used.", "wp75-121-repair-label"),
        TARGET_COLUMN.editable("wp75-121-repair"),
        *_question("q-target-column", "wp75-121-question"),
        md(
            """
#### 1.2.2 Including age in PCA

The same mistake is harder to see when age is hidden inside components. This
example uses 20 regions, evenly spaced along the table and chosen without
looking at any result.

🟦 **RUN FIRST** · Choose the 20 regions
""",
            "wp75-122-intro",
        ),
        code(
            """
def evenly_spaced_columns(count):
    positions = np.linspace(0, len(cortical_columns) - 1, count).round().astype(int)
    return [cortical_columns[position] for position in positions]


cortical_subset = evenly_spaced_columns(20)
""",
            "wp75-122-data",
        ),
        _example_label('The mistake is **`+ ["AGE_AT_SCAN"]`** again. This time the scaler and PCA are fitted on training rows only.', "wp75-122-example-label"),
        TARGET_PCA.example("wp75-122-example"),
        _your_code("Remove age before the PCA", "**What would this pipeline need to know about a new person?**", "wp75-122-repair-label"),
        TARGET_PCA.editable("wp75-122-repair"),
        *_question("q-target-pca", "wp75-122-question"),
    ]


# --- 1.3 Model selection mistakes ------------------------------------------------------

TREE = Repair(
    "tree",
    """
trees, training_mse, validation_mse = [], [], []
for depth in candidate_depths:
    tree = DecisionTreeRegressor(max_depth=depth, random_state=12).fit(X[tree_train_rows], y[tree_train_rows])
    trees.append(tree)
    training_mse.append(mean_squared_error(y[tree_train_rows], tree.predict(X[tree_train_rows])))
    validation_mse.append(mean_squared_error(y[tree_validation_rows], tree.predict(X[tree_validation_rows])))

best = int(np.argmin(training_mse))  # ⚠ MISTAKE — training error always favors deeper trees

selected_depth = candidate_depths[best]
predicted_age = trees[best].predict(X[tree_test_rows])
print(f"Depth {selected_depth}: test MSE {mean_squared_error(y[tree_test_rows], predicted_age):.2f} years²")
""",
    """freeze(dict(
    trees=trees, training_mse=training_mse, validation_mse=validation_mse,
    selected_depth=selected_depth, predicted_age=predicted_age,
))""",
    {"best = int(np.argmin(training_mse))  # ⚠ MISTAKE — training error always favors deeper trees": "best = int(np.argmin(validation_mse))"},
)

ALPHA = Repair(
    "alpha",
    """
chosen, reported_mse, audit_mse = [], [], []
for (_, validation, test, audit), models in zip(ridge_partitions, fitted_ridge_models):
    deciding_rows = test  # ⚠ MISTAKE — the test participants choose alpha
    candidate_mse = [mean_squared_error(y[deciding_rows], model.predict(X[deciding_rows])) for model in models]
    best = int(np.argmin(candidate_mse))

    chosen.append(best)
    reported_mse.append(mean_squared_error(y[test], models[best].predict(X[test])))
    audit_mse.append(mean_squared_error(y[audit], models[best].predict(X[audit])))

print(f"Mean reported test MSE: {np.mean(reported_mse):.2f}   Mean audit MSE: {np.mean(audit_mse):.2f} years²")
""",
    "freeze(dict(chosen=chosen, reported_mse=reported_mse, audit_mse=audit_mse))",
    {"deciding_rows = test  # ⚠ MISTAKE — the test participants choose alpha": "deciding_rows = validation"},
)

WINNING_CV = Repair(
    "winning_cv",
    """
reported_mse = []
for search in cv_searches:
    X_test, y_test = X[search["test_rows"]], y[search["test_rows"]]
    score = min(search["cv_mse"])  # ⚠ MISTAKE — the score that picked the winner is also the report
    reported_mse.append(score)

print(f"Mean reported MSE: {np.mean(reported_mse):.2f} years²")
""",
    "freeze(dict(reported_mse=reported_mse))",
    {
        'score = min(search["cv_mse"])  # ⚠ MISTAKE — the score that picked the winner is also the report': 'score = mean_squared_error(y_test, search["winning_model"].predict(X_test))'
    },
)


def _section_13() -> list:
    return [
        md(
            """
### 1.3 Model selection mistakes

#### 1.3.1 Selecting tree depth by training MSE

A decision tree can be shallow or deep. **Which error should choose its depth?**

🟦 **RUN FIRST** · Set aside test participants, then split the rest
""",
            "wp75-131-intro",
        ),
        code(
            """
development_rows, tree_test_rows = train_test_split(np.arange(len(abide)), test_size=0.2, random_state=12)
tree_train_rows, tree_validation_rows = train_test_split(development_rows, test_size=0.25, random_state=12)

candidate_depths = list(range(1, 16))
print(f"{len(tree_train_rows)} training, {len(tree_validation_rows)} validation, and {len(tree_test_rows)} test participants")
""",
            "wp75-131-data",
        ),
        _example_label("The mistake is **`np.argmin(training_mse)`**. The loop computes both errors, but the choice uses the wrong one.", "wp75-131-example-label"),
        TREE.example("wp75-131-example"),
        _your_code("Choose the depth with the right error", "The graph scores both choices on the same independent test participants.", "wp75-131-repair-label"),
        TREE.editable("wp75-131-repair"),
        *_question("q-tree", "wp75-131-question"),
        md(
            """
#### 1.3.2 Choosing Ridge alpha on the test set

Ridge regression needs a value for `alpha`. **What happens to the test score if
it also makes this choice?**

🟦 **RUN FIRST** · Fit the same candidates in 50 random partitions

Every partition has 200 training, 100 validation, and 100 test participants.
The remaining **audit** participants never influence a choice. They only show
how believable each reported score is.
""",
            "wp75-132-intro",
        ),
        code(
            """
candidate_alphas = np.logspace(-1, 5, 13)
ridge_partitions = list(random_splits([200, 100, 100, len(abide) - 400], n_splits=50))
fitted_ridge_models = [
    [make_pipeline(StandardScaler(), Ridge(alpha=alpha)).fit(X[train], y[train]) for alpha in candidate_alphas]
    for train, validation, test, audit in ridge_partitions
]
""",
            "wp75-132-data",
        ),
        _example_label("The mistake is **`deciding_rows = test`**: the lowest test MSE is chosen and then reported.", "wp75-132-example-label"),
        ALPHA.example("wp75-132-example"),
        _your_code(
            "Choose alpha without the test participants",
            """
Compare the two bars within each group. If the reported MSE is lower than the
audit MSE, the report was too optimistic. A fair report can also miss by
chance, so compare the **size of the gap** in the two groups. Peeking can bias
the reported score even when the chosen model is good.""",
            "wp75-132-repair-label",
        ),
        ALPHA.editable("wp75-132-repair"),
        *_question("q-alpha", "wp75-132-question"),
        md(
            """
#### 1.3.3 Reporting the winning CV score

Cross-validation chooses among eight models here, and the test participants
stay untouched. **May the winning CV score be the final report?**

🟦 **RUN FIRST** · Choose a model by cross-validation in 50 random splits

Each split has 200 training participants, and all others are test participants.
The scaler is refitted inside every fold. scikit-learn returns negative MSE, so
the sign is reversed. This cell can take up to a minute in the browser.
""",
            "wp75-133-intro",
        ),
        code(
            """
candidate_models = [Ridge(alpha=alpha) for alpha in (1, 10, 100, 1000)] + [KNeighborsRegressor(n_neighbors=k) for k in (3, 5, 10, 20)]
folds = KFold(n_splits=5, shuffle=True, random_state=12)

cv_searches = []
for cv_train_rows, test_rows in random_splits([200, len(abide) - 200], n_splits=50):
    X_cv, y_cv = X[cv_train_rows], y[cv_train_rows]
    pipelines = [make_pipeline(StandardScaler(), model) for model in candidate_models]
    cv_mse = [-cross_val_score(p, X_cv, y_cv, cv=folds, scoring="neg_mean_squared_error").mean() for p in pipelines]
    winning_model = pipelines[int(np.argmin(cv_mse))].fit(X[cv_train_rows], y_cv)
    cv_searches.append(dict(cv_mse=cv_mse, winning_model=winning_model, test_rows=test_rows))
""",
            "wp75-133-data",
        ),
        _example_label('The mistake is **`min(search["cv_mse"])`**: the best of eight scores is reported as if it were an independent result.', "wp75-133-example-label"),
        WINNING_CV.example("wp75-133-example"),
        _your_code(
            "Report an independent score",
            """
Each point is one split. A point **below** the line means that the winning CV
score was lower than the independent test MSE, so the report was too
optimistic.

Two effects compete here. Picking the winner makes its CV score too low, but
each CV model also trains on only 160 of the 200 participants, which can make
the score too high. Nested cross-validation is an alternative when no test set
is available.""",
            "wp75-133-repair-label",
        ),
        WINNING_CV.editable("wp75-133-repair"),
        *_question("q-winning-cv", "wp75-133-question"),
    ]


# --- 2 Feature scales -------------------------------------------------------------------

SCALING = Repair(
    "scaling",
    """
def score_models(cortical_count):
    input_columns = ["SEX", "FIQ"] + evenly_spaced_columns(cortical_count)
    results = {}
    for name, model in scale_models().items():
        pipeline = make_pipeline(model)  # ⚠ MISTAKE — the model receives raw units
        pipeline.fit(scale_train[input_columns], scale_train["AGE_AT_SCAN"])
        predicted_age = pipeline.predict(scale_validation[input_columns])
        results[name] = (pipeline, mean_squared_error(scale_validation["AGE_AT_SCAN"], predicted_age))
    return results


scale_results = {count: score_models(count) for count in cortical_counts}
print("   ".join(f"{name}: {mse:.2f}" for name, (_, mse) in scale_results[20].items()), "years²")
""",
    "freeze(scale_results)",
    {"pipeline = make_pipeline(model)  # ⚠ MISTAKE — the model receives raw units": "pipeline = make_pipeline(StandardScaler(), model)"},
)


def _section_2() -> list:
    return [
        md(
            """
## 2. Ignoring Feature Scales

Now the inputs have different units: `SEX` (1 = male, 2 = female), `FIQ` (full-scale
IQ points), and cortical thickness (mm). **Which models care?**

🟦 **RUN FIRST** · Prepare the participants and three models

FIQ is missing for some participants, so this section uses only those who have
it. The cortical features are evenly spaced along the table, as in Section
1.2.2.
""",
            "wp75-200-intro",
        ),
        code(
            """
has_fiq = abide[abide["FIQ"].notna()].reset_index(drop=True)
scale_train, scale_validation = train_test_split(has_fiq, test_size=0.25, random_state=12)
cortical_counts = [10, 20, 50, 100, 360]


def scale_models():
    return {
        "KNN": KNeighborsRegressor(n_neighbors=5),
        "Linear regression": LinearRegression(),
        "Decision tree": DecisionTreeRegressor(max_depth=5, random_state=12),
    }


print(f"{len(scale_train)} training and {len(scale_validation)} validation participants with a known FIQ")
print(f"SD of FIQ: {scale_train['FIQ'].std():.1f} points")
print(f"Typical SD of a cortical feature: {scale_train[cortical_columns].std().median():.2f} mm")
""",
            "wp75-200-data",
        ),
        _example_label("The mistake is **`make_pipeline(model)`**: every model receives the raw units.", "wp75-200-example-label"),
        SCALING.example("wp75-200-example"),
        _your_code(
            "Standardize inside the pipeline",
            "The pipeline then fits its scaler on the training participants only. **Which models changed?** Try the slider as well.",
            "wp75-200-repair-label",
        ),
        SCALING.editable("wp75-200-repair"),
        *_question("q-scaling", "wp75-200-question"),
        md(
            """
KNN measures distances, so a feature with large numbers, such as FIQ, counts
more than a cortical feature in mm. Ordinary linear regression adapts its
coefficients, and a tree only uses the order of the values, so their
predictions usually stay the same or almost the same.
""",
            "wp75-200-summary",
        ),
    ]


def _closing() -> list:
    return [
        md(
            """
## Closing

> **Which data informed each decision? Is a plausible score enough to trust the workflow?**

Every mistake in this notebook ran without an error. Some gave impressive
scores, and some barely changed the score or even made it worse. Choose one of
your own analyses, and list which participants informed the preprocessing, the
inputs, the model choice, and the final score.

Double-click this cell to write your answer below, then press Shift+Enter.
""",
            "wp75-300-closing",
        ),
    ]


# --- assembly -------------------------------------------------------------------------------

REPAIRS = [SCALER, PCA_REPAIR, SELECTION, TARGET_COLUMN, TARGET_PCA, TREE, ALPHA, WINNING_CV, SCALING]


def _all_specs(mode: str) -> list:
    return [*_opening(mode), *_section_11(), *_section_12(), *_section_13(), *_section_2(), *_closing()]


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
