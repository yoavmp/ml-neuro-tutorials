"""Checks, comparison figures, and activities for Exercise 12.

Embedded verbatim (below the EMBED marker) in the notebook's collapsed setup
cell, after ``exercise_12_simulations.py`` and the ``REPEATED`` literal of
precomputed repeated simulations. See ``generate_exercise_12_notebook.py``.

``_check_*`` functions decide whether a repair is right from fitted rows,
columns, groups, or selection logic -- never from how good the score looks.
"""
# ruff: noqa: F405
from exercise_12_simulations import *  # noqa: F403
from exercise_12_simulations import _pattern_kernel  # noqa: F401

REPEATED: dict = {}
# --- EMBED ---
import copy

import ipywidgets as widgets
import matplotlib.pyplot as plt
from IPython.display import HTML, display

TRAIN_COLOR, TEST_COLOR = "#2a78d6", "#eb6834"
MISTAKE_COLOR, REPAIRED_COLOR, UNVERIFIED_COLOR = "#a3195b", "#1a9a82", "#8a8f98"
STUDY_SEED = 12


def keep_copy(**results):
    """Store independent copies, so later cells can never change them."""
    return copy.deepcopy(results)


def _tidy(ax, title=None, xlabel=None, ylabel=None):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="0.9", linewidth=0.8)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, fontsize=10)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9)
    ax.tick_params(labelsize=8)


def _bars(ax, groups, series, fmt="{:.1f}"):
    """Grouped bars with direct value labels. series: (label, values, color, sds or None)."""
    width = 0.8 / len(series)
    top = 0
    for i, (label, values, color, sds) in enumerate(series):
        x = np.arange(len(groups)) + (i - (len(series) - 1) / 2) * width
        ax.bar(x, values, width * 0.92, color=color, label=label, yerr=sds, ecolor="0.35", capsize=2, error_kw={"linewidth": 1})
        for xi, v, sd in zip(x, values, sds if sds is not None else [0] * len(values)):
            ax.annotate(fmt.format(v), (xi, max(v, 0) + sd), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=8)
            top = max(top, v + sd)
    ax.set_xticks(np.arange(len(groups)), groups)
    if top > 0:
        ax.set_ylim(top=top * 1.32)


def _legend(ax, **kwargs):
    ax.legend(fontsize=8, frameon=False, **kwargs)


def _show(fig):
    fig.tight_layout()
    plt.show()
    plt.close(fig)


def _status(verified, message):
    color, head = (REPAIRED_COLOR, "&#10003; Repair verified") if verified else (UNVERIFIED_COLOR, "Your version is not verified yet")
    display(HTML(f'<div style="border-left:5px solid {color};padding:6px 12px;margin:6px 0"><b>{head}.</b> {message}</div>'))


def _yours(verified):
    return ("Your version (repair verified)", REPAIRED_COLOR) if verified else ("Your version", UNVERIFIED_COLOR)


def _true_vs_pred(ax, y_true, pred, limits, title, color, unit):
    ax.scatter(y_true, pred, s=22, alpha=0.75, color=color, edgecolors="white", linewidths=0.4)
    ax.plot(limits, limits, color="0.45", linestyle="--", linewidth=1, label="perfect prediction")
    ax.set_xlim(limits)
    ax.set_ylim(limits)
    _tidy(ax, title, f"True value ({unit})", f"Predicted value ({unit})")
    _legend(ax, loc="upper left")


def _limits(*arrays):
    values = np.concatenate([np.ravel(a) for a in arrays])
    pad = 0.05 * (values.max() - values.min())
    return values.min() - pad, values.max() + pad


def _repeated(demo, *args):
    return REPEATED[demo]["|".join(str(a) for a in args)]


def _curve(ax, x, stats, color, label, marker="o", linestyle="-", band=True):
    mean, sd = np.array([s[0] for s in stats]), np.array([s[1] for s in stats])
    ax.plot(x, mean, color=color, marker=marker, markersize=5, linewidth=2, linestyle=linestyle, label=label)
    if band:
        ax.fill_between(x, mean - sd, mean + sd, color=color, alpha=0.13, linewidth=0)


def _activity(render, **controls):
    """Show controls above one output area that is cleared before every redraw."""
    output = widgets.Output()

    def redraw(_change=None):
        with output:
            output.clear_output(wait=True)
            render(**{name: control.value for name, control in controls.items()})

    for control in controls.values():
        control.observe(redraw, names="value")
    display(controls_row(*controls.values()), output)  # noqa: F821 -- defined earlier in the setup cell
    redraw()


def _choice(label, options, value):
    return widgets.SelectionSlider(
        options=options, value=value, description=label, continuous_update=False,
        style={"description_width": "initial"}, layout=widgets.Layout(width="380px", max_width="100%"),
    )


def _menu(label, options, value):
    return widgets.Dropdown(options=options, value=value, description=label, style={"description_width": "initial"})


# ---- 1.1.1 ------------------------------------------------------------------
def _check_scaler(result):
    X_train, X_val, y_train, y_val = make_scaler_data(STUDY_SEED)
    scaler, knn = result["scaler"], result["knn"]
    rows = int(np.max(scaler.n_samples_seen_))
    if rows == len(X_train) + len(X_val):
        return False, f"The scaler was still fitted on {rows} rows: {len(X_train)} training and {len(X_val)} validation. Change the rows given to <code>fit</code>."
    if rows != len(X_train) or not np.allclose(scaler.mean_, X_train.mean(axis=0)):
        return False, f"The scaler was fitted on {rows} rows whose means do not match the {len(X_train)} training rows."
    if not np.allclose(knn._fit_X, scaler.transform(X_train)):
        return False, "The scaler is right, but KNN was not trained on the training rows transformed by it."
    if not np.isclose(result["val_mse"], mean_squared_error(y_val, knn.predict(scaler.transform(X_val)))):
        return False, "The scaler is right, but the validation rows were not transformed by that same scaler."
    return True, f"The scaler learned its statistics from the {rows} training rows only, and both sets use that one scaler."


def compare_scaler(baseline, yours):
    verified, message = _check_scaler(yours)
    _status(verified, message)
    label, color = _yours(verified)
    X_train, X_val, _, _ = make_scaler_data(STUDY_SEED)
    display(
        pd.DataFrame(
            {
                "training rows": X_train.mean(axis=0),
                "baseline scaler": baseline["scaler"].mean_,
                "your scaler": yours["scaler"].mean_,
                "training rows ": X_train.std(axis=0),
                "baseline scaler ": baseline["scaler"].scale_,
                "your scaler ": yours["scaler"].scale_,
            },
            index=SCALER_FEATURES,
        )
        .set_axis(pd.MultiIndex.from_product([["learned mean", "learned SD"], ["training rows", "baseline scaler", "your scaler"]]), axis=1)
        .round(2)
    )
    before, after = (r["knn"].kneighbors(r["scaler"].transform(X_val), return_distance=False) for r in (baseline, yours))
    changed = np.mean([set(a) != set(b) for a, b in zip(before, after)])
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, key, ylabel, title in (
        (axes[0], None, "Learned SD (µV)", "SD used to rescale baseline voltage"),
        (axes[1], "val_mse", "MSE (points², lower is better)", "Validation error of KNN"),
    ):
        values = [r["scaler"].scale_[1] if key is None else r[key] for r in (baseline, yours)]
        _bars(ax, [""], [("Baseline (mistake)", values[:1], MISTAKE_COLOR, None), (label, values[1:], color, None)])
        _tidy(ax, title, None, ylabel)
        _legend(ax, loc="upper left")
    _show(fig)
    print(f"Validation rows whose 5 nearest neighbors differ between the two versions: {changed:.0%}")


def explore_scaler():
    shifts = [1, 2, 3, 4, 6, 8]

    def render(shift):
        r = scaler_experiment(STUDY_SEED, shift)
        fig, axes = plt.subplots(1, 3, figsize=(11, 3.5))
        for ax, values, title, ylabel in (
            (axes[0], [r[w]["scales"][1] for w in ("leaky", "honest")], "Learned SD of voltage", "SD (µV)"),
            (axes[1], [r[w]["val_mse"] for w in ("leaky", "honest")], "This simulated study", "Validation MSE (points²)"),
        ):
            _bars(ax, [""], [("Training + validation", values[:1], MISTAKE_COLOR, None), ("Training only", values[1:], REPAIRED_COLOR, None)])
            _tidy(ax, title, None, ylabel)
            _legend(ax, loc="upper left")
        for w, color, name, marker in (("leaky", MISTAKE_COLOR, "Training + validation", "o"), ("honest", REPAIRED_COLOR, "Training only", "s")):
            _curve(axes[2], shifts, [_repeated("scaler", s)[w] for s in shifts], color, name, marker)
        axes[2].axvline(shift, color="0.4", linestyle=":", linewidth=1.5)
        _tidy(axes[2], "Mean ± SD of 200 simulated studies", "Voltage spread, validation ÷ training", "Validation MSE (points²)")
        _legend(axes[2], loc="upper left")
        _show(fig)
        print(f"spread shift={shift}: validation MSE {r['leaky']['val_mse']:.1f} (training + validation) vs {r['honest']['val_mse']:.1f} (training only); "
              f"{r['changed_neighbors']:.0%} of validation rows changed neighbors")

    _activity(render, shift=_choice("Voltage spread shift (×):", shifts, 4))


# ---- 1.1.2 ------------------------------------------------------------------
def _region_parts():
    X_train, X_val, X_fresh, y_train, y_val, y_fresh = make_region_data(STUDY_SEED)
    scaler = StandardScaler().fit(X_train)
    return scaler.transform(X_train), scaler.transform(X_val), scaler.transform(X_fresh), y_train, y_val, y_fresh


def _check_pca_rows(result):
    Z_train, Z_val, *_ = _region_parts()
    pca, model = result["pca"], result["model"]
    rows = pca.n_samples_
    if rows == len(Z_train) + len(Z_val):
        return False, f"PCA was still fitted on {rows} rows, including all {len(Z_val)} validation rows. Change the rows given to <code>fit</code>."
    reference = PCA(n_components=10, svd_solver="full").fit(Z_train)
    if pca.n_components_ != 10:
        return False, "Keep 10 components in both versions, so that only the fitted rows differ."
    if rows != len(Z_train) or not np.allclose(np.abs(np.sum(pca.components_ * reference.components_, axis=1)), 1, atol=1e-4):
        return False, f"PCA was fitted on {rows} rows, but its directions do not match the {len(Z_train)} scaled training rows."
    if model.n_features_in_ != 10:
        return False, "The regression should use the 10 component scores."
    return True, f"The directions come from the {rows} training rows only."


def _pca_scores(result):
    _, Z_val, Z_fresh, _, y_val, y_fresh = _region_parts()
    out = {}
    for part, Z, y in (("validation", Z_val, y_val), ("fresh", Z_fresh, y_fresh)):
        scores = result["pca"].transform(Z)
        out[part] = (np.mean((Z - result["pca"].inverse_transform(scores)) ** 2), mean_squared_error(y, result["model"].predict(scores)))
    return out


def compare_pca_rows(baseline, yours):
    verified, message = _check_pca_rows(yours)
    _status(verified, message)
    label, color = _yours(verified)
    a, b = _pca_scores(baseline), _pca_scores(yours)
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.5))
    for ax, i, title, ylabel, fmt in (
        (axes[0], 0, "Rebuilding the 50 regions", "Reconstruction MSE (z-score²)", "{:.3f}"),
        (axes[1], 1, "Predicting the anxiety score", "Prediction MSE (points²)", "{:.1f}"),
    ):
        _bars(ax, ["40 validation\nparticipants", "1,000 independent\nparticipants"],
              [("Baseline (mistake)", [a["validation"][i], a["fresh"][i]], MISTAKE_COLOR, None),
               (label, [b["validation"][i], b["fresh"][i]], color, None)], fmt)
        _tidy(ax, title, None, ylabel)
        _legend(ax, loc="upper left")
    _show(fig)
    cosines = np.linalg.svd(baseline["pca"].components_ @ yours["pca"].components_.T, compute_uv=False)
    print(f"Overlap of the two sets of directions (1 = same subspace): {np.mean(cosines ** 2):.3f}")


def explore_pca_rows():
    def render(n_components, n_train):
        r = _repeated("pca_rows", n_components, n_train)
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.7))
        for ax, metric, title, ylabel, fmt in (
            (axes[0], "reconstruction_mse", "Rebuilding the 50 regions", "Reconstruction MSE (z-score²)", "{:.3f}"),
            (axes[1], "prediction_mse", "Predicting the anxiety score", "Prediction MSE (points²)", "{:.1f}"),
        ):
            series = []
            for w, name, color in (("leaky", "PCA on training + validation", MISTAKE_COLOR), ("honest", "PCA on training only", REPAIRED_COLOR)):
                stats = [r[f"{w}_{part}_{metric}"] for part in ("val", "fresh")]
                series.append((name, [s[0] for s in stats], color, [s[1] for s in stats]))
            _bars(ax, ["Validation rows", "Independent rows"], series, fmt)
            _tidy(ax, title + "\nmean ± SD of 200 simulated studies", None, ylabel)
            _legend(ax, loc="upper left")
        _show(fig)
        gain = [r[f"honest_{p}_reconstruction_mse"][0] - r[f"leaky_{p}_reconstruction_mse"][0] for p in ("val", "fresh")]
        change = [r[f"leaky_{p}_prediction_mse"][0] - r[f"honest_{p}_prediction_mse"][0] for p in ("val", "fresh")]
        print(f"components={n_components}, training rows={n_train}: subspace overlap {r['overlap'][0]:.2f}")
        print(f"Reconstruction gain from the mistake: {gain[0]:.3f} on validation rows, {gain[1]:.3f} on independent rows")
        print(f"Change in prediction MSE from the mistake: {change[0]:+.2f} on validation rows, {change[1]:+.2f} on independent rows (positive = worse)")

    _activity(render, n_components=_choice("Components kept:", [2, 5, 10, 15], 10), n_train=_choice("Training participants:", [20, 40, 80], 40))


# ---- 1.1.3 ------------------------------------------------------------------
def _check_selection(result):
    model, columns = result["cv_model"], result["cv_inputs"].shape[1]
    steps = [step for _, step in getattr(model, "steps", [])]
    selectors = [s for s in steps if isinstance(s, SelectKBest)]
    if columns == 20:
        return False, "Cross-validation still receives 20 voxels that were already chosen with every label. Give it the full voxel table."
    if columns != 10_000:
        return False, f"Cross-validation received {columns:,} voxels instead of the full 10,000."
    if not selectors:
        return False, "Cross-validation now receives every voxel, but its model has no selection step. Add the selector to the pipeline."
    if selectors[0].k != 20 or isinstance(steps[-1], SelectKBest):
        return False, "The pipeline should select 20 voxels and then classify."
    return True, "Each fold now chooses its own 20 voxels from its own training rows."


def compare_selection(baseline, yours):
    verified, message = _check_selection(yours)
    _status(verified, message)
    label, color = _yours(verified)
    fig, ax = plt.subplots(figsize=(7.5, 3.5))
    folds = [f"Fold {i}" for i in range(1, 6)] + ["Mean"]
    values = [[*r["fold_accuracy"] * 100, r["fold_accuracy"].mean() * 100] for r in (baseline, yours)]
    _bars(ax, folds, [("Baseline (mistake)", values[0], MISTAKE_COLOR, None), (label, values[1], color, None)], "{:.0f}")
    ax.axhline(50, color="0.3", linestyle="--", linewidth=1.2, label="chance (50%)")
    ax.set_ylim(0, 140)
    ax.set_yticks([0, 25, 50, 75, 100])
    _tidy(ax, "The labels are random: nothing can truly beat 50%", None, "Validation accuracy (%)")
    _legend(ax, loc="upper center", ncols=3)
    _show(fig)


def explore_selection():
    pool_sizes = [10, 30, 100, 300, 1000, 3000, 10_000]

    def render(n_features, n_selected):
        r = _repeated("selection", n_selected)
        fig, ax = plt.subplots(figsize=(8, 3.8))
        for w, name, color, marker in (("leaky", "Selected once, before CV", MISTAKE_COLOR, "o"), ("honest", "Selected inside every fold", REPAIRED_COLOR, "s")):
            _curve(ax, pool_sizes, [[100 * v for v in r[f"{w}_{p}"]] for p in pool_sizes], color, name, marker)
        ax.axhline(50, color="0.3", linestyle="--", linewidth=1.2, label="chance (50%)")
        ax.axvline(n_features, color="0.4", linestyle=":", linewidth=1.5)
        ax.set_xscale("log")
        ax.set_ylim(30, 105)
        _tidy(ax, "Mean ± SD of 100 simulated studies, 100 observations each", "Available noise voxels (log scale)", "Cross-validated accuracy (%)")
        _legend(ax, loc="upper left")
        _show(fig)
        k = min(n_selected, n_features)
        leaky, honest = r[f"leaky_{n_features}"], r[f"honest_{n_features}"]
        print(f"{n_features:,} voxels available, {k} selected: {leaky[0]:.1%} (before CV) vs {honest[0]:.1%} (inside each fold)")
        if k == n_features:
            print("Every voxel is kept, so there is nothing to select and the two workflows are identical.")

    _activity(
        render,
        n_features=_choice("Available voxels:", [(f"{p:,}", p) for p in pool_sizes], 10_000),
        n_selected=_menu("Voxels to select:", [5, 10, 20, 50], 20),
    )


# ---- 1.2.1 ------------------------------------------------------------------
def _check_columns(result, outcome, predictors):
    columns = list(result["feature_columns"])
    if outcome in columns:
        return False, f"<code>{outcome}</code> is the outcome, and it is still one of the inputs."
    if sorted(columns) != sorted(predictors):
        return False, f"The outcome is gone, but the inputs should be exactly these: {', '.join(predictors)}."
    return True, ""


def _check_target_column(result):
    ok, message = _check_columns(result, "reaction_time_ms", SLEEP_PREDICTORS)
    if ok and result["model"].n_features_in_ != len(SLEEP_PREDICTORS):
        return False, "The feature list is right, but the model was fitted on different columns."
    return ok, message or "Both partitions use only the four measurements available before reaction time is known."


def _compare_predictions(baseline, yours, verified, y_test, unit, extra=None):
    label, color = _yours(verified)
    limits = _limits(y_test, baseline["predicted"], yours["predicted"])
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 4))
    for ax, r, name, c in ((axes[0], baseline, "Baseline (mistake)", MISTAKE_COLOR), (axes[1], yours, label, color)):
        title = f"{name}\ntest R² = {r2_score(y_test, r['predicted']):.3f}, test MSE = {mean_squared_error(y_test, r['predicted']):.1f} {unit}²"
        _true_vs_pred(ax, y_test, r["predicted"], limits, title, c, unit)
    _show(fig)


def compare_target_column(baseline, yours):
    verified, message = _check_target_column(yours)
    _status(verified, message)
    _compare_predictions(baseline, yours, verified, make_sleep_table(STUDY_SEED)["reaction_time_ms"].to_numpy()[140:], "ms")
    print("Baseline weight on reaction_time_ms:", round(float(dict(zip(baseline["feature_columns"], baseline["model"].coef_)).get("reaction_time_ms", 0)), 3))


def explore_target_column():
    levels = [0.25, 0.5, 1, 2, 3]

    def render(noise_multiplier):
        r = target_column_experiment(STUDY_SEED, noise_multiplier)
        limits = _limits(r["y_test"], r["leaky"]["pred"], r["honest"]["pred"])
        fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.8))
        for ax, w, name, color in ((axes[0], "leaky", "Outcome among the inputs", MISTAKE_COLOR), (axes[1], "honest", "Predictors only", REPAIRED_COLOR)):
            _true_vs_pred(ax, r["y_test"], r[w]["pred"], limits, f"{name}\ntest R² = {r[w]['test_r2']:.3f}", color, "ms")
        for w, name, color, marker in (("leaky", "Outcome among the inputs", MISTAKE_COLOR, "o"), ("honest", "Predictors only", REPAIRED_COLOR, "s")):
            _curve(axes[2], levels, [_repeated("target_column", m)[f"{w}_test_r2"] for m in levels], color, name, marker)
        axes[2].axvline(noise_multiplier, color="0.4", linestyle=":", linewidth=1.5)
        axes[2].set_ylim(-0.2, 1.4)
        _tidy(axes[2], "Mean ± SD of 200 simulated studies", "Noise in reaction time (× default)", "Test R² (higher is better)")
        _legend(axes[2], loc="upper right")
        _show(fig)
        print(f"noise multiplier={noise_multiplier}: test R² {r['leaky']['test_r2']:.3f} (outcome included) vs {r['honest']['test_r2']:.3f} (predictors only)")

    _activity(render, noise_multiplier=_choice("Reaction-time noise (×):", levels, 1))


# ---- 1.2.2 ------------------------------------------------------------------
def _check_target_pca(result):
    ok, message = _check_columns(result, "attention_score", NETWORK_PREDICTORS)
    if not ok:
        return ok, message
    train = make_network_table(STUDY_SEED).iloc[:140][list(result["feature_columns"])]
    if result["scaler"].n_features_in_ != 4 or not np.allclose(result["scaler"].mean_, train.mean()):
        return False, "The feature list is right, but the scaler was not fitted on those columns of the training rows."
    if result["pca"].n_samples_ != 140 or result["pca"].n_features_in_ != 4:
        return False, "The feature list is right, but PCA was not fitted on those columns of the training rows."
    return True, "Neither transform needs the outcome, so a new participant can be processed."


def _loading_bars(ax, columns, loadings, title):
    loadings = np.asarray(loadings) * np.sign(np.sum(loadings))
    colors = [TEST_COLOR if c == "attention_score" else TRAIN_COLOR for c in columns]
    ax.barh(range(len(columns)), loadings, 0.65, color=colors)
    for i, v in enumerate(loadings):
        ax.annotate(f"{v:.2f}", (max(v, 0), i), xytext=(3, 0), textcoords="offset points", va="center", fontsize=8)
    ax.set_yticks(range(len(columns)), [c + (" (outcome)" if c == "attention_score" else "") for c in columns])
    ax.set_xlim(min(0, loadings.min() - 0.1), 1)
    ax.invert_yaxis()
    _tidy(ax, title, "Loading on component 1")


def compare_target_pca(baseline, yours):
    verified, message = _check_target_pca(yours)
    _status(verified, message)
    fig, axes = plt.subplots(1, 2, figsize=(9, 2.7))
    for ax, r, name in ((axes[0], baseline, "Baseline (mistake)"), (axes[1], yours, _yours(verified)[0])):
        _loading_bars(ax, r["feature_columns"], r["pca"].components_[0], name)
    _show(fig)
    _compare_predictions(baseline, yours, verified, make_network_table(STUDY_SEED)["attention_score"].to_numpy()[140:], "points")
    for name, r in (("Baseline", baseline), ("Your version", yours)):
        print(f"{name} needs these raw inputs for every new participant: {', '.join(r['feature_columns'])}")


def explore_target_pca():
    def render(n_components):
        r = target_pca_experiment(STUDY_SEED, n_components)
        limits = _limits(r["y_test"], r["leaky"]["pred"], r["honest"]["pred"])
        fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.8))
        _loading_bars(axes[0], r["leaky"]["columns"], r["leaky"]["loadings"], "Component 1, outcome included")
        for ax, w, name, color in ((axes[1], "leaky", "Outcome inside PCA", MISTAKE_COLOR), (axes[2], "honest", "Predictors only", REPAIRED_COLOR)):
            mean, sd = _repeated("target_pca", n_components)[f"{w}_test_r2"]
            _true_vs_pred(ax, r["y_test"], r[w]["pred"], limits, f"{name}: test R² = {r[w]['test_r2']:.3f}\n200 studies: {mean:.2f} ± {sd:.2f}", color, "points")
        _show(fig)
        print(f"components={n_components}: test R² {r['leaky']['test_r2']:.3f} (outcome inside PCA) vs {r['honest']['test_r2']:.3f} (predictors only)")

    _activity(render, n_components=_choice("Components kept:", [1, 2, 3, 4], 1))


# ---- 1.3.1 ------------------------------------------------------------------
def _check_tree(result):
    curves = tree_depth_experiment(STUDY_SEED)["curves"]
    if not (np.allclose(result["train_mse_by_depth"], curves["train"]) and np.allclose(result["val_mse_by_depth"], curves["val"])):
        return False, "The stored training and validation MSE values changed. Only the selection line needs a repair."
    by_train, by_val = (TREE_DEPTHS[int(np.argmin(curves[p]))] for p in ("train", "val"))
    if result["selected_depth"] == by_train:
        return False, f"Depth {by_train} has the lowest training MSE, so training error is still making the choice."
    if result["selected_depth"] != by_val:
        return False, f"Depth {result['selected_depth']} has neither the lowest training MSE nor the lowest validation MSE."
    return True, f"Depth {by_val} was chosen because it has the lowest validation MSE."


def _depth_curves(ax, curves, marks):
    x = np.arange(len(TREE_DEPTHS))
    ax.plot(x, curves["train"], color=TRAIN_COLOR, marker="o", linewidth=2, label="training MSE")
    ax.plot(x, curves["val"], color=TEST_COLOR, marker="s", linewidth=2, label="validation MSE")
    for depth, name, color, style in marks:
        ax.axvline(TREE_DEPTHS.index(depth), color=color, linestyle=style, linewidth=2, label=f"{name}: depth {depth}")
    ax.set_xticks(x, TREE_DEPTHS)
    ax.set_ylim(bottom=0, top=1.65 * max(curves["val"]))


def compare_tree(baseline, yours):
    verified, message = _check_tree(yours)
    _status(verified, message)
    label, color = _yours(verified)
    curves = tree_depth_experiment(STUDY_SEED)["curves"]
    fresh = [curves["fresh"][TREE_DEPTHS.index(r["selected_depth"])] for r in (baseline, yours)]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), width_ratios=[1.6, 1])
    _depth_curves(axes[0], curves, [(baseline["selected_depth"], "Baseline", MISTAKE_COLOR, "-"), (yours["selected_depth"], "Your version", color, "--")])
    _tidy(axes[0], "Both errors, with the two chosen depths", "Maximum tree depth", "MSE (spikes²/s²)")
    _legend(axes[0], loc="upper center", ncols=2)
    _bars(axes[1], [""], [("Baseline (mistake)", fresh[:1], MISTAKE_COLOR, None), (label, fresh[1:], color, None)])
    _tidy(axes[1], "Frozen choices on 2,000 independent rows", None, "MSE (spikes²/s²)")
    _legend(axes[1], loc="upper left")
    _show(fig)


def explore_tree():
    levels = [0.25, 0.5, 1, 1.5, 2]

    def render(rule, noise_multiplier):
        r = tree_depth_experiment(STUDY_SEED, noise_multiplier)
        chosen, color = r[rule], MISTAKE_COLOR if rule == "leaky" else REPAIRED_COLOR
        fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8), width_ratios=[1.3, 1])
        _depth_curves(axes[0], r["curves"], [(chosen["depth"], "Chosen", color, "-")])
        _tidy(axes[0], f"Rule: lowest {'training' if rule == 'leaky' else 'validation'} MSE", "Maximum tree depth", "MSE (spikes²/s²)")
        _legend(axes[0], loc="upper center", ncols=2)
        for w, name, c, marker in (("leaky", "Chosen by training MSE", MISTAKE_COLOR, "o"), ("honest", "Chosen by validation MSE", REPAIRED_COLOR, "s")):
            _curve(axes[1], levels, [_repeated("tree", m)[f"{w}_fresh_mse"] for m in levels], c, name, marker)
        axes[1].axvline(noise_multiplier, color="0.4", linestyle=":", linewidth=1.5)
        _tidy(axes[1], "Independent data, 200 simulated studies", "Noise in firing rate (× default)", "MSE (spikes²/s²)")
        _legend(axes[1], loc="upper left")
        _show(fig)
        print(f"rule={'training' if rule == 'leaky' else 'validation'} MSE: depth {chosen['depth']}, independent-data MSE {chosen['fresh_mse']:.1f}")

    _activity(
        render,
        rule=_menu("Choose depth by:", [("Lowest training MSE", "leaky"), ("Lowest validation MSE", "honest")], "leaky"),
        noise_multiplier=_choice("Firing-rate noise (×):", levels, 1),
    )


# ---- 1.3.2 ------------------------------------------------------------------
def _check_alpha(result):
    r = alpha_search_experiment(STUDY_SEED)
    order = np.argsort(ALPHA_SEQUENCE)
    val, test = r["val"][order], r["test"][order]
    scores = np.asarray(result["selection_mse"], float)
    if scores.shape == test.shape and np.allclose(scores, test):
        return False, "All 17 candidates were still scored on the test rows, so the test set is making the choice."
    if scores.shape != val.shape or not np.allclose(scores, val):
        return False, "The candidate scores match neither the validation rows nor the test rows. Use the validation inputs and the validation outcomes together."
    if not np.isclose(result["selected_alpha"], np.sort(ALPHA_SEQUENCE)[int(np.argmin(val))]):
        return False, "The scores come from the validation rows, but the selected alpha is not the one with the lowest score."
    if not np.isclose(result["reported_test_mse"], test[int(np.argmin(val))]):
        return False, "Alpha was selected correctly. Now report the test MSE of that one frozen model."
    return True, "Validation rows chose alpha, and the test rows were used once, after the choice was frozen."


def compare_alpha(baseline, yours):
    verified, message = _check_alpha(yours)
    _status(verified, message)
    label, color = _yours(verified)
    X_parts, y_parts = make_ridge_data(STUDY_SEED)
    fresh = [mean_squared_error(y_parts[3], Ridge(alpha=r["selected_alpha"]).fit(X_parts[0], y_parts[0]).predict(X_parts[3])) for r in (baseline, yours)]
    alphas = np.sort(ALPHA_SEQUENCE)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.7))
    for r, name, c, marker, style in ((baseline, "Baseline (mistake)", MISTAKE_COLOR, "o", "-"), (yours, label, color, "s", "--")):
        axes[0].plot(alphas, r["selection_mse"], color=c, marker=marker, linestyle=style, linewidth=1.8, markersize=4, label=f"{name}: alpha = {r['selected_alpha']:.3g}")
        axes[0].plot(r["selected_alpha"], min(r["selection_mse"]), marker="*", markersize=15, color=c, markeredgecolor="white")
    axes[0].set_xscale("log")
    _tidy(axes[0], "Scores used to choose alpha (star = chosen)", "Ridge alpha (log scale)", "MSE (points²)")
    _legend(axes[0], loc="best")
    _bars(axes[1], ["Reported\ntest MSE", "2,000 independent\nrows"],
          [("Baseline (mistake)", [baseline["reported_test_mse"], fresh[0]], MISTAKE_COLOR, None), (label, [yours["reported_test_mse"], fresh[1]], color, None)])
    _tidy(axes[1], "What was reported, and what to expect", None, "MSE (points², lower is better)")
    _legend(axes[1], loc="upper left")
    _show(fig)


def explore_alpha():
    breadths = [1, 3, 5, 9, 13, 17]

    def render(n_candidates):
        fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8), sharey=True)
        gaps = {}
        for ax, w, title, color in ((axes[0], "leaky", "Alpha chosen on the test rows", MISTAKE_COLOR), (axes[1], "honest", "Alpha chosen on the validation rows", REPAIRED_COLOR)):
            stats = [_repeated("alpha", m) for m in breadths]
            _curve(ax, breadths, [s[f"{w}_reported_mse"] for s in stats], color, "reported test MSE", "o", band=False)
            _curve(ax, breadths, [s[f"{w}_fresh_mse"] for s in stats], "0.25", "MSE on independent rows", "^", "--", band=False)
            ax.axvline(n_candidates, color="0.4", linestyle=":", linewidth=1.5)
            _tidy(ax, f"{title}\nmean of 300 simulated studies", "Number of alphas tried", "MSE (points², lower is better)")
            _legend(ax, loc="best")
            s = _repeated("alpha", n_candidates)
            gaps[w] = s[f"{w}_fresh_mse"][0] - s[f"{w}_reported_mse"][0]
        _show(fig)
        tried = sorted(ALPHA_SEQUENCE[:n_candidates])
        print(f"{n_candidates} candidate(s), alpha from {tried[0]:.3g} to {tried[-1]:.3g}")
        print(f"Average optimism (independent MSE minus reported MSE): {gaps['leaky']:.1f} when peeking, {gaps['honest']:.1f} with a validation set")

    _activity(render, n_candidates=_choice("Alphas tried:", breadths, 17))


# ---- 1.3.3 ------------------------------------------------------------------
def _check_winning_cv(result):
    X_parts, y_parts = make_candidate_data(STUDY_SEED)
    columns = result["winning_columns"]
    expected = mean_squared_error(y_parts[1], LinearRegression().fit(X_parts[0][:, columns], y_parts[0]).predict(X_parts[1][:, columns]))
    if np.isclose(result["reported_mse"], np.min(result["inner_cv_mse"])):
        return False, "The reported number is still the lowest of the 30 cross-validation scores, which is the score that chose the winner."
    if int(np.argmin(result["inner_cv_mse"])) != result["winner"]:
        return False, "Keep choosing the candidate with the lowest cross-validation MSE. Only the reported score needs a repair."
    if not np.isclose(result["reported_mse"], expected):
        return False, "The reported number is not the MSE of the winning model on the independent test rows."
    return True, "Cross-validation still chooses the winner, and untouched test rows now report its performance."


def compare_winning_cv(baseline, yours):
    verified, message = _check_winning_cv(yours)
    _status(verified, message)
    label, color = _yours(verified)
    X_parts, y_parts = make_candidate_data(STUDY_SEED)
    columns = baseline["winning_columns"]
    fresh = mean_squared_error(y_parts[2], LinearRegression().fit(X_parts[0][:, columns], y_parts[0]).predict(X_parts[2][:, columns]))
    fig, ax = plt.subplots(figsize=(7, 3.5))
    _bars(ax, [""], [("Baseline (mistake)", [baseline["reported_mse"]], MISTAKE_COLOR, None), (label, [yours["reported_mse"]], color, None)])
    ax.axhline(fresh, color="0.25", linestyle="--", linewidth=1.5, label="same model, 2,000 independent rows")
    ax.set_ylim(0, 1.5 * max(fresh, baseline["reported_mse"], yours["reported_mse"]))
    _tidy(ax, "Reported performance of the winning region set", None, "Reported MSE (points², lower is better)")
    _legend(ax, loc="upper left")
    _show(fig)
    print(f"MSE of the winning model on 2,000 independent rows: {fresh:.1f}")


def explore_winning_cv():
    counts = [1, 3, 10, 30]

    def render(n_candidates):
        r = REPEATED["winning_cv"][""]
        fig, ax = plt.subplots(figsize=(8.5, 3.8))
        for name, label, color, marker, style in (
            ("winning_cv", "Winning CV score", MISTAKE_COLOR, "o", "-"),
            ("nested_cv", "Nested CV", TRAIN_COLOR, "s", "--"),
            ("test", "Independent test rows", REPAIRED_COLOR, "^", "-"),
        ):
            stats = np.array([r[f"{name}_gap_{m}"] for m in counts])
            ax.errorbar(counts, stats[:, 0], 1.96 * stats[:, 1] / 300**0.5, color=color, marker=marker, linestyle=style, linewidth=2, capsize=3, label=label)
        ax.axhline(0, color="0.3", linewidth=1)
        ax.axvline(n_candidates, color="0.4", linestyle=":", linewidth=1.5)
        ax.set_xscale("log")
        ax.set_xticks(counts, counts)
        ax.minorticks_off()
        _tidy(ax, "Mean gap over 300 simulated studies (bars: 95% interval of the mean)", "Candidate region sets tried (log scale)", "Independent MSE − reported MSE (points²)\nabove 0 = report too optimistic")
        _legend(ax, loc="upper left")
        _show(fig)
        print(f"{n_candidates} candidate(s): gap {r[f'winning_cv_gap_{n_candidates}'][0]:+.1f} (winning CV), "
              f"{r[f'nested_cv_gap_{n_candidates}'][0]:+.1f} (nested CV), {r[f'test_gap_{n_candidates}'][0]:+.1f} (independent test)")

    _activity(render, n_candidates=_choice("Candidate region sets:", counts, 30))


# ---- 1.4 --------------------------------------------------------------------
SPLIT_TITLES = {"participants": "Whole participants held out", "conditions": "Whole conditions held out", "random": "Random cells held out"}
SPLIT_FOR_QUESTION = {
    "new participants": ("participants", "New participants doing familiar conditions"),
    "new conditions": ("conditions", "Familiar participants doing new conditions"),
    "missing cells": ("random", "Missing observations from familiar participants and conditions"),
}


def _grid(ax, table, is_test, title):
    cells = np.asarray(is_test).reshape(N_PARTICIPANTS, len(CONDITIONS))
    ax.imshow(cells, cmap=plt.matplotlib.colors.ListedColormap([TRAIN_COLOR, TEST_COLOR]), vmin=0, vmax=1, aspect="auto", interpolation="nearest")
    ax.set_xticks(range(len(CONDITIONS)), CONDITIONS, fontsize=8)
    ax.set_yticks([0, 9, 19, 29, 39], ["P01", "P10", "P20", "P30", "P40"], fontsize=8)
    ax.set_xticks(np.arange(-0.5, len(CONDITIONS)), minor=True)
    ax.set_yticks(np.arange(-0.5, N_PARTICIPANTS), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.6)
    ax.tick_params(which="minor", length=0)
    shared = overlap_counts(table, np.asarray(is_test))
    ax.set_title(f"{title}\nin both sets: {shared['participant']} participants, {shared['condition']} conditions", fontsize=9)
    ax.set_xlabel("Condition", fontsize=9)


def _grid_legend(fig):
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (TRAIN_COLOR, TEST_COLOR)]
    fig.legend(handles, ["training", "test"], loc="lower center", ncols=2, fontsize=9, frameon=False, bbox_to_anchor=(0.5, -0.05))


def draw_split_grids(table):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.8), sharey=True)
    for ax, split in zip(axes, SPLITS):
        mask = make_test_mask(table, split, STUDY_SEED)
        _grid(ax, table, mask, f"{SPLIT_TITLES[split]} ({mask.sum()} cells)")
    axes[0].set_ylabel("Participant", fontsize=9)
    _grid_legend(fig)
    _show(fig)


def _check_split(result, factor):
    """factor: the column whose levels must not be shared ('participant' or 'condition')."""
    table = make_trials(STUDY_SEED)
    other = {"participant": "condition", "condition": "participant"}[factor]
    is_test = np.asarray(result["is_test"], bool)
    if is_test.shape != (len(table),):
        return False, "<code>is_test</code> needs one True or False value for each of the 320 rows."
    shared, n_test = overlap_counts(table, is_test), int(is_test.sum())
    if shared[factor]:
        return False, f"{shared[factor]} {factor}s appear in both training and test rows. This question needs zero."
    if n_test != 80:
        return False, f"No {factor} is shared, but {n_test} rows are held out. Hold out 80, as in the baseline."
    if table[~is_test][other].nunique() != table[other].nunique():
        return False, f"Every {other} should still appear in the training rows."
    if result["model"].X_.shape[0] != 240:
        return False, "The split is right, but the model was not fitted on the 240 training rows."
    return True, f"Zero shared {factor}s, 80 test rows, and every {other} is represented in training."


def compare_split(baseline, yours, factor):
    verified, message = _check_split(yours, factor)
    _status(verified, message)
    label, color = _yours(verified)
    table = make_trials(STUDY_SEED)
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.6))
    _grid(axes[0], table, baseline["is_test"], "Baseline (mistake)")
    _grid(axes[1], table, yours["is_test"], label)
    axes[0].set_ylabel("Participant", fontsize=9)
    _bars(axes[2], [""], [("Baseline (mistake)", [baseline["test_rmse_ms"]], MISTAKE_COLOR, None), (label, [yours["test_rmse_ms"]], color, None)])
    _tidy(axes[2], "Test error", None, "RMSE (ms, lower is better)")
    _legend(axes[2], loc="upper left")
    _grid_legend(fig)
    _show(fig)


def explore_splits(n_splits=8):
    # The model is linear in reaction time, so each split needs one matrix.
    # Moving a slider only rescales the fixed effect draws: nothing is refitted.
    parts = {pc: make_trials(STUDY_SEED, *pc) for pc in ((0, 0), (1, 0), (0, 1))}
    table = parts[(0, 0)]
    X = table[[c for c in table.columns if c not in ("participant", "condition", "reaction_time_ms")]].to_numpy()
    rest = table["reaction_time_ms"].to_numpy()
    person, task = (parts[pc]["reaction_time_ms"].to_numpy() - rest for pc in ((1, 0), (0, 1)))
    operators = {}
    for split in SPLITS:
        for i in range(n_splits):
            held = make_test_mask(table, split, i)
            K = _pattern_kernel(X[~held], X[~held]) + 0.3 * np.eye((~held).sum())
            operators.setdefault(split, []).append((held, np.linalg.solve(K, _pattern_kernel(X[~held], X[held])).T))

    def rmse(split, y):
        errors = []
        for held, operator in operators[split]:
            mean = y[~held].mean()
            errors.append(np.mean((y[held] - mean - operator @ (y[~held] - mean)) ** 2))
        return float(np.sqrt(np.mean(errors)))

    def render(question, split, participant_effect, condition_effect):
        y = rest + participant_effect * person + condition_effect * task
        errors = {s: rmse(s, y) for s in SPLITS}
        right, text = SPLIT_FOR_QUESTION[question]
        if split == right:
            _status_text = f"<b>This split matches the question.</b> {text}: the test rows differ from training in the same way that future rows will."
        else:
            reason = {
                "new participants": "the training rows already contain the test participants, or the split holds out something other than people",
                "new conditions": "the training rows already contain the test conditions, or the split holds out something other than conditions",
                "missing cells": "it holds out whole rows or columns, although both the participant and the condition will be familiar",
            }[question]
            _status_text = f"<b>This split answers a different question.</b> For “{text.lower()}”, {reason}."
        display(HTML(f'<div style="border-left:5px solid {REPAIRED_COLOR if split == right else MISTAKE_COLOR};padding:6px 12px">{_status_text}</div>'))
        fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.5), width_ratios=[1, 1.5])
        _grid(axes[0], table, make_test_mask(table, split, STUDY_SEED), SPLIT_TITLES[split])
        axes[0].set_ylabel("Participant", fontsize=9)
        _grid_legend(fig)
        for i, s in enumerate(SPLITS):
            axes[1].bar(i, errors[s], 0.6, color=TEST_COLOR if s == split else "0.75")
            axes[1].annotate(f"{errors[s]:.0f}", (i, errors[s]), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=9)
        axes[1].set_xticks(range(3), ["Unseen\nparticipants", "Unseen\nconditions", "Random\ncells"])
        axes[1].set_ylim(0, 110)
        _tidy(axes[1], f"Test error, average of {n_splits} splits (orange = selected split)", None, "RMSE (ms, lower is better)")
        _show(fig)
        print(f"participant effect SD={participant_effect} ms, condition effect SD={condition_effect} ms: RMSE "
              f"{errors['participants']:.1f} (unseen participants), {errors['conditions']:.1f} (unseen conditions), {errors['random']:.1f} (random cells)")

    strengths = [0, 20, 40, 60, 80]
    _activity(
        render,
        question=_menu("Prediction question:", [(text, q) for q, (_, text) in SPLIT_FOR_QUESTION.items()], "new participants"),
        split=_menu("Split:", [(SPLIT_TITLES[s], s) for s in SPLITS], "random"),
        participant_effect=_choice("Participant effect SD (ms):", strengths, 40),
        condition_effect=_choice("Condition effect SD (ms):", strengths, 20),
    )


# ---- 2 ----------------------------------------------------------------------
def _check_scaling(result):
    X_train = make_scale_data(STUDY_SEED)[0]
    steps = [step for _, step in getattr(result["knn"], "steps", [])]
    if not steps:
        return False, "KNN still receives raw units, so the noise feature decides which participants are neighbors."
    if not isinstance(steps[0], StandardScaler) or not isinstance(steps[-1], KNeighborsRegressor):
        return False, "The pipeline should standardize first and then apply KNN."
    if steps[-1].n_neighbors != 10:
        return False, "Keep 10 neighbors in both versions, so that only the scaling differs."
    if not np.allclose(steps[0].mean_, X_train.mean(axis=0)):
        return False, "The scaler was not fitted on the training rows."
    return True, "Both features now contribute on the same scale, and the scaler learned from training rows only."


def compare_scaling(baseline, yours):
    verified, message = _check_scaling(yours)
    _status(verified, message)
    label, color = _yours(verified)
    _, _, _, y_val = make_scale_data(STUDY_SEED)
    limits = _limits(y_val, baseline["predicted"], yours["predicted"])
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 4))
    for ax, r, name, c in ((axes[0], baseline, "Baseline (mistake)", MISTAKE_COLOR), (axes[1], yours, label, color)):
        _true_vs_pred(ax, y_val, r["predicted"], limits, f"{name}\nvalidation MSE = {mean_squared_error(y_val, r['predicted']):.1f} years²", c, "years")
    _show(fig)


def explore_scaling():
    multipliers = [1, 3, 10, 30, 100, 300, 1000]
    unit_train, unit_val, _, _ = make_scale_data(STUDY_SEED, 1)
    z = StandardScaler().fit(unit_train)
    query = unit_val[:1]

    def render(noise_multiplier, model_name):
        X_train, X_val, y_train, y_val = make_scale_data(STUDY_SEED, noise_multiplier)
        r = scale_experiment(STUDY_SEED, noise_multiplier)
        names = list(SCALE_MODELS)
        fig, axes = plt.subplots(1, 3, figsize=(12, 3.9), width_ratios=[1.35, 1, 1])
        _bars(axes[0], ["KNN", "Linear\nregression", "Decision\ntree"],
              [("Raw units", [r[n]["raw"] for n in names], MISTAKE_COLOR, None), ("Standardized", [r[n]["scaled"] for n in names], REPAIRED_COLOR, None)], "{:.0f}")
        axes[0].set_ylim(0, 290)
        _tidy(axes[0], "Every model, same rows", None, "Validation MSE (years²)")
        _legend(axes[0], loc="upper right")
        axes[1].scatter(X_val[:, 0], y_val, s=14, color="0.8", label="true age")
        axes[1].scatter(X_val[:, 0], r[model_name]["raw_pred"], s=16, color=MISTAKE_COLOR, marker="o", label="raw units")
        axes[1].scatter(X_val[:, 0], r[model_name]["scaled_pred"], s=16, facecolors="none", edgecolors=REPAIRED_COLOR, marker="s", label="standardized")
        axes[1].set_ylim(0, 105)
        _tidy(axes[1], f"{model_name}: predictions", "Cortical thickness (mm)", "Age (years)")
        _legend(axes[1], loc="upper right")
        scaler = StandardScaler().fit(X_train)
        Q = X_val[:1]
        raw = np.argsort(np.linalg.norm(X_train - Q, axis=1))[:10]
        standardized = np.argsort(np.linalg.norm(scaler.transform(X_train) - scaler.transform(Q), axis=1))[:10]
        points, q = z.transform(unit_train), z.transform(query)[0]
        axes[2].scatter(*points.T, s=12, color="0.8")
        axes[2].scatter(*points[raw].T, s=40, color=MISTAKE_COLOR, label="neighbors, raw units")
        axes[2].scatter(*points[standardized].T, s=70, facecolors="none", edgecolors=REPAIRED_COLOR, marker="s", linewidths=1.6, label="neighbors, standardized")
        axes[2].scatter(*q, s=150, marker="*", color="black", label="one participant")
        axes[2].set_ylim(-3.2, 5.2)
        _tidy(axes[2], "Who are the 10 nearest neighbors?", "Thickness (SD units)", "Noise feature (SD units)")
        _legend(axes[2], loc="upper left")
        _show(fig)
        squared = (X_train[raw] - Q) ** 2
        everyone = (X_train - Q) ** 2
        print(f"noise multiplier={noise_multiplier}: the noise feature makes up {everyone[:, 1].sum() / everyone.sum():.1%} of the squared distances to all training rows")
        print(f"Mean raw distance to the 10 neighbors: {np.sqrt(squared.sum(axis=1)).mean():.3g}; neighbors shared by both versions: {len(set(raw) & set(standardized))} of 10")
        print(f"{model_name}: validation MSE {r[model_name]['raw']:.2f} (raw) vs {r[model_name]['scaled']:.2f} (standardized)")

    _activity(
        render,
        noise_multiplier=_choice("Noise feature × (log scale):", [(f"{m:,}", m) for m in multipliers], 100),
        model_name=_menu("Model in detail:", list(SCALE_MODELS), "KNN"),
    )
