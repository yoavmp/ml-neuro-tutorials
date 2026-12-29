"""Data loading, checks, and comparison graphs for Exercise 12.

Everything below the EMBED marker is copied verbatim into the notebook's
collapsed setup cell by ``generate_exercise_12_notebook.py``, which also adds
``CORRECT_REFERENCE``: results of the repaired code, computed in advance by
``generate_exercise_12_reference_results.py`` on the same ABIDE rows. They are
drawn only while the student's own repair is unverified, and are labeled so.

``_check_*`` functions inspect fitted rows, input columns, and selection logic,
never how good a score looks. Each returns (state, message), where state is
"verified", "mistake", or "changed".
"""
# ruff: noqa: F821 -- the notebook defines the data and split variables

import json
from pathlib import Path

import ipywidgets as widgets
from IPython.display import HTML, display

controls_row = None
MANIFEST_COLUMNS = json.loads(
    (Path(__file__).resolve().parents[1] / "book/lite/files/data/abide_age_brain.manifest.json").read_text()
)["predictor_columns"]
CORRECT_REFERENCE: dict = {}
CORTICAL_COLUMNS = MANIFEST_COLUMNS
# --- EMBED ---
import copy
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_squared_error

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
    return table[table["AGE_AT_SCAN"].notna()].reset_index(drop=True)


MISTAKE_COLOR, CORRECT_COLOR = "#a3195b", "#1a9a82"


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


def _finish(ax, title, xlabel, ylabel):
    ax.set_title(title, fontsize=11)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.figure.tight_layout()
    plt.show()
    plt.close(ax.figure)


def _identity(ax, *values):
    low, high = min(np.min(v) for v in values), max(np.max(v) for v in values)
    pad = 0.05 * (high - low)
    ax.plot([low - pad, high + pad], [low - pad, high + pad], color="0.4", linewidth=1, zorder=1)
    ax.set(xlim=(low - pad, high + pad), ylim=(low - pad, high + pad), aspect="equal")


def _age_scatter(state, observed, mistake, correct, title, details=("", "")):
    """Observed vs predicted age for the mistake and the correct version."""
    _, ax = plt.subplots(figsize=(6.4, 6.0))
    observed = np.asarray(observed)
    _identity(ax, observed, mistake, correct)
    for predicted, color, marker, name, detail in (
        (mistake, MISTAKE_COLOR, "o", "Mistake", details[0]),
        (correct, CORRECT_COLOR, "^", _correct_label(state), details[1]),
    ):
        mse = mean_squared_error(observed, predicted)
        ax.scatter(observed, predicted, s=30, alpha=0.5, color=color, marker=marker, linewidths=0, label=f"{name}{detail}: MSE {mse:.2f} years²")
    ax.legend(fontsize=9, loc="upper left", framealpha=0.9)
    _finish(ax, title, "Observed age (years)", "Predicted age (years)")


def _paired_scatter(state, mistake, correct, title, xlabel, ylabel):
    """One point per split: correct MSE on x, incorrect MSE on y."""
    mistake, correct = np.asarray(mistake), np.asarray(correct)
    _, ax = plt.subplots(figsize=(6.0, 6.0))
    _identity(ax, mistake, correct)
    ax.scatter(correct, mistake, s=32, alpha=0.6, color=MISTAKE_COLOR, linewidths=0, zorder=2)
    _finish(ax, title, f"{xlabel} (years²)", f"{ylabel} (years²)")
    print(
        f"Mean MSE: {mistake.mean():.2f} (mistake) vs {correct.mean():.2f} ({_correct_label(state).lower()}). "
        f"{(mistake < correct - 0.005).sum()} of {len(correct)} points are below the line, {(mistake > correct + 0.005).sum()} above."
    )


def _grouped_bars(groups, series, title, xlabel, ylabel):
    """Two bars per group. A color may be one color, or one color per group."""
    _, ax = plt.subplots(figsize=(7.2, 4.6))
    for shift, (name, values, color, hatch) in zip((-0.2, 0.2), series):
        bars = ax.bar(np.arange(len(groups)) + shift, values, 0.38, color=color, hatch=hatch, edgecolor="white", label=name)
        ax.bar_label(bars, fmt="%.2f", fontsize=9, padding=2)
    ax.set_xticks(np.arange(len(groups)), groups)
    ax.set_ylim(0, 1.3 * max(max(values) for _, values, _, _ in series))
    legend = ax.legend(fontsize=9, frameon=False, ncols=2, loc="upper center")
    for key, (_, _, color, _) in zip(legend.get_patches(), series):
        if not isinstance(color, str):
            key.set_facecolor("0.55")  # here the fill pattern tells the bars apart, and color marks the group
    _finish(ax, title, xlabel, ylabel)


def _with_control(label, options, value, draw):
    """One control above one graph; every change replaces the graph."""
    control = widgets.SelectionSlider(
        options=options, value=value, description=label, continuous_update=False, style={"description_width": "initial"}
    )
    output = widgets.Output()

    def redraw(_change=None):
        with output:
            output.clear_output(wait=True)
            draw(control.value)

    control.observe(redraw, names="value")
    display(controls_row(control), output)
    redraw()


def _correct(state, name, yours, setting=None):
    """The student's own results once verified; until then, the labeled reference."""
    if state == "verified":
        return yours
    stored = CORRECT_REFERENCE[name]
    return stored if setting is None else stored[str(setting)]


# ---- 1.1.1 ----
def _check_scaler(yours):
    for size in sorted(splits_by_size, key=lambda size: size != 50):  # the default setting first
        splits = splits_by_size[size]
        for i in (0, len(splits) - 1):
            train, validation = (X[rows] for rows in splits[i])
            y_train, y_validation = (y[rows] for rows in splits[i])
            scaler, knn, score = yours["function"](*splits[i])
            seen = int(np.max(scaler.n_samples_seen_))
            if seen == len(train) + len(validation):
                return "mistake", f"With {len(train)} training participants, the scaler was fitted on {seen} rows."
            if seen != len(train) or not np.allclose(scaler.mean_, train.mean(axis=0)):
                return "changed", f"The scaler was fitted on {seen} rows, which are not the {len(train)} training rows."
            if knn.n_neighbors != 5 or not np.allclose(knn._fit_X, scaler.transform(train)) or not np.allclose(knn._y, y_train):
                return "changed", "KNN should still use 5 neighbors and the scaled training rows."
            expected = mean_squared_error(y_validation, knn.predict(scaler.transform(validation)))
            if not np.isclose(score, expected) or not np.isclose(yours["mse"][size][i], expected):
                return "changed", "The returned score is not the validation MSE of this model."
    return "verified", "In every split checked, the scaler used the training rows only."


def compare_scaler(mistake, yours):
    state, message = _check_scaler(yours)
    _status(state, message)

    def draw(size):
        correct = _correct(state, "scaler", yours["mse"].get(size), size)
        _paired_scatter(
            state, mistake["mse"][size], correct, f"{size} training and {size // 4} validation participants, 100 random splits",
            f"Validation MSE, {_correct_label(state).lower()}", "Validation MSE, mistake",
        )

    _with_control("Training participants:", list(mistake["mse"]), 50, draw)


# ---- 1.1.2 ----
def _check_pca(yours):
    X_train, X_validation = X_train_val.iloc[train_rows], X_train_val.iloc[validation_rows]
    ages = y_train_val.iloc[train_rows].to_numpy()
    for n_components in component_counts:
        pca, model, predicted = yours[n_components]
        if pca.n_samples_ == len(X_train_val):
            return "mistake", f"PCA was fitted on all {pca.n_samples_} rows, including the {len(X_validation)} validation rows."
        if pca.n_samples_ != len(X_train) or not np.allclose(pca.mean_, X_train.mean()):
            return "changed", f"PCA was fitted on {pca.n_samples_} rows, which are not the {len(X_train)} training rows."
        if pca.n_components_ != n_components:
            return "changed", "Keep the same number of components."
        errors = ages - model.predict(pca.transform(X_train))
        if abs(errors.mean()) > 1e-6 or np.abs(errors @ pca.transform(X_train)).max() > 1e-4:
            return "changed", "The regression was not fitted on matching training components and training ages."
        if np.shape(predicted) != (len(X_validation),) or not np.allclose(predicted, model.predict(pca.transform(X_validation))):
            return "changed", "The predictions do not come from the validation rows, transformed with the fitted PCA."
    return "verified", "PCA used the training rows only, and the validation rows were only transformed."


def compare_pca(mistake, yours):
    state, message = _check_pca(yours)
    _status(state, message)

    def draw(n_components):
        correct = _correct(state, "pca", yours[n_components][-1], n_components)
        _age_scatter(state, y_validation, mistake[n_components][-1], correct, f"Validation participants, {n_components} components")

    _with_control("Components:", list(component_counts), 10, draw)


# ---- 1.1.3 ----
def _check_selection(yours):
    def strength(rows):
        ages = y_train_val.iloc[rows].to_numpy()
        return np.abs(np.corrcoef(X_train_val.iloc[rows].to_numpy(), ages, rowvar=False)[-1, :-1])

    from_training, from_all = strength(train_rows), strength(np.arange(len(X_train_val)))
    for top_percent in top_percents:
        correlations, selected, model, predicted = yours[top_percent]
        used = np.asarray(correlations, dtype=float)
        if used.shape != from_all.shape:
            return "changed", "The ranking needs one correlation per cortical feature."
        if np.allclose(used, from_all):
            return "mistake", "The ranking still uses the ages of the validation participants."
        if not np.allclose(used, from_training):
            return "changed", "The correlations do not match the training rows and their ages."
        size = int(np.ceil(len(cortical_columns) * top_percent / 100))
        strongest = set(np.argsort(-from_training, kind="stable")[:size])
        if list(selected) != [c for i, c in enumerate(cortical_columns) if i in strongest]:
            return "changed", f"The selected columns are not the top {top_percent}% of the training ranking."
        if model[-1].alpha != 10 or not np.allclose(model[0].mean_, X_train[selected].mean()):
            return "changed", "Keep the same Ridge model, fitted on the training rows."
        if not np.allclose(predicted, model.predict(X_validation[selected])):
            return "changed", "The predictions do not match the validation rows."
    return "verified", "The features were ranked with training participants only."


def compare_selection(mistake, yours):
    state, message = _check_selection(yours)
    _status(state, message)

    def draw(top_percent):
        correct = _correct(state, "selection", yours[top_percent][-1], top_percent)
        _age_scatter(state, y_validation, mistake[top_percent][-1], correct, f"Validation participants, top {top_percent}% of cortical features")

    _with_control("Features kept (%):", list(top_percents), 10, draw)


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
    _grouped_bars(
        ["Alpha chosen on test\n(mistake)", f"Alpha chosen on validation\n({_correct_label(state).lower()})"],
        [("Reported test MSE", means["reported_mse"], colors, ""), ("Independent audit MSE", means["audit_mse"], colors, "//")],
        f"Ridge regression, mean of {len(ridge_partitions)} random partitions", "How alpha was chosen", "Mean MSE (years²), lower is better",
    )


# ---- 1.3.3 ----
def _check_winning_cv(yours):
    if len(yours["reported_mse"]) != len(cv_searches):
        return "changed", "Keep one reported score per split."
    winning = [min(s["cv_mse"]) for s in cv_searches]
    if np.allclose(yours["reported_mse"], winning):
        return "mistake", "The reported score is still the winning cross-validation MSE."
    test = [mean_squared_error(y[s["test_rows"]], s["winning_model"].predict(X[s["test_rows"]])) for s in cv_searches]
    if not np.allclose(yours["reported_mse"], test):
        return "changed", "The reported score is not the winning model's MSE on the test participants."
    return "verified", "The report now comes from participants who played no part in the choice."


def compare_winning_cv(mistake, yours):
    state, message = _check_winning_cv(yours)
    _status(state, message)
    _paired_scatter(
        state, mistake["reported_mse"], _correct(state, "winning_cv", yours["reported_mse"]), f"The chosen model in {len(cv_searches)} random splits",
        f"Independent test MSE, {_correct_label(state).lower()}", "Winning CV MSE, mistake",
    )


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


def compare_scaling(mistake, yours):
    state, message = _check_scaling(yours)
    _status(state, message)

    def draw(count):
        names = list(mistake[count])
        correct = [yours[count][n][1] for n in names] if state == "verified" else [CORRECT_REFERENCE["scaling"][str(count)][n] for n in names]
        _grouped_bars(
            names, [("Raw units (mistake)", [mistake[count][n][1] for n in names], MISTAKE_COLOR, ""), (f"Standardized ({_correct_label(state).lower()})", correct, CORRECT_COLOR, "")],
            f"SEX, FIQ, and {count} cortical features", "Model", "Validation MSE (years²), lower is better",
        )

    _with_control("Cortical features:", list(cortical_counts), 20, draw)
