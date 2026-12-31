#!/usr/bin/env python3
"""Generate Exercise 12's JupyterLite template, portable copy, and reference.

"Common Mistakes and Pitfalls" (WP76, WP77): eight mistakes on the course ABIDE data,
all predicting age. Every example follows one pattern:

  1. a runnable incorrect example with the offending line marked in place;
  2. ``mistake_* = freeze(...)`` -- an independent copy of its results (Section
     1.1 has no such copy, because its graphs are precomputed);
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
      these numbers instead of the solution code. The file also stores the MSE of
      every split behind the bar graphs of Section 1.1. Only their means are
      embedded, and the notebook never repeats those fits.

The graphs of Section 1.1 cover 100 random splits (seeds 12 to 111) of seven
sample sizes; every other split uses seed 12, the exercise number. The settings
come from the specification and were not tuned to the results.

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
import math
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

TEMPLATE_VERSION = 5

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
    corrected line(s). In Section 1.1, ``run`` replaces ``result``: the line that
    scores ``function`` in one split, before the comparison receives the function.
    """

    def __init__(self, name: str, block: str, result: str = "", fixes: dict[str, str] = {}, function: str = "", run: str = ""):
        self.name, self.block, self.result, self.fixes = name, block.strip(), result, fixes
        self.function, self.run = function, run
        for bad in fixes:
            assert self.block.count(bad) == 1 and MISTAKE in bad, bad

    @property
    def tag(self) -> str:
        return f"wp76-repair-{self.name}"

    def _editable(self, block: str) -> str:
        if self.function:
            return f"{block}\n\n{self.run}\ncompare_{self.name}({self.function})"
        return f"{block}\n\nyour_{self.name} = {self.result}\ncompare_{self.name}(mistake_{self.name}, your_{self.name})"

    @property
    def fixed_block(self) -> str:
        fixed = self.block
        for bad, good in self.fixes.items():
            fixed = fixed.replace(bad, good)
        return fixed

    def example(self, cell_id: str) -> dict:
        ending = self.run if self.function else f"mistake_{self.name} = {self.result}"
        return code(f"{self.block}\n\n{ending}", cell_id)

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

if "google.colab" in sys.modules:
    # Colab draws ipywidgets through its own widget manager once this is on.
    from google.colab import output as _colab_output

    _colab_output.enable_custom_widget_manager()

import ipywidgets as widgets
from IPython.display import HTML, Image, display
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
            "It is not a mistake, because the scores of both versions are similar.",
            "The validation ages were copied into the training rows.",
        ],
        correct_index=0,
        feedback_correct="Correct: any step that learns from data belongs to the training rows, whether the MSE goes down, goes up, or stays the same.",
    ),
    "q-pca": dict(
        shuffle_seed=4,
        prompt="With 20 participants, the incorrect pipeline has a much higher MSE than the correct one. What does this tell us?",
        options=[
            "Leakage can also make a score look worse. The pipeline is wrong because PCA learned from validation rows, not because of its MSE.",
            "The incorrect pipeline did not leak, because leakage always lowers the MSE.",
            "With so few participants, PCA should learn from the validation rows too.",
        ],
        correct_index=0,
        feedback_correct="Correct: leakage can lower or raise the measured MSE. Check which rows each step learned from, not which bar is shorter.",
    ),
    "q-selection": dict(
        shuffle_seed=9,
        prompt="With 20 participants, the incorrect pipeline has a much lower MSE than the correct one. Why does this mistake tend to look better than it should?",
        options=[
            "Features were chosen partly because they match the validation ages, and those same ages then score the model.",
            "Smaller samples always give a lower MSE.",
            "The incorrect version kept more features than the correct one.",
        ],
        correct_index=0,
        feedback_correct="Correct: this mistake uses the outcome itself, so it can favor its own score. With more participants, both rankings become similar.",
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
    stored = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))

    def literal(name: str, values: dict) -> str:
        return f'{name} = json.loads("""' + json.dumps(values, separators=(",", ":")).replace('],"', '],\n"') + '""")'

    names = ("scaler", "pca", "selection")
    versions = {"incorrect": stored.get("mistake_baseline", {}), "correct": stored.get("correct_reference", {})}
    # Scores have three decimals, so five hold each mean of 100 exactly. Fewer would
    # leave ties that Python versions round differently.
    means = {
        name: {version: [round(math.fsum(mse) / len(mse), 5) for mse in results[name].values()] for version, results in versions.items() if name in results}
        for name in names
    }
    other = {name: results for name, results in versions["correct"].items() if name not in names}
    return (
        "# Results of the correct version of each example from Section 1.2 on, computed in\n"
        "# advance on the same ABIDE participants. Shown only until your own repair is verified.\n"
        + literal("CORRECT_REFERENCE", other)
        + "\n\n# Section 1.1, computed in advance: mean validation MSE over 100 random splits of\n"
        "# 20, 40, 60, 80, 100, 200, and 500 participants. The bar graphs show these numbers.\n"
        + literal("PRECOMPUTED_MSE", means)
    )


def _columns_literal() -> str:
    """The course's 360 cortical-thickness columns, in the course's own order."""
    names = json.loads(COLUMNS_PATH.read_text(encoding="utf-8"))["predictor_columns"]
    return 'CORTICAL_COLUMNS = """\n' + textwrap.fill(" ".join(names), 110, break_on_hyphens=False) + '\n""".split()'


def _setup_cell(mode: str) -> dict:
    parts = [SETUP_IMPORTS, SETUP_QUESTIONS, _results_literal(), _columns_literal(), _embedded(DISPLAY_PATH)]
    return code("\n\n\n".join(parts), "wp76-000-setup", hidden=True)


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
        md("# Exercise 12: Common Mistakes and Pitfalls", "wp76-001-title"),
        md(
            """
> **Every mistake here runs successfully and can produce a plausible score.** We'll predict age from ABIDE and see how three preprocessing mistakes affect smaller samples of the same cohort. At each sample size, compare the incorrect pipeline with the correct one.
""",
            "wp76-002-callout",
        ),
        md(
            """
## What this notebook covers

1. **Leaky pipelines:** preprocessing leakage, target leakage, and model selection mistakes
2. **Ignoring feature scales**

All eight examples predict age from real ABIDE data. For each mistake:

1. Run the incorrect example. The offending line is marked `# ⚠ MISTAKE`.
2. Repair the copy below it and run the cell again. Sometimes the lines around the marked line must change too.
3. Compare both versions in the graph, and answer one question.

Your code is checked by what it did, not by its score: a correct pipeline can
have the same MSE as the mistake, or a worse one.

- **Section 1.1:** the graphs always show **precomputed reference results**, not results of your code.
- **All other sections:** the graph shows a **correct reference** that was computed in advance. Once your repair is verified, it shows **your own results** instead.

**Prerequisites:** Exercises 2, 3, 5, 6, and 8.
""",
            "wp76-003-overview",
        ),
        md(
            """
🟦 **RUN FIRST** · One-time setup, collapsed below

This cell loads the questions, graphs, and checks. Click the `...` to see it.
""",
            "wp76-000a-run-first",
        ),
        _setup_cell(mode),
        md(
            """
🟦 **RUN FIRST** · Load the ABIDE data

Each row is one participant. We predict `AGE_AT_SCAN` in years from the
thickness of 360 cortical regions (mm). All scores are **MSE in years²: lower
is better**.
""",
            "wp76-010-data-label",
        ),
        code(
            """
import math

import numpy as np
import pandas as pd

from sklearn.decomposition import PCA
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

abide = load_abide_table()
cortical_columns = [column for column in abide.columns if column.startswith("fsCT_")]
X = abide[cortical_columns].to_numpy()
y = abide["AGE_AT_SCAN"].to_numpy()

print(f"{len(abide)} participants, {len(cortical_columns)} cortical features, ages {y.min():.1f} to {y.max():.1f} years")
""",
            "wp76-010-data",
        ),
    ]


# --- 1.1 Preprocessing leakage --------------------------------------------------


def _one_split(function: str, X: str) -> str:
    return f'mse = {function}({X}, y_sample, cut)\nprint(f"This one split of {{len(y_sample)}} participants: MSE {{mse:.2f}} years²")'


SCALER = Repair(
    "scaler",
    """
def knn_on_one_split(X, y, cut):
    X_scaled = StandardScaler().fit_transform(X)  # ⚠ MISTAKE — before the split
    X_train, X_val = X_scaled[:cut], X_scaled[cut:]
    y_train, y_val = y[:cut], y[cut:]
    model = KNeighborsRegressor(n_neighbors=5).fit(X_train, y_train)
    return mean_squared_error(y_val, model.predict(X_val))
""",
    function="knn_on_one_split",
    run=_one_split("knn_on_one_split", "X_sample"),
    fixes={
        """    X_scaled = StandardScaler().fit_transform(X)  # ⚠ MISTAKE — before the split
    X_train, X_val = X_scaled[:cut], X_scaled[cut:]
    y_train, y_val = y[:cut], y[cut:]
""": """    X_train, X_val = X[:cut], X[cut:]
    y_train, y_val = y[:cut], y[cut:]
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_val = scaler.transform(X_val)
""",
    },
)

PCA_REPAIR = Repair(
    "pca",
    """
def pca_regression_on_one_split(X_scaled, y, cut):
    components = PCA(n_components=5, svd_solver="full").fit_transform(X_scaled)  # ⚠ MISTAKE — before the split
    train_scores, val_scores = components[:cut], components[cut:]
    y_train, y_val = y[:cut], y[cut:]
    model = LinearRegression().fit(train_scores, y_train)
    return mean_squared_error(y_val, model.predict(val_scores))
""",
    function="pca_regression_on_one_split",
    run=_one_split("pca_regression_on_one_split", "standardize(X_sample, cut)"),
    fixes={
        """    components = PCA(n_components=5, svd_solver="full").fit_transform(X_scaled)  # ⚠ MISTAKE — before the split
    train_scores, val_scores = components[:cut], components[cut:]
""": """    X_train, X_val = X_scaled[:cut], X_scaled[cut:]
    pca = PCA(n_components=5, svd_solver="full")
    train_scores = pca.fit_transform(X_train)
    val_scores = pca.transform(X_val)
"""
    },
)

SELECTION = Repair(
    "selection",
    """
def ridge_on_one_split(X, y, cut):
    selected = top_features(X, y, percent=10)  # ⚠ MISTAKE — before the split
    X_selected = X[:, selected]
    X_train, X_val = X_selected[:cut], X_selected[cut:]
    y_train, y_val = y[:cut], y[cut:]
    model = make_pipeline(StandardScaler(), Ridge(alpha=10)).fit(X_train, y_train)
    return mean_squared_error(y_val, model.predict(X_val))
""",
    function="ridge_on_one_split",
    run=_one_split("ridge_on_one_split", "X_sample"),
    fixes={
        """    selected = top_features(X, y, percent=10)  # ⚠ MISTAKE — before the split
    X_selected = X[:, selected]
    X_train, X_val = X_selected[:cut], X_selected[cut:]
    y_train, y_val = y[:cut], y[cut:]
""": """    X_train, X_val = X[:cut], X[cut:]
    y_train, y_val = y[:cut], y[cut:]
    selected = top_features(X_train, y_train, percent=10)
    X_train, X_val = X_train[:, selected], X_val[:, selected]
""",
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

**How much does a preprocessing mistake change the score, and does the sample
size matter?** The next three examples share one experiment:

- We shuffle the ABIDE cohort and take the first *n* participants. The first 80% of them are for training, and the rest are for validation.
- *n* counts training **and** validation participants together.
- We repeat this 100 times. Both versions always use the same participants in the same order.

Each example then has one graph, with the **mean validation MSE** of the 100
splits. These are **precomputed reference results**. Your own code runs only in
one split, and in a few more that check your repair.

**Compare the red and green bars at the same number of participants.** They
differ only in the pipeline. Bars at different sample sizes also differ in their
participants and in the amount of training data.

Leakage can make the MSE **lower or higher**. Two similar bars do not show that
a pipeline is correct.

🟦 **RUN FIRST** · Look at one sample of 80 participants
""",
            "wp76-110-intro",
        ),
        code(
            """
X_sample, y_sample, cut = sample_participants(n=80, seed=12)
print(f"X has shape {X_sample.shape}: the first {cut} rows are for training, the other {len(X_sample) - cut} for validation")
""",
            "wp76-110-data",
        ),
        md(
            """
#### 1.1.1 Fitting the scaler before splitting

KNN predicts age from the five most similar participants, so features are
standardized first. **Which rows should set the mean and SD?**

🟦 **RUN FIRST** · The incorrect example

The mistake is **`StandardScaler().fit_transform(X)`**: the scaler learns from
all rows, and only then are they split.
""",
            "wp76-111-example-label",
        ),
        SCALER.example("wp76-111-example"),
        _your_code(
            "Split first, then fit the scaler",
            """
Split the raw `X` and `y` first. Then fit the scaler on the training rows, and
only transform the validation rows. More than one line changes.

Then compare the two bars at each sample size. **Could you tell from the MSE
alone which pipeline is wrong?**""",
            "wp76-111-repair-label",
        ),
        SCALER.editable("wp76-111-repair"),
        *_question("q-scaler", "wp76-111-question"),
        md(
            """
#### 1.1.2 Fitting PCA before splitting

PCA summarizes the 360 regions with five components, and linear regression
predicts age from them. **Which rows may define the components?**

🟦 **RUN FIRST** · Standardize correctly in both versions

The line below takes the mean and SD from the training rows and applies them to
all rows, in the same order. Both versions receive this `X_scaled`, so only the
rows used by PCA differ.
""",
            "wp76-112-intro",
        ),
        code(
            """
def standardize(X, cut):
    return StandardScaler().fit(X[:cut]).transform(X)
""",
            "wp76-112-data",
        ),
        _example_label("The mistake is **`.fit_transform(X_scaled)`**: PCA learns from all rows, and only then are its scores split.", "wp76-112-example-label"),
        PCA_REPAIR.example("wp76-112-example"),
        _your_code(
            "Split first, then fit PCA",
            """
Split `X_scaled` first. Then fit PCA on the training rows, and only transform
the validation rows with it. More than one line changes.

Compare the two bars at 20 participants, and then at 500. **Does this mistake
make the MSE lower or higher?**""",
            "wp76-112-repair-label",
        ),
        PCA_REPAIR.editable("wp76-112-repair"),
        *_question("q-pca", "wp76-112-question"),
        md(
            """
#### 1.1.3 Selecting features using validation labels

Instead of using all 360 regions, we keep the 10% (36 regions) with the
strongest correlation with age, and then fit Ridge regression. **Whose ages may
decide which regions are kept?**

🟦 **RUN FIRST** · Rank the features by their correlation with age
""",
            "wp76-113-intro",
        ),
        code(
            """
def top_features(X, y, percent):
    \"\"\"Column numbers of the features with the strongest absolute correlation with y.\"\"\"
    correlations = np.corrcoef(X, y, rowvar=False)[-1, :-1]
    strength = np.abs(np.nan_to_num(correlations))  # a constant feature gets 0
    n_selected = math.ceil(X.shape[1] * percent / 100)
    return np.argsort(-strength, kind="stable")[:n_selected]  # ties keep the column order
""",
            "wp76-113-data",
        ),
        _example_label("The mistake is **`top_features(X, y, percent=10)`**: the ranking uses the ages of the validation participants.", "wp76-113-example-label"),
        SELECTION.example("wp76-113-example"),
        _your_code(
            "Rank the features without the validation ages",
            """
Split `X` and `y` first. Then rank the features with the training rows only,
and keep the same columns in both sets. More than one line changes.

Compare the two bars at each sample size. **Where does the mistake look
better, and where does the difference disappear?**""",
            "wp76-113-repair-label",
        ),
        SELECTION.editable("wp76-113-repair"),
        *_question("q-selection", "wp76-113-question"),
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

🟦 **RUN FIRST** · One split of the full cohort for Section 1.2
""",
            "wp76-121-intro",
        ),
        code(
            """
train_rows, validation_rows = train_test_split(np.arange(len(abide)), test_size=0.25, random_state=12)
y_train, y_validation = abide["AGE_AT_SCAN"].iloc[train_rows], abide["AGE_AT_SCAN"].iloc[validation_rows]
print(f"{len(train_rows)} training participants, {len(validation_rows)} validation participants")
""",
            "wp76-121-data",
        ),
        _example_label('The mistake is **`+ ["AGE_AT_SCAN"]`**: the model receives the age that it should predict.', "wp76-121-example-label"),
        TARGET_COLUMN.example("wp76-121-example"),
        _your_code("Remove the answer from the inputs", "Expect a worse score, and a model that can actually be used.", "wp76-121-repair-label"),
        TARGET_COLUMN.editable("wp76-121-repair"),
        *_question("q-target-column", "wp76-121-question"),
        md(
            """
#### 1.2.2 Including age in PCA

The same mistake is harder to see when age is hidden inside components. This
example uses 20 regions, evenly spaced along the table and chosen without
looking at any result.

🟦 **RUN FIRST** · Choose the 20 regions
""",
            "wp76-122-intro",
        ),
        code(
            """
def evenly_spaced_columns(count):
    positions = np.linspace(0, len(cortical_columns) - 1, count).round().astype(int)
    return [cortical_columns[position] for position in positions]


cortical_subset = evenly_spaced_columns(20)
""",
            "wp76-122-data",
        ),
        _example_label('The mistake is **`+ ["AGE_AT_SCAN"]`** again. This time the scaler and PCA are fitted on training rows only.', "wp76-122-example-label"),
        TARGET_PCA.example("wp76-122-example"),
        _your_code("Remove age before the PCA", "**What would this pipeline need to know about a new person?**", "wp76-122-repair-label"),
        TARGET_PCA.editable("wp76-122-repair"),
        *_question("q-target-pca", "wp76-122-question"),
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

def _section_13() -> list:
    return [
        md(
            """
### 1.3 Model selection mistakes

#### 1.3.1 Selecting tree depth by training MSE

A decision tree can be shallow or deep. **Which error should choose its depth?**

🟦 **RUN FIRST** · Set aside test participants, then split the rest
""",
            "wp76-131-intro",
        ),
        code(
            """
development_rows, tree_test_rows = train_test_split(np.arange(len(abide)), test_size=0.2, random_state=12)
tree_train_rows, tree_validation_rows = train_test_split(development_rows, test_size=0.25, random_state=12)

candidate_depths = list(range(1, 16))
print(f"{len(tree_train_rows)} training, {len(tree_validation_rows)} validation, and {len(tree_test_rows)} test participants")
""",
            "wp76-131-data",
        ),
        _example_label("The mistake is **`np.argmin(training_mse)`**. The loop computes both errors, but the choice uses the wrong one.", "wp76-131-example-label"),
        TREE.example("wp76-131-example"),
        _your_code("Choose the depth with the right error", "The graph scores both choices on the same independent test participants.", "wp76-131-repair-label"),
        TREE.editable("wp76-131-repair"),
        *_question("q-tree", "wp76-131-question"),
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
            "wp76-132-intro",
        ),
        code(
            """
def random_partitions(sizes, n_partitions):
    \"\"\"Draw separate groups of row numbers, without repeating a participant within a partition.\"\"\"
    rng = np.random.default_rng(12)
    for _ in range(n_partitions):
        shuffled_rows = rng.permutation(len(abide))[: sum(sizes)]
        yield np.split(shuffled_rows, np.cumsum(sizes)[:-1])


candidate_alphas = np.logspace(-1, 5, 13)
ridge_partitions = list(random_partitions([200, 100, 100, len(abide) - 400], n_partitions=50))
fitted_ridge_models = [
    [make_pipeline(StandardScaler(), Ridge(alpha=alpha)).fit(X[train], y[train]) for alpha in candidate_alphas]
    for train, validation, test, audit in ridge_partitions
]
""",
            "wp76-132-data",
        ),
        _example_label("The mistake is **`deciding_rows = test`**: the lowest test MSE is chosen and then reported.", "wp76-132-example-label"),
        ALPHA.example("wp76-132-example"),
        _your_code(
            "Choose alpha without the test participants",
            """
Compare the two bars within each group. If the reported MSE is lower than the
audit MSE, the report was too optimistic. A fair report can also miss by
chance, so compare the **size of the gap** in the two groups. Peeking can bias
the reported score even when the chosen model is good.""",
            "wp76-132-repair-label",
        ),
        ALPHA.editable("wp76-132-repair"),
        *_question("q-alpha", "wp76-132-question"),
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
            "wp76-200-intro",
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
            "wp76-200-data",
        ),
        _example_label("The mistake is **`make_pipeline(model)`**: every model receives the raw units.", "wp76-200-example-label"),
        SCALING.example("wp76-200-example"),
        _your_code(
            "Standardize inside the pipeline",
            "The pipeline then fits its scaler on the training participants only. **Which models changed?** Move the slider to change the number of cortical features.",
            "wp76-200-repair-label",
        ),
        SCALING.editable("wp76-200-repair"),
        *_question("q-scaling", "wp76-200-question"),
        md(
            """
KNN measures distances, so a feature with large numbers, such as FIQ, counts
more than a cortical feature in mm. Ordinary linear regression adapts its
coefficients, and a tree only uses the order of the values, so their
predictions usually stay the same or almost the same.
""",
            "wp76-200-summary",
        ),
    ]


def _closing() -> list:
    return [
        md(
            """
## Closing

> **Which data informed each decision? Is a plausible score enough to trust the workflow?**

**Split first.** Only then learn a transformation or select predictors, using
the training participants alone.

The score cannot tell you whether a pipeline leaked. A leak can lower the MSE,
raise it, or barely change it, and the difference depends on the sample. Check
the code, not the size or the sign of the difference.

Choose one of your own analyses, and list which participants informed the
preprocessing, the inputs, the model choice, and the final score.

Double-click this cell to write your answer below, then press Shift+Enter.
""",
            "wp76-300-closing",
        ),
    ]


# --- assembly -------------------------------------------------------------------------------

REPAIRS = [SCALER, PCA_REPAIR, SELECTION, TARGET_COLUMN, TARGET_PCA, TREE, ALPHA, SCALING]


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
