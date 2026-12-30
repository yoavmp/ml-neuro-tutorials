"""Data loading, checks, and comparison graphs for Exercise 12.

Everything below the EMBED marker is copied verbatim into the notebook's
collapsed setup cell by ``generate_exercise_12_notebook.py``, which also adds
``CORRECT_REFERENCE``: results of the repaired code, computed in advance by
``generate_exercise_12_reference_results.py`` on the same ABIDE rows. They are
drawn only while the student's own repair is unverified, and are labeled so.
``MISTAKE_BASELINE`` holds the slider results of the unedited mistakes, which
would otherwise repeat minutes of fitting in the browser.

Every slider writes fresh PNG bytes into one persistent image widget. Nothing
in a callback depends on captured output, on pyplot, or on a variable that a
later notebook cell could replace.

``_check_*`` functions inspect fitted rows, input columns, and selection logic,
never how good a score looks. Each returns (state, message), where state is
"verified", "mistake", or "changed".
"""
# ruff: noqa: F821 -- the notebook defines the data and split variables

import json
from pathlib import Path

import ipywidgets as widgets
from IPython.display import HTML, Image, display

controls_row = None
MANIFEST_COLUMNS = json.loads(
    (Path(__file__).resolve().parents[1] / "book/lite/files/data/abide_age_brain.manifest.json").read_text()
)["predictor_columns"]
CORRECT_REFERENCE: dict = {}
MISTAKE_BASELINE: dict = {}
CORTICAL_COLUMNS = MANIFEST_COLUMNS
# --- EMBED ---
import contextlib
import copy
import html
import io
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from sklearn.decomposition import PCA
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_squared_error
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler

ABIDE_SOURCE = (
    "https://raw.githubusercontent.com/neurohackademy/nh2020-curriculum/"
    "e4eed3c4daa7f40b0ba931182a8c7e5e691dba6b/tu-machine-learning-yarkoni/data/"
)


def load_abide_table():
    """AGE_AT_SCAN, SEX, FIQ, and 360 cortical-thickness columns, one row per participant.

    Uses the small files next to this notebook in the browser version, and the
    same participants from the public course source everywhere else (Colab).
    """
    brain_path, fiq_path = Path("data/abide_age_brain.csv"), Path("data/abide_age_brain_fiq.csv")
    if brain_path.exists() and fiq_path.exists():
        brain = pd.read_csv(brain_path)
        people = pd.read_csv(fiq_path)
        sex, fiq = people["sex"], people["fiq"]
    else:
        brain = pd.read_csv(ABIDE_SOURCE + "abide2.tsv", sep="\t")
        people = pd.read_csv(ABIDE_SOURCE + "abide2_phenotypic.csv", encoding="latin-1", low_memory=False)
        people.columns = people.columns.str.strip()
        sex, fiq = brain["sex"], brain["subject"].map(people.set_index("SUB_ID")["FIQ"])
    people = pd.DataFrame({"AGE_AT_SCAN": brain["age"].round(6), "SEX": sex.astype(int), "FIQ": fiq.where(fiq > 0)})
    # Same column order and rounding from either source, so results agree.
    thickness = brain[CORTICAL_COLUMNS].round(6)
    table = pd.concat([people, thickness], axis=1)
    table = table[table["AGE_AT_SCAN"].notna()].reset_index(drop=True)
    _COHORT["X"], _COHORT["y"] = table[CORTICAL_COLUMNS].to_numpy(copy=True), table["AGE_AT_SCAN"].to_numpy(copy=True)
    for values in _COHORT.values():
        values.setflags(write=False)
    return table


# The activities of Section 1.1 read this private copy, never the notebook's own variables.
_COHORT = {}
MISTAKE_COLOR, CORRECT_COLOR = "#a3195b", "#1a9a82"
SAMPLE_COLOR, COHORT_COLOR = "#2563a8", "#d9730d"


def freeze(results):
    """Store an independent copy, so later cells can never change it."""
    return copy.deepcopy(results)


def _status(state, message):
    color, head = {
        "verified": (CORRECT_COLOR, "&#10003; Repair verified."),
        "mistake": (MISTAKE_COLOR, "Your code still repeats the mistake."),
        "changed": ("#8a8f98", "Your change is not verified yet."),
    }[state]
    display(HTML(f'<div style="border-left:5px solid {color};padding:6px 12px;margin:6px 0"><b>{head}</b> {message}</div>'))


def _correct_label(state):
    return "Your repaired code" if state == "verified" else "Correct reference"


def _axes(figsize):
    """A figure that no plotting backend knows about, so none can draw or keep it."""
    return Figure(figsize=figsize).subplots()


def _finish(ax, title, xlabel, ylabel):
    """Label the graph and return it as PNG bytes, at twice the displayed size."""
    ax.set_title(title, fontsize=11)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.figure.tight_layout()
    buffer = io.BytesIO()
    ax.figure.savefig(buffer, format="png", dpi=200)
    return buffer.getvalue()


def _identity(ax, *values):
    low, high = min(np.min(v) for v in values), max(np.max(v) for v in values)
    pad = 0.05 * (high - low)
    ax.plot([low - pad, high + pad], [low - pad, high + pad], color="0.4", linewidth=1, zorder=1)
    ax.set(xlim=(low - pad, high + pad), ylim=(low - pad, high + pad), aspect="equal")


def _age_scatter(state, observed, mistake, correct, title, details=("", "")):
    """Observed vs predicted age for the mistake and the correct version."""
    ax = _axes((6.4, 6.0))
    observed = np.asarray(observed)
    _identity(ax, observed, mistake, correct)
    for predicted, color, marker, name, detail in (
        (mistake, MISTAKE_COLOR, "o", "Mistake", details[0]),
        (correct, CORRECT_COLOR, "^", _correct_label(state), details[1]),
    ):
        mse = mean_squared_error(observed, predicted)
        ax.scatter(observed, predicted, s=30, alpha=0.5, color=color, marker=marker, linewidths=0, label=f"{name}{detail}: MSE {mse:.2f} years²")
    ax.legend(fontsize=9, loc="upper left", framealpha=0.9)
    display(Image(_finish(ax, title, "Observed age (years)", "Predicted age (years)"), retina=True))


def _grouped_bars(groups, series, title, xlabel, ylabel):
    """Two bars per group. A color may be one color, or one color per group."""
    ax = _axes((7.2, 4.6))
    for shift, (name, values, color, hatch) in zip((-0.2, 0.2), series):
        bars = ax.bar(np.arange(len(groups)) + shift, values, 0.38, color=color, hatch=hatch, edgecolor="white", label=name)
        ax.bar_label(bars, fmt="%.2f", fontsize=9, padding=2)
    ax.set_xticks(np.arange(len(groups)), groups)
    ax.set_ylim(0, 1.3 * max(max(values) for _, values, _, _ in series))
    legend = ax.legend(fontsize=9, frameon=False, ncols=2, loc="upper center")
    for key, (_, _, color, _) in zip(legend.get_patches(), series):
        if not isinstance(color, str):
            key.set_facecolor("0.55")  # here the fill pattern tells the bars apart, and color marks the group
    return _finish(ax, title, xlabel, ylabel)


def _with_control(label, options, start, draw):
    """One slider, one line of text, and one image, all bound to this call only.

    ``draw(value, say)`` returns the PNG bytes and the text for one setting;
    ``say`` shows a short progress message while it works.
    """
    slider = widgets.SelectionSlider(
        options=options, value=start, description=label, continuous_update=False, style={"description_width": "initial"}
    )
    note = widgets.HTML()
    image = widgets.Image(format="png", layout=widgets.Layout(max_width="100%"))

    def say(text):
        note.value = f'<div style="line-height:1.4;padding:4px 0">{text}</div>'

    def redraw(_change=None):
        try:
            png, text = draw(slider.value, say)
        except Exception as error:
            # An old graph next to a new setting would mislead, so remove it.
            image.value = b""
            image.layout.display = "none"
            say(f'<b style="color:{MISTAKE_COLOR}">The graph could not be drawn.</b> {html.escape(type(error).__name__)}: {html.escape(str(error))}')
            return
        image.layout.width = f"{int.from_bytes(png[16:20], 'big') // 2}px"
        image.layout.display = None
        image.value = png
        say(text)

    slider.observe(redraw, names="value")
    display(widgets.VBox([controls_row(slider), note, image]))
    redraw()


def _correct(state, name, yours):
    """The student's own results once verified; until then, the labeled reference."""
    return yours if state == "verified" else CORRECT_REFERENCE[name]


# ---- 1.1: one shared experiment ----
PARTICIPANT_COUNTS = (20, 40, 60, 80, 100, 200, 500, 1004)
SPLIT_SEEDS = range(12, 112)


def sample_participants(n, seed):
    """n shuffled participants: their X, their y, and how many of them are for training.

    The first ``cut`` rows are for training and the rest for validation.
    """
    rows = np.random.default_rng(seed).permutation(len(_COHORT["y"]))[:n]
    return _COHORT["X"][rows], _COHORT["y"][rows], int(np.floor(0.8 * n))


class _Splits:
    """The validation MSE of one version of the code in 100 splits, computed once per sample size."""

    def __init__(self, function, prepare):
        self.function, self.prepare, self._mse = function, prepare, {}

    def sample(self, n, seed):
        X, y, cut = sample_participants(n, seed)
        return (X if self.prepare is None else self.prepare(X, cut)), y, cut

    def mse(self, n, say=None):
        if n not in self._mse:
            scores = []
            for i, seed in enumerate(SPLIT_SEEDS):
                if say and i % 20 == 0:
                    say(f"Running your code in 100 splits of {n} participants: {i}% done ...")
                scores.append(float(self.function(*self.sample(n, seed))))
            self._mse[n] = scores
        return np.array(self._mse[n])


def run_100_splits(function, prepare=None):
    """Score ``function(X, y, cut)`` in 100 random splits of 80 participants."""
    splits = _Splits(function, prepare)
    print(f"80 participants, 100 splits: mean validation MSE {splits.mse(80).mean():.2f} years²")
    return splits


@contextlib.contextmanager
def _recorded_steps():
    """Record what each scikit-learn step receives, whatever the code around it looks like."""
    calls, depth, patched = [], [0], []

    def recorded(cls, method):
        original = getattr(cls, method)

        def wrapper(self, X, *args, **kwargs):
            depth[0] += 1
            try:
                result = original(self, X, *args, **kwargs)
            finally:
                depth[0] -= 1
            if depth[0] == 0:
                y = args[0] if args else kwargs.get("y")
                calls.append(dict(step=cls.__name__, method=method, model=self, X=np.array(X), y=None if y is None else np.array(y), result=result))
            return result

        patched.append((cls, method, vars(cls).get(method)))
        setattr(cls, method, wrapper)

    try:
        for cls in (StandardScaler, PCA):
            for method in ("fit", "fit_transform", "transform"):
                recorded(cls, method)
        for cls in (KNeighborsRegressor, LinearRegression, Ridge):
            for method in ("fit", "predict"):
                recorded(cls, method)
        yield calls
    finally:
        for cls, method, own in reversed(patched):
            if own is None:
                delattr(cls, method)
            else:
                setattr(cls, method, own)


def _same(a, b):
    return np.shape(a) == np.shape(b) and np.allclose(a, b)


def _check_fitted_step(calls, step, name, X, cut):
    """Was the preprocessing step fitted once, on exactly the training rows of ``X``?"""
    fits = [c for c in calls if c["step"] == step and c["method"].startswith("fit")]
    if not fits:
        return "changed", f"Keep the {step} step."
    for c in fits:
        if len(c["X"]) > cut:
            return "mistake", f"With {len(X)} participants, {name} was fitted on {len(c['X'])} rows, including the {len(X) - cut} validation rows."
    if len(fits) > 1:
        return "changed", f"Fit {name} once, on the training rows, and only transform the validation rows."
    if not _same(fits[0]["X"], X[:cut]):
        return "changed", f"{name[0].upper() + name[1:]} was not fitted on the {cut} training rows."
    return None


def _check_model(calls, step, X_train, X_validation, y, cut, score):
    """Were the model and its score computed from matching rows?"""
    fits = [c for c in calls if c["step"] == step and c["method"] == "fit"]
    scored = [c for c in calls if c["step"] == step and c["method"] == "predict" and _same(c["X"], X_validation)]
    if len(fits) != 1 or not _same(fits[0]["X"], X_train) or not _same(np.ravel(fits[0]["y"]), y[:cut]):
        return "changed", "The model should be fitted once, on the prepared training rows and their ages."
    if not scored or not np.isclose(score, mean_squared_error(y[cut:], np.ravel(scored[-1]["result"]))):
        return "changed", "The returned score is not the validation MSE of this model."
    return None


def _check_splits(yours, check):
    """Run the student's function on a few samples and inspect every step."""
    for n, seed in ((80, 12), (80, 111), (20, 12), (200, 12)):  # the default setting first
        X, y, cut = yours.sample(n, seed)
        with _recorded_steps() as calls:
            score = yours.function(X.copy(), y.copy(), cut)
        problem = check(calls, X, y, cut, score)
        if problem:
            return problem
    return None


def _check_scaler(yours):
    def check(calls, X, y, cut, score):
        problem = _check_fitted_step(calls, "StandardScaler", "the scaler", X, cut)
        if problem:
            return problem
        fitted = {c["step"]: c["model"] for c in calls}
        scaler, knn = fitted["StandardScaler"], fitted.get("KNeighborsRegressor")
        if knn is None or knn.n_neighbors != 5:
            return "changed", "Keep KNN with 5 neighbors."
        return _check_model(calls, "KNeighborsRegressor", scaler.transform(X[:cut]), scaler.transform(X[cut:]), y, cut, score)

    return _check_splits(yours, check) or ("verified", "In every split checked, the scaler was fitted on the training rows only.")


def _check_pca(yours):
    def check(calls, X, y, cut, score):
        problem = _check_fitted_step(calls, "PCA", "PCA", X, cut)
        if problem:
            return problem
        pca = next(c["model"] for c in calls if c["step"] == "PCA")
        if pca.n_components_ != 5:
            return "changed", "Keep five components."
        return _check_model(calls, "LinearRegression", pca.transform(X[:cut]), pca.transform(X[cut:]), y, cut, score)

    return _check_splits(yours, check) or ("verified", "In every split checked, PCA was fitted on the training rows, and the validation rows were only transformed.")


def _check_selection(yours):
    def strongest(X, y):
        strength = np.abs(np.nan_to_num(np.corrcoef(X, y, rowvar=False)[-1, :-1]))
        return set(np.argsort(-strength, kind="stable")[:36])

    def check(calls, X, y, cut, score):
        scalers = [c for c in calls if c["step"] == "StandardScaler" and c["method"].startswith("fit")]
        if len(scalers) != 1 or len(scalers[0]["X"]) != cut:
            return "changed", "Fit the scaler and Ridge once, on the training rows."
        # Read the chosen columns off the values that reached the model.
        columns = [np.flatnonzero((X[:cut] == values[:, None]).all(axis=0)) for values in scalers[0]["X"].T]
        if any(len(match) != 1 for match in columns):
            return "changed", "The model should receive the training rows of the selected features."
        columns = [int(match[0]) for match in columns]
        if set(columns) != strongest(X[:cut], y[:cut]) or len(columns) != 36:
            if set(columns) == strongest(X, y):
                return "mistake", f"With {len(X)} participants, the ranking used the ages of the {len(X) - cut} validation participants."
            return "changed", "The selected features are not the top 10% of the ranking within the training rows."
        scaler = scalers[0]["model"]
        ridge = next((c["model"] for c in calls if c["step"] == "Ridge"), None)
        if ridge is None or ridge.alpha != 10:
            return "changed", "Keep Ridge regression with alpha 10."
        return _check_model(calls, "Ridge", scaler.transform(X[:cut][:, columns]), scaler.transform(X[cut:][:, columns]), y, cut, score)

    return _check_splits(yours, check) or ("verified", "In every split checked, the features were ranked with training participants only.")


def _strip_plot(groups):
    """Mistake minus correct MSE, one point per split, in one column per sample size."""
    ax = _axes((7.0, 4.8))
    ax.axhline(0, color="0.4", linewidth=1, zorder=1)
    side = np.random.default_rng(12).uniform(-0.28, 0.28, len(SPLIT_SEEDS))  # the same split stays in the same place
    for i, (label, mistake, correct, color, marker) in enumerate(groups):
        ax.scatter(i + side, mistake - correct, s=30, alpha=0.55, color=color, marker=marker, linewidths=0, zorder=2, label=label)
    ax.set_xlim(-0.6, len(groups) - 0.4)
    ax.set_xticks(range(len(groups)), [label for label, *_ in groups])
    if len(groups) > 1:
        low, high = ax.get_ylim()
        ax.set_ylim(low, high + 0.16 * (high - low))  # room for the legend
        ax.legend(fontsize=9, frameon=False, ncols=2, loc="upper center")
    return ax


def _compare_splits(name, state, message, mistake, yours, start):
    _status(state, message)
    baseline = MISTAKE_BASELINE.get(name, {})
    # The stored results describe the original example only, so check that this is still it.
    unedited = "80" in baseline and np.allclose(mistake.mse(80), baseline["80"], atol=0.01, rtol=0)

    def results(n, say):
        wrong = np.array(baseline[str(n)]) if unedited else mistake.mse(n, say)
        right = yours.mse(n, say) if state == "verified" else np.array(CORRECT_REFERENCE[name][str(n)])
        return wrong, right

    full = PARTICIPANT_COUNTS[-1]

    def draw(n, say):
        wrong, right = results(n, say)
        cut = int(np.floor(0.8 * n))
        if n == full:
            groups = [(f"Full ABIDE cohort, selected (n = {n})", wrong, right, COHORT_COLOR, "s")]
        else:
            groups = [
                (f"Selected sample (n = {n})", wrong, right, SAMPLE_COLOR, "o"),
                (f"Full ABIDE cohort (n = {full})", *results(full, say), COHORT_COLOR, "s"),
            ]
        png = _finish(
            _strip_plot(groups), f"{n} participants: {cut} training, {n - cut} validation, 100 random splits",
            "Participants in each split", f"MSE of mistake − MSE of {_correct_label(state).lower()} (years²)",
        )
        text = (
            f"<b>n = {n}:</b> mean MSE {wrong.mean():.2f} (mistake) and {right.mean():.2f} ({_correct_label(state).lower()}) years². "
            f"Mean absolute gap within a split: <b>{np.abs(wrong - right).mean():.2f} years²</b>."
        )
        return png, text

    _with_control("Total participants:", PARTICIPANT_COUNTS, start, draw)


def compare_scaler(mistake, yours, start=80):
    _compare_splits("scaler", *_check_scaler(yours), mistake, yours, start)


def compare_pca(mistake, yours, start=80):
    _compare_splits("pca", *_check_pca(yours), mistake, yours, start)


def compare_selection(mistake, yours, start=80):
    _compare_splits("selection", *_check_selection(yours), mistake, yours, start)


# ---- 1.2 ----
def _check_target(yours, cortical_inputs, extra=None):
    columns, model = list(yours["input_columns"]), yours["model"]
    if "AGE_AT_SCAN" in columns:
        return "mistake", "AGE_AT_SCAN is still one of the inputs."
    if columns != list(cortical_inputs):
        return "changed", "Keep the same cortical columns, in the same order."
    if list(getattr(model, "feature_names_in_", [])) != columns:
        return "changed", "The model was fitted on different columns from the ones listed."
    if extra and not extra(model):
        return "changed", "Keep the same scaler and number of components, fitted on the training rows."
    if not np.allclose(yours["predicted_age"], model.predict(abide.loc[validation_rows, columns])):
        return "changed", "The predictions do not match the validation rows."
    errors = y_train - model.predict(abide.loc[train_rows, columns])
    if abs(errors.mean()) > 1e-6:
        return "changed", "The model was not fitted on the training rows."
    return "verified", "The inputs contain cortical thickness only."


def compare_target_column(mistake, yours):
    state, message = _check_target(yours, cortical_columns)
    _status(state, message)
    correct = _correct(state, "target_column", yours["predicted_age"])
    _age_scatter(state, y_validation, mistake["predicted_age"], correct, "Validation participants, linear regression")


def compare_target_pca(mistake, yours):
    def same_steps(model):
        return model[1].n_components_ == 5 and np.allclose(model[0].mean_, abide.loc[train_rows, cortical_subset].mean())

    state, message = _check_target(yours, cortical_subset, same_steps)
    _status(state, message)
    correct = _correct(state, "target_pca", yours["predicted_age"])
    _age_scatter(state, y_validation, mistake["predicted_age"], correct, "Validation participants, regression on 5 components")


# ---- 1.3.1 ----
def _check_tree(yours):
    depth, by_training, by_validation = yours["selected_depth"], yours["training_mse"], yours["validation_mse"]
    test = X[tree_test_rows]
    if len(by_validation) != len(candidate_depths) or len(by_training) != len(candidate_depths):
        return "changed", "Keep one training MSE and one validation MSE per candidate depth."
    scores = [mean_squared_error(y[tree_validation_rows], t.predict(X[tree_validation_rows])) for t in yours["trees"]]
    if not np.allclose(scores, by_validation):
        return "changed", "The validation MSEs do not match the fitted trees."
    if depth == candidate_depths[int(np.argmin(by_training))]:
        return "mistake", f"Depth {depth} was chosen because it has the lowest training MSE."
    if depth != candidate_depths[int(np.argmin(by_validation))]:
        return "changed", f"Depth {depth} does not have the lowest validation MSE."
    if not np.allclose(yours["predicted_age"], yours["trees"][candidate_depths.index(depth)].predict(test)):
        return "changed", "The test predictions do not come from the selected tree."
    return "verified", f"Depth {depth} has the lowest validation MSE."


def compare_tree(mistake, yours):
    state, message = _check_tree(yours)
    _status(state, message)
    correct = yours if state == "verified" else CORRECT_REFERENCE["tree"]
    _age_scatter(
        state, y[tree_test_rows], mistake["predicted_age"], correct["predicted_age"], "Independent test participants",
        (f" (depth {mistake['selected_depth']})", f" (depth {correct['selected_depth']})"),
    )


# ---- 1.3.2 ----
def _check_alpha(yours):
    if len(yours["chosen"]) != len(ridge_partitions):
        return "changed", "Keep one choice per partition."

    def scores(models, rows):
        return [mean_squared_error(y[rows], m.predict(X[rows])) for m in models]

    by_test = by_validation = True
    for i, ((_, validation, test, audit), models) in enumerate(zip(ridge_partitions, fitted_ridge_models)):
        test_mse, chosen = scores(models, test), yours["chosen"][i]
        by_test &= chosen == int(np.argmin(test_mse))
        by_validation &= chosen == int(np.argmin(scores(models, validation)))
        reports_match = np.isclose(yours["reported_mse"][i], test_mse[chosen]) and np.isclose(yours["audit_mse"][i], scores([models[chosen]], audit)[0])
        if not reports_match:
            return "changed", "Report the test MSE and the audit MSE of the chosen model."
    if by_test:
        return "mistake", "The test participants still choose alpha."
    if not by_validation:
        return "changed", "Alpha is not chosen by the lowest validation MSE."
    return "verified", "The validation participants choose alpha, and the test participants are used once."


def compare_alpha(mistake, yours):
    state, message = _check_alpha(yours)
    _status(state, message)
    correct = yours if state == "verified" else CORRECT_REFERENCE["alpha"]
    means = {key: [np.mean(mistake[key]), np.mean(correct[key])] for key in ("reported_mse", "audit_mse")}
    colors = [MISTAKE_COLOR, CORRECT_COLOR]
    png = _grouped_bars(
        ["Alpha chosen on test\n(mistake)", f"Alpha chosen on validation\n({_correct_label(state).lower()})"],
        [("Reported test MSE", means["reported_mse"], colors, ""), ("Independent audit MSE", means["audit_mse"], colors, "//")],
        f"Ridge regression, mean of {len(ridge_partitions)} random partitions", "How alpha was chosen", "Mean MSE (years²), lower is better",
    )
    display(Image(png, retina=True))


# ---- 2 ----
def _check_scaling(yours):
    for count in cortical_counts:
        for name, (pipeline, mse) in yours[count].items():
            scalers = [step for step in pipeline if type(step).__name__ == "StandardScaler"] if hasattr(pipeline, "steps") else []
            if not scalers:
                return "mistake", f"{name} still receives the raw units."
            columns = ["SEX", "FIQ", *evenly_spaced_columns(count)]
            if int(np.max(scalers[0].n_samples_seen_)) != len(scale_train) or not np.allclose(scalers[0].mean_, scale_train[columns].mean()):
                return "changed", "The scaler should be fitted on the training participants only."
            if type(pipeline[-1]) is not type(scale_models()[name]) or pipeline[-1].get_params() != scale_models()[name].get_params():
                return "changed", f"Keep the settings of {name} as they were."
            if not np.isclose(mse, mean_squared_error(scale_validation["AGE_AT_SCAN"], pipeline.predict(scale_validation[columns]))):
                return "changed", "The scores do not match the validation participants."
    return "verified", "Every model now receives features standardized with the training participants."


def compare_scaling(mistake, yours, start=20):
    state, message = _check_scaling(yours)
    _status(state, message)
    # Keep only the numbers that this graph needs, bound to this call.
    names = list(mistake[start])
    raw = {count: [mistake[count][name][1] for name in names] for count in mistake}
    if state == "verified":
        standardized = {count: [yours[count][name][1] for name in names] for count in raw}
    else:
        standardized = {count: [CORRECT_REFERENCE["scaling"][str(count)][name] for name in names] for count in raw}
    correct_label = _correct_label(state).lower()

    def draw(count, _say):
        png = _grouped_bars(
            names, [("Raw units (mistake)", raw[count], MISTAKE_COLOR, ""), (f"Standardized ({correct_label})", standardized[count], CORRECT_COLOR, "")],
            f"SEX, FIQ, and {count} cortical features", "Model", "Validation MSE (years²), lower is better",
        )
        return png, f"<b>{count} cortical features:</b> KNN has MSE {raw[count][0]:.2f} with raw units and {standardized[count][0]:.2f} standardized (years²)."

    _with_control("Cortical features:", list(raw), start, draw)
