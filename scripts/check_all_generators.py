#!/usr/bin/env python3
"""Check every registered exercise's generator scripts are not stale (WP70).

Replaces `.github/workflows/deploy.yml`'s old hardcoded
``for n in 01 02 ... 09; do ...; done`` full-gate staleness loop, which
never covered Exercises 10, 11, or 12 -- a full-gate CI run did not
actually verify those exercises' generators were up to date. Driven by
`scripts/exercise_registry.py` instead, so every exercise registered in
`book/config/exercise_manifest.json` is covered, including any future one,
with no change needed here.

Runs every exercise's `generator_scripts` with `--check` (both the cheap,
standard ones and the expensive ones, e.g. Exercise 9's SVR benchmark --
this is the full gate's own staleness check, which already pays for
everything else at full cost too).

Usage:
    .venv/bin/python scripts/check_all_generators.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exercise_registry  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    failures: list[str] = []
    for info in exercise_registry.load_exercises():
        for script in info.generator_scripts:
            cmd = [sys.executable, script, "--check"]
            print(f"+ {' '.join(cmd)}  (exercise {info.number})", flush=True)
            proc = subprocess.run(cmd, cwd=REPO_ROOT)
            if proc.returncode != 0:
                failures.append(f"exercise {info.number}: {' '.join(cmd)} (exit {proc.returncode})")
    if failures:
        print("\nFAILED generator checks:", file=sys.stderr)
        for f in failures:
            print(f"  {f}", file=sys.stderr)
        return 1
    print(f"\nOK: every registered exercise's generator(s) are up to date "
          f"({len(exercise_registry.all_exercise_numbers())} exercises).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
