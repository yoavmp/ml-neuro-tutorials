#!/usr/bin/env python3
"""Export FIQ for Exercise 12, row-aligned with the shared brain table.

``abide_age_brain.csv`` (age + 360 cortical-thickness columns) has no FIQ, and
no participant id to look it up by. This small file adds SEX and FIQ for the
same 1004 participants in the same order, from the same two pinned, checksummed
sources (``abide_modeling_data.load_modeling_frame``). FIQ is blank where the
source has no valid value. The existing shared exports are not modified.

Modes:
  --write  (network): download, verify checksums, and write the CSV + manifest.
  --check  (offline): checksum, schema, and row alignment of the committed file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

DATA_DIR = REPO_ROOT / "book" / "lite" / "files" / "data"
CSV_PATH = DATA_DIR / "abide_age_brain_fiq.csv"
SIDECAR_PATH = DATA_DIR / "abide_age_brain_fiq.manifest.json"
BRAIN_CSV_PATH = DATA_DIR / "abide_age_brain.csv"
DEMOGRAPHICS_CSV_PATH = DATA_DIR / "abide_age_brain_demographics.csv"
COLUMNS = ["age", "sex", "fiq"]


def write() -> None:
    from abide_modeling_data import load_modeling_frame

    frame = load_modeling_frame()
    table = frame.loc[frame["age"].notna(), ["age", "sex", "FIQ"]].rename(columns={"FIQ": "fiq"})
    table["age"] = table["age"].map("{:.6f}".format)
    table["sex"] = table["sex"].astype(int)
    table["fiq"] = table["fiq"].where(table["fiq"] > 0)  # ABIDE writes missing scores as -9999
    table.to_csv(CSV_PATH, index=False)
    sidecar = {
        "schemaVersion": 1,
        "source": "abide_modeling_data.load_modeling_frame(), filtered to age.notna() -- identical mask/order to export_abide_lite_data.py",
        "file": CSV_PATH.name,
        "sha256": hashlib.sha256(CSV_PATH.read_bytes()).hexdigest(),
        "participant_count": len(table),
        "columns": COLUMNS,
        "sex_labels": {"1": "Male", "2": "Female"},
        "fiq_missing_count": int(table["fiq"].isna().sum()),
        "alignment_note": "Row-for-row aligned with abide_age_brain.csv; 'age' is included only so that --check can verify this.",
    }
    SIDECAR_PATH.write_text(json.dumps(sidecar, indent=2) + "\n")
    print(f"wrote {CSV_PATH.relative_to(REPO_ROOT)} ({len(table)} participants)")


def check() -> None:
    sidecar = json.loads(SIDECAR_PATH.read_text())
    table = pd.read_csv(CSV_PATH, dtype={"age": str})
    problems = []
    if hashlib.sha256(CSV_PATH.read_bytes()).hexdigest() != sidecar["sha256"]:
        problems.append("checksum mismatch")
    if list(table.columns) != COLUMNS or len(table) != sidecar["participant_count"]:
        problems.append("unexpected columns or row count")
    if int(table["fiq"].isna().sum()) != sidecar["fiq_missing_count"] or (table["fiq"].dropna() <= 0).any():
        problems.append("unexpected missing or invalid FIQ values")
    for path in (BRAIN_CSV_PATH, DEMOGRAPHICS_CSV_PATH):
        if list(pd.read_csv(path, usecols=["age"], dtype=str)["age"]) != list(table["age"]):
            problems.append(f"rows are not aligned with {path.name}")
    if list(pd.read_csv(DEMOGRAPHICS_CSV_PATH)["sex"]) != list(table["sex"]):
        problems.append("sex differs from abide_age_brain_demographics.csv")
    if problems:
        raise SystemExit("abide_age_brain_fiq export check failed:\n- " + "\n- ".join(problems))
    print(f"OK: {CSV_PATH.relative_to(REPO_ROOT)} matches its manifest and is row-aligned with abide_age_brain.csv")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    write() if parser.parse_args().write else check()
