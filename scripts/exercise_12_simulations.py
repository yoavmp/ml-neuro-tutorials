"""Simulated data and paired experiments for Exercise 12.

Single source of truth: ``generate_exercise_12_notebook.py`` embeds everything
below the EMBED marker, verbatim, in the notebook's collapsed setup cell;
``generate_exercise_12_cache.py`` runs the same functions repeatedly to
precompute the repeated-simulation curves; the tests run them on independent
seeds. The code a student's kernel runs is therefore exactly the tested code.

Every ``*_experiment(seed, ...)`` function draws one simulated study and
scores BOTH workflows on it, so every comparison is paired by construction.
Strength-type settings multiply already-drawn standard-normal values, so
moving a control never changes the underlying draws.
"""
# --- EMBED ---
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

# ---- 1.1.1 scaler -----------------------------------------------------------
SCALER_FEATURES = ["hippocampal_volume_mm3", "baseline_voltage_uV"]


def make_scaler_data(seed, spread_shift=4.0, n_train=80, n_val=80):
    """Memory score depends on volume only. The voltage feature is irrelevant,
    and its spread is spread_shift times larger in the validation session."""
    rng = np.random.default_rng(seed)
    volume, voltage, noise = rng.normal(size=(3, n_train + n_val))
    voltage = voltage.copy()
    voltage[n_train:] *= spread_shift
    X = np.column_stack([3500 + 400 * volume, 10 * voltage])
    y = 50 + 10 * volume + 4 * noise
    return X[:n_train], X[n_train:], y[:n_train], y[n_train:]


def fit_scaled_knn(X_train, y_train, X_val, y_val, rows_for_scaler, n_neighbors=5):
    scaler = StandardScaler().fit(rows_for_scaler)
    knn = KNeighborsRegressor(n_neighbors=n_neighbors).fit(scaler.transform(X_train), y_train)
    X_val_scaled = scaler.transform(X_val)
    return {
        "scales": scaler.scale_.copy(),
        "neighbors": np.sort(knn.kneighbors(X_val_scaled, return_distance=False), axis=1),
        "val_mse": float(mean_squared_error(y_val, knn.predict(X_val_scaled))),
    }


def scaler_experiment(seed, spread_shift=4.0):
    X_train, X_val, y_train, y_val = make_scaler_data(seed, spread_shift)
    leaky = fit_scaled_knn(X_train, y_train, X_val, y_val, np.vstack([X_train, X_val]))
    honest = fit_scaled_knn(X_train, y_train, X_val, y_val, X_train)
    changed = np.mean([len(set(a) - set(b)) > 0 for a, b in zip(leaky["neighbors"], honest["neighbors"])])
    return {"leaky": leaky, "honest": honest, "changed_neighbors": float(changed)}


# ---- 1.1.2 PCA fitted on training + validation rows -------------------------
def make_region_data(seed, n_train=40, n_val=40, n_fresh=1000, n_regions=50):
    """50 simulated brain regions driven by 5 shared patterns; the anxiety
    score depends on the same patterns."""
    rng = np.random.default_rng(seed)
    loadings = rng.normal(size=(5, n_regions)) * np.array([1.0, 0.8, 0.6, 0.5, 0.4])[:, None]
    weights = rng.normal(size=5) * 4
    order = rng.normal(size=(n_fresh + n_val + 160, 5 + n_regions + 1))
    patterns, region_noise, y_noise = order[:, :5], order[:, 5:-1], order[:, -1]
    X = patterns @ loadings + region_noise
    y = 40 + patterns @ weights + 4 * y_noise
    val, fresh, train = slice(0, n_val), slice(n_val, n_val + n_fresh), slice(n_val + n_fresh, n_val + n_fresh + n_train)
    return X[train], X[val], X[fresh], y[train], y[val], y[fresh]


def pca_rows_experiment(seed, n_components=10, n_train=40):
    X_train, X_val, X_fresh, y_train, y_val, y_fresh = make_region_data(seed, n_train)
    scaler = StandardScaler().fit(X_train)
    Z_train, Z_val, Z_fresh = (scaler.transform(part) for part in (X_train, X_val, X_fresh))
    out = {}
    for name, rows in (("leaky", np.vstack([Z_train, Z_val])), ("honest", Z_train)):
        pca = PCA(n_components=n_components, svd_solver="full").fit(rows)
        model = LinearRegression().fit(pca.transform(Z_train), y_train)
        out[name] = {"components": pca.components_}
        for part, Z, y in (("val", Z_val, y_val), ("fresh", Z_fresh, y_fresh)):
            scores = pca.transform(Z)
            out[name][part + "_reconstruction_mse"] = float(np.mean((Z - pca.inverse_transform(scores)) ** 2))
            out[name][part + "_prediction_mse"] = float(mean_squared_error(y, model.predict(scores)))
    cosines = np.linalg.svd(out["leaky"]["components"] @ out["honest"]["components"].T, compute_uv=False)
    out["subspace_overlap"] = float(np.mean(cosines**2))
    return out


# ---- 1.1.3 feature selection before cross-validation ------------------------
def make_voxel_noise(seed, n_features=10_000, n_observations=100):
    """Pure noise: balanced random labels and voxels that know nothing about them."""
    rng = np.random.default_rng(seed)
    y = rng.permutation(np.repeat([0, 1], n_observations // 2))
    return rng.normal(size=(n_observations, n_features)), y


def selection_experiment(seed, n_features=10_000, n_selected=20, voxels=None):
    X, y = make_voxel_noise(seed) if voxels is None else voxels
    X = X[:, :n_features]
    k = min(n_selected, n_features)
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    classifier = LogisticRegression(max_iter=1000)
    X_selected = SelectKBest(f_classif, k=k).fit_transform(X, y)
    return {
        "leaky": float(cross_val_score(classifier, X_selected, y, cv=folds).mean()),
        "honest": float(cross_val_score(make_pipeline(SelectKBest(f_classif, k=k), classifier), X, y, cv=folds).mean()),
    }


# ---- 1.2.1 the outcome as a predictor ---------------------------------------
SLEEP_PREDICTORS = ["sleep_hours", "caffeine_mg", "age_years", "alpha_power_uV2"]


def make_sleep_table(seed, noise_multiplier=1.0, n=200):
    rng = np.random.default_rng(seed)
    z = rng.normal(size=(n, 5))
    table = pd.DataFrame(
        {
            "sleep_hours": 7 + 1.0 * z[:, 0],
            "caffeine_mg": 150 + 50 * z[:, 1],
            "age_years": 35 + 8 * z[:, 2],
            "alpha_power_uV2": 20 + 5 * z[:, 3],
        }
    )
    table["reaction_time_ms"] = 400 - 25 * z[:, 0] - 12 * z[:, 1] + 20 * z[:, 2] + 40 * noise_multiplier * z[:, 4]
    return table


def target_column_experiment(seed, noise_multiplier=1.0):
    table = make_sleep_table(seed, noise_multiplier)
    train, test = table.iloc[:140], table.iloc[140:]
    out = {}
    for name, columns in (("leaky", SLEEP_PREDICTORS + ["reaction_time_ms"]), ("honest", SLEEP_PREDICTORS)):
        model = LinearRegression().fit(train[columns], train["reaction_time_ms"])
        pred = model.predict(test[columns])
        out[name] = {
            "pred": pred,
            "test_mse": float(mean_squared_error(test["reaction_time_ms"], pred)),
            "test_r2": float(r2_score(test["reaction_time_ms"], pred)),
        }
    out["y_test"] = test["reaction_time_ms"].to_numpy()
    return out


# ---- 1.2.2 the outcome inside PCA -------------------------------------------
NETWORK_PREDICTORS = ["frontal", "parietal", "temporal", "occipital"]


def make_network_table(seed, n=200):
    """Four correlated, noisy network measurements sharing one signal with y."""
    rng = np.random.default_rng(seed)
    shared, y_noise = rng.normal(size=(2, n))
    noise = rng.normal(size=(n, 4))
    table = pd.DataFrame(0.7 * shared[:, None] + noise, columns=NETWORK_PREDICTORS)
    table["attention_score"] = 50 + 10 * (shared + 0.7 * y_noise)
    return table


def target_pca_experiment(seed, n_components=1):
    table = make_network_table(seed)
    train, test = table.iloc[:140], table.iloc[140:]
    out = {"y_test": test["attention_score"].to_numpy()}
    for name, columns in (("leaky", NETWORK_PREDICTORS + ["attention_score"]), ("honest", NETWORK_PREDICTORS)):
        pipeline = make_pipeline(StandardScaler(), PCA(n_components=n_components), LinearRegression())
        pipeline.fit(train[columns], train["attention_score"])
        pred = pipeline.predict(test[columns])
        out[name] = {
            "pred": pred,
            "columns": list(columns),
            "loadings": pipeline[1].components_[0] * np.sign(pipeline[1].components_[0].sum()),
            "test_mse": float(mean_squared_error(out["y_test"], pred)),
            "test_r2": float(r2_score(out["y_test"], pred)),
        }
    return out


# ---- 1.3.1 tree depth -------------------------------------------------------
TREE_DEPTHS = [1, 2, 3, 4, 5, 6, 8, 10, 15]


def make_curve_data(seed, noise_multiplier=1.0, n_train=120, n_val=120, n_fresh=2000):
    """A curved, noisy dose-response relation (firing rate against contrast)."""
    rng = np.random.default_rng(seed)
    n = n_train + n_val + n_fresh
    contrast, noise = rng.uniform(0, 100, n), rng.normal(size=n)
    y = 30 + 12 * np.sin(contrast / 15) + 0.1 * contrast + 6 * noise_multiplier * noise
    X = contrast.reshape(-1, 1)
    a, b = n_train, n_train + n_val
    return X[:a], X[a:b], X[b:], y[:a], y[a:b], y[b:]


def tree_depth_experiment(seed, noise_multiplier=1.0):
    X_train, X_val, X_fresh, y_train, y_val, y_fresh = make_curve_data(seed, noise_multiplier)
    curves = {"train": [], "val": [], "fresh": []}
    for depth in TREE_DEPTHS:
        tree = DecisionTreeRegressor(max_depth=depth, random_state=0).fit(X_train, y_train)
        for part, X, y in (("train", X_train, y_train), ("val", X_val, y_val), ("fresh", X_fresh, y_fresh)):
            curves[part].append(float(mean_squared_error(y, tree.predict(X))))
    leaky, honest = int(np.argmin(curves["train"])), int(np.argmin(curves["val"]))
    return {
        "curves": curves,
        "leaky": {"depth": TREE_DEPTHS[leaky], "fresh_mse": curves["fresh"][leaky]},
        "honest": {"depth": TREE_DEPTHS[honest], "fresh_mse": curves["fresh"][honest]},
    }


# ---- 1.3.2 test-set peeking -------------------------------------------------
# A fixed order that starts at alpha = 10 and widens outward, so a broader
# search always contains every candidate of a narrower one.
_ORDER = [8, 9, 7, 10, 6, 11, 5, 12, 4, 13, 3, 14, 2, 15, 1, 16, 0]
ALPHA_SEQUENCE = [float(a) for a in np.logspace(-1, 3, 17)[_ORDER]]


def make_ridge_data(seed, n_train=40, n_val=20, n_test=20, n_fresh=2000, n_features=30):
    rng = np.random.default_rng(seed)
    n = n_train + n_val + n_test + n_fresh
    X = rng.normal(size=(n, n_features))
    y = 50 + X @ rng.normal(size=n_features) * 1.5 + 8 * rng.normal(size=n)
    cuts = np.cumsum([n_train, n_val, n_test])
    return tuple(np.split(X, cuts)), tuple(np.split(y, cuts))


def alpha_search_experiment(seed, n_candidates=17):
    X_parts, y_parts = make_ridge_data(seed)
    models = [Ridge(alpha=a).fit(X_parts[0], y_parts[0]) for a in ALPHA_SEQUENCE[:n_candidates]]
    val, test, fresh = (
        np.array([mean_squared_error(y_parts[i], m.predict(X_parts[i])) for m in models]) for i in (1, 2, 3)
    )
    out = {"val": val, "test": test, "fresh": fresh}
    for name, scores in (("leaky", test), ("honest", val)):
        best = int(np.argmin(scores))
        out[name] = {"alpha": ALPHA_SEQUENCE[best], "reported_mse": float(test[best]), "fresh_mse": float(fresh[best])}
    return out


# ---- 1.3.3 reporting the winning CV score -----------------------------------
def make_candidate_sets(n_candidates=30, n_features=40, set_size=5):
    """A fixed sequence of candidate region sets, chosen without any data."""
    rng = np.random.default_rng(0)
    return [np.sort(rng.choice(n_features, set_size, replace=False)) for _ in range(n_candidates)]


def make_candidate_data(seed, n_dev=60, n_test=300, n_fresh=2000, n_features=40):
    rng = np.random.default_rng(seed)
    n = n_dev + n_test + n_fresh
    X = rng.normal(size=(n, n_features))
    y = 50 + X @ rng.normal(size=n_features) * 0.6 + 10 * rng.normal(size=n)
    cuts = [n_dev, n_dev + n_test]
    return tuple(np.split(X, cuts)), tuple(np.split(y, cuts))


def _linear_fit_predict(X_train, y_train, X_new):
    mean_x, mean_y = X_train.mean(axis=0), y_train.mean()
    weights = np.linalg.lstsq(X_train - mean_x, y_train - mean_y, rcond=None)[0]
    return mean_y + (X_new - mean_x) @ weights


def cv_mse(X, y, columns, n_splits=5):
    folds = KFold(n_splits=n_splits, shuffle=True, random_state=0).split(X)
    return float(
        np.mean([np.mean((y[b] - _linear_fit_predict(X[a][:, columns], y[a], X[b][:, columns])) ** 2) for a, b in folds])
    )


def winning_cv_experiment(seed, candidate_counts=(1, 3, 10, 30)):
    X_parts, y_parts = make_candidate_data(seed)
    X_dev, y_dev = X_parts[0], y_parts[0]
    candidates = make_candidate_sets(max(candidate_counts))
    inner = np.array([cv_mse(X_dev, y_dev, c) for c in candidates])
    outer = []  # per outer fold: every candidate's inner score and outer-fold error
    for a, b in KFold(n_splits=5, shuffle=True, random_state=1).split(X_dev):
        outer.append(
            [
                (cv_mse(X_dev[a], y_dev[a], c), np.mean((y_dev[b] - _linear_fit_predict(X_dev[a][:, c], y_dev[a], X_dev[b][:, c])) ** 2))
                for c in candidates
            ]
        )
    outer = np.array(outer)
    out = {}
    for m in candidate_counts:
        winner = int(np.argmin(inner[:m]))
        columns = candidates[winner]
        test, fresh = (
            float(np.mean((y_parts[i] - _linear_fit_predict(X_dev[:, columns], y_dev, X_parts[i][:, columns])) ** 2))
            for i in (1, 2)
        )
        nested = float(np.mean([fold[np.argmin(fold[:m, 0]), 1] for fold in outer]))
        out[m] = {"winning_cv": float(inner[winner]), "nested_cv": nested, "test": test, "fresh": fresh}
    return out


# ---- 1.4 participants x conditions ------------------------------------------
CONDITIONS = list("ABCDEFGH")
N_PARTICIPANTS = 40
_ID_COLUMNS = ["participant", "condition"]


def make_trials(seed, participant_effect_ms=40.0, condition_effect_ms=20.0):
    """One observation for each of 40 participants x 8 conditions.

    Features: 6 columns carrying a stable participant pattern, 6 carrying a
    stable condition pattern, and one transferable arousal signal. Reaction
    time adds a participant effect, a condition effect, the arousal effect,
    and trial noise. The patterns are drawn independently of both effects, so
    no feature encodes reaction time directly."""
    rng = np.random.default_rng(seed)
    p = np.repeat(np.arange(N_PARTICIPANTS), len(CONDITIONS))
    c = np.tile(np.arange(len(CONDITIONS)), N_PARTICIPANTS)
    participant_patterns = rng.normal(size=(N_PARTICIPANTS, 6)) * 10
    condition_patterns = rng.normal(size=(len(CONDITIONS), 6)) * 10
    participant_z, condition_z = rng.normal(size=N_PARTICIPANTS), rng.normal(size=len(CONDITIONS))
    participant_z = (participant_z - participant_z.mean()) / participant_z.std()
    condition_z = (condition_z - condition_z.mean()) / condition_z.std()
    arousal, trial_noise = rng.normal(size=(2, len(p)))
    table = pd.DataFrame(
        {"participant": [f"P{i + 1:02d}" for i in p], "condition": [CONDITIONS[i] for i in c]}
    )
    features = np.column_stack(
        [
            participant_patterns[p] + rng.normal(size=(len(p), 6)),
            condition_patterns[c] + rng.normal(size=(len(p), 6)),
            arousal,
        ]
    )
    names = [f"person_eeg_{i}_uV" for i in range(1, 7)] + [f"task_eeg_{i}_uV" for i in range(1, 7)] + ["arousal_z"]
    table[names] = features
    table["reaction_time_ms"] = (
        500 + participant_effect_ms * participant_z[p] + condition_effect_ms * condition_z[c] + 15 * arousal + 15 * trial_noise
    )
    return table


def _pattern_kernel(A, B):
    """Similarity of two sets of trials: same-person pattern + same-task
    pattern + linear arousal. The first two are near 0 for unfamiliar levels."""

    def rbf(P, Q):
        sq = (P**2).sum(1)[:, None] + (Q**2).sum(1)[None, :] - 2 * P @ Q.T
        return np.exp(-np.maximum(sq, 0) / (2 * 6.0**2))

    return rbf(A[:, :6], B[:, :6]) + rbf(A[:, 6:12], B[:, 6:12]) + 0.3 * np.outer(A[:, 12], B[:, 12])


class FamiliarPatternModel:
    """Kernel ridge regression: learns one reaction-time offset for each
    familiar person pattern and task pattern, plus a linear arousal effect.
    For an unfamiliar pattern the corresponding offset falls back to zero."""

    def fit(self, X, y):
        self.X_, self.mean_ = np.asarray(X, float), float(np.mean(y))
        K = _pattern_kernel(self.X_, self.X_)
        self.dual_ = np.linalg.solve(K + 0.3 * np.eye(len(K)), np.asarray(y, float) - self.mean_)
        return self

    def predict(self, X):
        return self.mean_ + _pattern_kernel(np.asarray(X, float), self.X_) @ self.dual_


def make_test_mask(table, split, seed):
    """True for held-out rows. Every split holds out exactly 80 of 320 rows."""
    rng = np.random.default_rng(seed)
    if split == "participants":
        chosen = rng.choice(table["participant"].unique(), 10, replace=False)
        return table["participant"].isin(chosen).to_numpy()
    if split == "conditions":
        chosen = rng.choice(CONDITIONS, 2, replace=False)
        return table["condition"].isin(chosen).to_numpy()
    while True:  # random cells; redraw in the rare case a level lost every training row
        mask = np.zeros(len(table), bool)
        mask[rng.choice(len(table), 80, replace=False)] = True
        training = table[~mask]
        if training["participant"].nunique() == N_PARTICIPANTS and training["condition"].nunique() == len(CONDITIONS):
            return mask


def overlap_counts(table, is_test):
    training, test = table[~is_test], table[is_test]
    return {c: len(set(training[c]) & set(test[c])) for c in _ID_COLUMNS}


SPLITS = ["participants", "conditions", "random"]


def split_experiment(seed, participant_effect_ms=40.0, condition_effect_ms=20.0, n_splits=8):
    """Test RMSE (ms) of the same model under the three splits, averaged over
    n_splits draws of each split of the same simulated table."""
    table = make_trials(seed, participant_effect_ms, condition_effect_ms)
    features = [c for c in table.columns if c not in _ID_COLUMNS + ["reaction_time_ms"]]
    X, y = table[features].to_numpy(), table["reaction_time_ms"].to_numpy()
    out = {}
    for split in SPLITS:
        errors = []
        for i in range(n_splits):
            held = make_test_mask(table, split, i)
            model = FamiliarPatternModel().fit(X[~held], y[~held])
            errors.append(mean_squared_error(y[held], model.predict(X[held])))
        out[split] = float(np.sqrt(np.mean(errors)))
    return out


# ---- 2 feature scale --------------------------------------------------------
SCALE_MODELS = {
    "KNN": lambda: KNeighborsRegressor(n_neighbors=10),
    "Linear regression": lambda: LinearRegression(),
    "Decision tree": lambda: DecisionTreeRegressor(max_depth=4, random_state=0),
}


def make_scale_data(seed, noise_multiplier=100.0, n_train=150, n_val=150):
    """Cortical thickness predicts age; the second feature is pure noise whose
    unit is multiplied by noise_multiplier."""
    rng = np.random.default_rng(seed)
    thickness, unrelated, noise = rng.normal(size=(3, n_train + n_val))
    X = np.column_stack([2.5 + 0.2 * thickness, 0.2 * unrelated * noise_multiplier])
    y = 45 - 12 * thickness + 4 * noise
    return X[:n_train], X[n_train:], y[:n_train], y[n_train:]


def scale_experiment(seed, noise_multiplier=100.0):
    X_train, X_val, y_train, y_val = make_scale_data(seed, noise_multiplier)
    out = {}
    for name, make_model in SCALE_MODELS.items():
        raw = make_model().fit(X_train, y_train)
        scaled = make_pipeline(StandardScaler(), make_model()).fit(X_train, y_train)
        out[name] = {
            "raw_pred": raw.predict(X_val),
            "scaled_pred": scaled.predict(X_val),
            "raw": float(mean_squared_error(y_val, raw.predict(X_val))),
            "scaled": float(mean_squared_error(y_val, scaled.predict(X_val))),
        }
    return out
