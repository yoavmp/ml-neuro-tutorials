#!/usr/bin/env python3
"""Compute the results of Exercise 12's repaired code, for the student copy.

The student notebook must draw a correct reference before a repair is done,
without containing the solution. This script runs the reference notebook's own
visible cells (same data files, rows, and settings) and stores only the
resulting numbers in ``exercise_12_reference_results.json``.

For Section 1.1 it runs both the incorrect and the repaired function in 100
random splits (seeds 12 to 111) of every sample size, and stores each split's
validation MSE. The notebook generator embeds only their means.

Modes:
  --write   run the repaired code and store its results.
  --check   run it again and fail if the stored results, code, or data differ.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import os
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
DATA_FILES = [REPO_ROOT / "book" / "lite" / "files" / "data" / name for name in ("abide_age_brain.csv", "abide_age_brain_fiq.csv")]


def _round(values, digits=3):
    return [round(float(v), digits) for v in values]


def code_cells() -> dict[str, str]:
    import generate_exercise_12_notebook as gen

    cells = [s.render("reference") if isinstance(s, gen.Editable) else s for s in gen._all_specs("reference")]
    skip = ("show_question(", "compare_")
    return {
        c["id"]: "\n".join(line for line in c["source"].splitlines() if not line.startswith(skip))
        for c in cells
        if c["cell_type"] == "code" and not c["id"].endswith("-setup")
    }


SPLIT_SEEDS = range(12, 112)
SPLIT_FUNCTIONS = {  # Section 1.1: cell, and the function that both of its versions define
    "scaler": ("wp76-111", "knn_on_one_split"),
    "pca": ("wp76-112", "pca_regression_on_one_split"),
    "selection": ("wp76-113", "ridge_on_one_split"),
}


def split_mse(ns: dict, name: str, function) -> dict:
    """The validation MSE of one function in every split, per sample size."""
    scores: dict[str, list] = {}
    for n in ns["PARTICIPANT_COUNTS"]:
        scores[str(n)] = []
        for seed in SPLIT_SEEDS:
            X, y, cut = ns["sample_participants"](n, seed)
            X = ns["standardize"](X, cut) if name == "pca" else X
            scores[str(n)].append(function(X, y, cut))
        scores[str(n)] = _round(scores[str(n)])
    return scores


def compute() -> dict:
    import exercise_12_display as display

    ns = {k: v for k, v in vars(display).items() if not k.startswith("__")}
    versions: dict[str, dict] = {"example": {}, "repair": {}}
    old = os.getcwd()
    os.chdir(REPO_ROOT / "book" / "lite" / "files")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            for cell_id, source in code_cells().items():
                exec(source, ns)
                for name, (section, function) in SPLIT_FUNCTIONS.items():
                    for version in versions:
                        if cell_id == f"{section}-{version}":
                            versions[version][name] = ns[function]
    finally:
        os.chdir(old)

    def by_size(version: str) -> dict:
        return {name: split_mse(ns, name, versions[version][name]) for name in SPLIT_FUNCTIONS}

    return {
        "mistake_baseline": by_size("example"),
        "correct_reference": {
            **by_size("repair"),
            "target_column": _round(ns["your_target_column"]["predicted_age"]),
            "target_pca": _round(ns["your_target_pca"]["predicted_age"]),
            "tree": {"selected_depth": ns["your_tree"]["selected_depth"], "predicted_age": _round(ns["your_tree"]["predicted_age"])},
            "alpha": {k: _round(ns["your_alpha"][k]) for k in ("reported_mse", "audit_mse")},
            "scaling": {str(k): {name: round(float(mse), 3) for name, (_, mse) in v.items()} for k, v in ns["your_scaling"].items()},
        },
    }


def fingerprint() -> dict:
    return {
        "code_sha256": hashlib.sha256("\n\n".join(code_cells().values()).encode()).hexdigest(),
        "data_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in DATA_FILES},
    }


def differences(a, b, path="results") -> list[str]:
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return [f"{path}: different entries"]
        return [d for k in a for d in differences(a[k], b[k], f"{path}/{k}")]
    if np.shape(a) != np.shape(b) or not np.allclose(a, b, atol=0.002, rtol=0):
        return [f"{path}: values differ"]
    return []


def main() -> None:
    import generate_exercise_12_notebook as gen

    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    if parser.parse_args().write:
        gen.RESULTS_PATH.write_text(json.dumps({**fingerprint(), **compute()}, separators=(",", ":")).replace('],"', '],\n"') + "\n")
        print(f"wrote {gen.RESULTS_PATH.relative_to(REPO_ROOT)}")
        return
    stored = json.loads(gen.RESULTS_PATH.read_text())
    problems = [f"{key} is out of date" for key, value in fingerprint().items() if stored[key] != value]
    problems += differences({k: stored[k] for k in ("mistake_baseline", "correct_reference")}, compute())
    if problems:
        raise SystemExit("Exercise 12 reference results check failed (run --write):\n- " + "\n- ".join(problems))
    print("OK: reference results reproduce")


if __name__ == "__main__":
    main()
