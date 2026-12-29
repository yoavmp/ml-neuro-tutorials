#!/usr/bin/env python3
"""Precompute and audit Exercise 12's repeated simulations.

--run    simulate every activity grid (seeds 1000, 1001, ...) and write
         exercise_12_cache_result.json, which the notebook generator embeds.
--check  recompute a few cheap repetitions and compare them with the
         per-repetition values stored in the committed file.
--audit  re-run every demonstration's default setting on INDEPENDENT seeds
         (5000, 5001, ...), apply the pass criteria below, print a Markdown
         table, and exit non-zero if any criterion fails.

Runs in parallel, one process per core with single-threaded linear algebra.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exercise_12_simulations as sim  # noqa: E402

RESULT_PATH = Path(__file__).resolve().parent / "exercise_12_cache_result.json"
CACHE_SEED, AUDIT_SEED = 1000, 5000

GRIDS = {
    "scaler": [(s,) for s in (1, 2, 3, 4, 6, 8)],
    "pca_rows": [(k, n) for k in (2, 5, 10, 15) for n in (20, 40, 80)],
    "selection": [(k,) for k in (5, 10, 20, 50)],
    "target_column": [(m,) for m in (0.25, 0.5, 1, 2, 3)],
    "target_pca": [(k,) for k in (1, 2, 3, 4)],
    "tree": [(m,) for m in (0.25, 0.5, 1, 1.5, 2)],
    "alpha": [(m,) for m in (1, 3, 5, 9, 13, 17)],
    "winning_cv": [()],
    "splits": [(p, c) for p in (0, 20, 40, 60, 80) for c in (0, 20, 40, 60, 80)],
    "scale": [(m,) for m in (1, 3, 10, 30, 100, 300, 1000)],
}
REPEATS = {"scaler": 200, "pca_rows": 200, "selection": 100, "target_column": 200, "target_pca": 200,
           "tree": 200, "alpha": 300, "winning_cv": 300, "splits": 30, "scale": 100}
DEFAULTS = {"scaler": (4,), "pca_rows": (10, 40), "selection": (20,), "target_column": (1,), "target_pca": (1,),
            "tree": (1,), "alpha": (17,), "winning_cv": (), "splits": (40, 20), "scale": (100,)}
SELECTION_FEATURES = (10, 30, 100, 300, 1000, 3000, 10_000)
CV_COUNTS = (1, 3, 10, 30)


def measure(demo: str, args: tuple, seed: int) -> dict[str, float]:
    """Flat {metric: value} for one simulated study."""
    if demo == "scaler":
        r = sim.scaler_experiment(seed, *args)
        return {"leaky": r["leaky"]["val_mse"], "honest": r["honest"]["val_mse"], "changed": r["changed_neighbors"]}
    if demo == "pca_rows":
        r = sim.pca_rows_experiment(seed, *args)
        return {f"{w}_{m}": r[w][m] for w in ("leaky", "honest") for m in r[w] if m != "components"} | {
            "overlap": r["subspace_overlap"]
        }
    if demo == "selection":
        voxels = sim.make_voxel_noise(seed)
        out = {}
        for p in SELECTION_FEATURES:
            r = sim.selection_experiment(seed, p, *args, voxels=voxels)
            out |= {f"leaky_{p}": r["leaky"], f"honest_{p}": r["honest"]}
        return out
    if demo in ("target_column", "target_pca"):
        r = getattr(sim, demo + "_experiment")(seed, *args)
        return {f"{w}_{m}": r[w][m] for w in ("leaky", "honest") for m in ("test_mse", "test_r2")}
    if demo == "tree":
        r = sim.tree_depth_experiment(seed, *args)
        return {f"{w}_{m}": float(r[w][m]) for w in ("leaky", "honest") for m in ("depth", "fresh_mse")}
    if demo == "alpha":
        r = sim.alpha_search_experiment(seed, *args)
        return {f"{w}_{m}": r[w][m] for w in ("leaky", "honest") for m in ("reported_mse", "fresh_mse")}
    if demo == "winning_cv":
        r = sim.winning_cv_experiment(seed, CV_COUNTS)
        return {f"{name}_gap_{m}": r[m]["fresh"] - r[m][name] for m in CV_COUNTS for name in ("winning_cv", "nested_cv", "test")}
    if demo == "splits":
        return sim.split_experiment(seed, *args)
    if demo == "scale":
        r = sim.scale_experiment(seed, *args)
        return {f"{model}|{k}": r[model][k] for model in r for k in ("raw", "scaled")}
    raise KeyError(demo)


def _job(job):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    return measure(*job)


def key(args: tuple) -> str:
    return "|".join(str(a) for a in args)


def run_jobs(jobs: list, pool) -> list:
    return pool.map(_job, jobs, chunksize=4)


def summarise(rows: list[dict]) -> dict:
    return {
        m: [float(f"{np.mean([r[m] for r in rows]):.6g}"), float(f"{np.std([r[m] for r in rows], ddof=1):.6g}")]
        for m in rows[0]
    }


def build_cache(pool) -> dict:
    jobs, index = [], []
    for demo, grid in GRIDS.items():
        for args in grid:
            for i in range(REPEATS[demo]):
                jobs.append((demo, args, CACHE_SEED + i))
                index.append((demo, key(args)))
    results = run_jobs(jobs, pool)
    grouped: dict = {}
    for (demo, k), r in zip(index, results):
        grouped.setdefault(demo, {}).setdefault(k, []).append(r)
    return {
        "seed_start": CACHE_SEED,
        "repeats": REPEATS,
        "summary": {d: {k: summarise(rows) for k, rows in g.items()} for d, g in grouped.items()},
        "first_repetitions": {d: [{m: float(f"{v:.8g}") for m, v in r.items()} for r in g[key(DEFAULTS[d])][:2]] for d, g in grouped.items()},
    }


def check_cache() -> list[str]:
    """Compare two stored repetitions per demonstration with fresh ones."""
    cache = json.loads(RESULT_PATH.read_text())
    problems = []
    if cache["repeats"] != REPEATS or cache["seed_start"] != CACHE_SEED:
        problems.append("repeat counts or seed policy changed: re-run --run")
    for demo, grid in GRIDS.items():
        if set(cache["summary"].get(demo, {})) != {key(a) for a in grid}:
            problems.append(f"{demo}: grid differs from the committed cache")
        for i, stored in enumerate(cache["first_repetitions"][demo]):
            fresh = measure(demo, DEFAULTS[demo], CACHE_SEED + i)
            for m, v in stored.items():
                if abs(fresh[m] - v) > 1e-3 * max(1.0, abs(v)) + (0.021 if demo == "selection" else 0):
                    problems.append(f"{demo} repetition {i} {m}: stored {v}, recomputed {fresh[m]}")
    return problems


# --- independent audit --------------------------------------------------------
# Criteria were written before any audit or cache seed was simulated (only
# seeds 9000-9029 were used while designing the simulations).
AUDIT_JOBS = {
    "scaler": [(4,), (1,)], "pca_rows": [(10, 40)], "selection": [(20,)], "target_column": [(1,)], "target_pca": [(1,)],
    "tree": [(1,)], "alpha": [(17,), (1,)], "winning_cv": [()],
    "splits": [(40, 20), (80, 20), (40, 60), (0, 0)], "scale": [(100,), (1,)],
}


def audit(pool) -> tuple[list[tuple], bool]:
    jobs = [(d, a, AUDIT_SEED + i) for d, grid in AUDIT_JOBS.items() for a in grid for i in range(REPEATS[d])]
    data: dict = {}
    for (d, a, _), r in zip(jobs, run_jobs(jobs, pool)):
        data.setdefault((d, a), []).append(r)

    def col(d, a, m):
        return np.array([r[m] for r in data[(d, a)]])

    rows = []

    def add(label, metric, base, repaired, expected, ok):
        fmt = lambda v: f"{v.mean():.3f} ± {v.std(ddof=1):.3f}"  # noqa: E731
        rows.append((label, len(base), metric, fmt(base), fmt(repaired), expected, "PASS" if ok else "FAIL"))

    L, H = col("scaler", (4,), "leaky"), col("scaler", (4,), "honest")
    add("1.1.1 scaler rows", "validation MSE (points²)", L, H, "mistake ≥20% lower (looks better)", L.mean() < 0.8 * H.mean())
    c = col("scaler", (4,), "changed")
    add("1.1.1 neighbours", "fraction of validation rows with changed neighbours", c, 0 * c, "≥0.5 changed", c.mean() >= 0.5)
    L, H = col("scaler", (1,), "leaky"), col("scaler", (1,), "honest")
    add("1.1.1 no shift", "validation MSE", L, H, "within 5%", abs(L.mean() - H.mean()) < 0.05 * H.mean())
    g = lambda part, m: (col("pca_rows", (10, 40), f"leaky_{part}_{m}"), col("pca_rows", (10, 40), f"honest_{part}_{m}"))  # noqa: E731
    (lv, hv), (lf, hf) = g("val", "reconstruction_mse"), g("fresh", "reconstruction_mse")
    add("1.1.2 PCA rows", "validation reconstruction MSE (z²)", lv, hv, "mistake lower in ≥95% of studies", np.mean(lv < hv) >= 0.95)
    add("1.1.2 fresh rows", "fresh reconstruction MSE (z²)", lf, hf, "validation gain ≥2× fresh gain", (hv - lv).mean() >= 2 * (hf - lf).mean())
    add("1.1.2 prediction", "validation prediction MSE (points²)", *g("val", "prediction_mse"), "no direction required", True)
    add("1.1.2 fresh prediction", "fresh prediction MSE (points²)", *g("fresh", "prediction_mse"), "no direction required", True)
    L, H = col("selection", (20,), "leaky_10000"), col("selection", (20,), "honest_10000")
    add("1.1.3 selection", "CV accuracy (labels are random)", L, H, "mistake ≥0.75; repair 0.50 ± 0.03", L.mean() >= 0.75 and abs(H.mean() - 0.5) <= 0.03)
    L, H = col("selection", (20,), "leaky_10"), col("selection", (20,), "honest_10")
    add("1.1.3 k = p", "CV accuracy, 10 features", L, H, "identical", np.allclose(L, H))
    L, H = col("target_column", (1,), "leaky_test_r2"), col("target_column", (1,), "honest_test_r2")
    add("1.2.1 y in X", "test R²", L, H, "mistake >0.999; repair 0.2–0.6", L.min() > 0.999 and 0.2 < H.mean() < 0.6)
    L, H = col("target_pca", (1,), "leaky_test_r2"), col("target_pca", (1,), "honest_test_r2")
    add("1.2.2 y in PCA", "test R²", L, H, "mistake higher by ≥0.15", (L - H).mean() >= 0.15)
    L, H = col("tree", (1,), "leaky_fresh_mse"), col("tree", (1,), "honest_fresh_mse")
    add("1.3.1 tree depth", "independent-data MSE (spikes²/s²)", L, H, "mistake ≥20% higher", L.mean() >= 1.2 * H.mean())
    o = lambda a, w: col("alpha", a, f"{w}_fresh_mse") - col("alpha", a, f"{w}_reported_mse")  # noqa: E731
    L, H = o((17,), "leaky"), o((17,), "honest")
    add("1.3.2 test peeking", "optimism: fresh − reported MSE", L, H, "mistake ≥5; mistake − repair ≥5; repair within ±3 SE of 0",
        L.mean() >= 5 and (L - H).mean() >= 5 and abs(H.mean()) <= 3 * H.std(ddof=1) / len(H) ** 0.5)
    L, H = o((1,), "leaky"), o((1,), "honest")
    add("1.3.2 one candidate", "optimism: fresh − reported MSE", L, H, "identical", np.allclose(L, H))
    W, N, T = (col("winning_cv", (), f"{n}_gap_30") for n in ("winning_cv", "nested_cv", "test"))
    add("1.3.3 winning CV (repair = test)", "optimism: fresh − reported MSE", W, T, "mistake ≥10; test within ±3 SE of 0", W.mean() >= 10 and abs(T.mean()) <= 3 * T.std(ddof=1) / len(T) ** 0.5)
    add("1.3.3 winning CV (repair = nested)", "optimism: fresh − reported MSE", W, N, "nested gap less than half as large", abs(N.mean()) < W.mean() / 2)
    s = lambda a: {k: col("splits", a, k) for k in sim.SPLITS}  # noqa: E731
    base, more_p, more_c, zero = s((40, 20)), s((80, 20)), s((40, 60)), s((0, 0))
    add("1.4 new participants", "test RMSE (ms), random → participant split", base["random"], base["participants"], "participant split ≥10 ms higher", (base["participants"] - base["random"]).mean() >= 10)
    add("1.4 new conditions", "test RMSE (ms), random → condition split", base["random"], base["conditions"], "condition split ≥5 ms higher", (base["conditions"] - base["random"]).mean() >= 5)
    dp, dc = more_p["participants"] - base["participants"], more_p["conditions"] - base["conditions"]
    add("1.4 participant effect 40→80 ms", "RMSE increase (ms), condition → participant split", dc, dp, "participant split ≥25; condition split <5", dp.mean() >= 25 and dc.mean() < 5)
    dp, dc = more_c["participants"] - base["participants"], more_c["conditions"] - base["conditions"]
    add("1.4 condition effect 20→60 ms", "RMSE increase (ms), participant → condition split", dp, dc, "condition split ≥25; participant split <5", dc.mean() >= 25 and dp.mean() < 5)
    means = [v.mean() for v in zero.values()]
    add("1.4 zero effects", "RMSE (ms), random → participant split", zero["random"], zero["participants"], "all three splits within 4 ms", max(means) - min(means) < 4)
    f = lambda a, m, k: col("scale", a, f"{m}|{k}")  # noqa: E731
    L, H = f((100,), "KNN", "raw"), f((100,), "KNN", "scaled")
    add("2 KNN", "validation MSE (years²)", L, H, "raw ≥3× standardized", L.mean() >= 3 * H.mean())
    L, H = f((100,), "Linear regression", "raw"), f((100,), "Linear regression", "scaled")
    add("2 linear regression", "validation MSE (years²)", L, H, "equal within 1e-6, and to scale 1", np.allclose(L, H, atol=1e-6) and np.allclose(L, f((1,), "Linear regression", "raw"), atol=1e-6))
    L, H = f((100,), "Decision tree", "raw"), f((100,), "Decision tree", "scaled")
    add("2 decision tree", "validation MSE (years²)", L, H, "means within 1%, and to scale 1", abs(L.mean() / H.mean() - 1) < 0.01 and abs(L.mean() / f((1,), "Decision tree", "raw").mean() - 1) < 0.01)
    return rows, all(r[-1] == "PASS" for r in rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    for flag in ("--run", "--check", "--audit"):
        group.add_argument(flag, action="store_true")
    args = parser.parse_args()
    if args.check:
        problems = check_cache()
        if problems:
            raise SystemExit("\n".join(problems))
        print("OK: cache reproduces")
        return
    with Pool(max(1, (os.cpu_count() or 2) - 2)) as pool:
        if args.run:
            RESULT_PATH.write_text(json.dumps(build_cache(pool), indent=1) + "\n")
            print(f"wrote {RESULT_PATH.name}")
        else:
            rows, ok = audit(pool)
            print("| Demonstration | Repeats | Metric | Mistake (mean ± SD) | Repaired (mean ± SD) | Criterion | Result |")
            print("|---|---|---|---|---|---|---|")
            for r in rows:
                print("| " + " | ".join(str(x) for x in r) + " |")
            if not ok:
                raise SystemExit(1)


if __name__ == "__main__":
    main()
