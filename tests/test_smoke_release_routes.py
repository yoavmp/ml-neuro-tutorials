"""Offline tests for scripts/smoke_release_routes.py's WP70 generalization:
smoke_check_exercise() must work for a download-only exercise (no
JupyterLite wiring, currently only Exercise 10) as well as the existing
JupyterLite-supported exercises -- previously it unconditionally checked
for a chapter_NN/exercise_NN JupyterLite transition page and lite
template/portable copy, which do not exist for Exercise 10 and would have
hard-failed the very first narrow-gate CI run that touched it.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_smoke_release_routes.py'
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from smoke_release_routes import smoke_check_exercise  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]


class DownloadOnlyExerciseSmokeCheck(unittest.TestCase):
    """Exercise 10 -- synthetic build_dir fixtures, since a full Sphinx
    build is too expensive for a unit test."""

    def test_passes_against_a_correctly_published_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_dir = Path(tmp)
            chapter_dir = build_dir / "chapters" / "chapter_10"
            chapter_dir.mkdir(parents=True)
            (chapter_dir / "placeholder.html").write_text(
                "<html><body>Download: exercise_10_deep_learning_portable.ipynb</body></html>"
            )
            errors = smoke_check_exercise(10, build_dir)
            self.assertEqual(errors, [])

    def test_fails_when_page_not_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            errors = smoke_check_exercise(10, Path(tmp))
            self.assertTrue(any("not published" in e for e in errors))

    def test_fails_when_page_does_not_reference_its_notebook(self):
        with tempfile.TemporaryDirectory() as tmp:
            build_dir = Path(tmp)
            chapter_dir = build_dir / "chapters" / "chapter_10"
            chapter_dir.mkdir(parents=True)
            (chapter_dir / "placeholder.html").write_text("<html><body>nothing here</body></html>")
            errors = smoke_check_exercise(10, build_dir)
            self.assertTrue(any("does not reference its own portable notebook" in e for e in errors))

    def test_never_requires_a_jupyterlite_template_or_lite_portable_copy(self):
        # These simply do not exist for a download-only exercise -- the
        # check must not look for them at all (previously it always did).
        with tempfile.TemporaryDirectory() as tmp:
            build_dir = Path(tmp)
            chapter_dir = build_dir / "chapters" / "chapter_10"
            chapter_dir.mkdir(parents=True)
            (chapter_dir / "placeholder.html").write_text(
                "<html><body>Download: exercise_10_deep_learning_portable.ipynb</body></html>"
            )
            # No book/lite/files/ directory at all under build_dir.
            errors = smoke_check_exercise(10, build_dir)
            self.assertEqual(errors, [])


class RealBuildSmokeCheck(unittest.TestCase):
    """Against this repo's own last local build, if one exists -- skipped
    otherwise (CI always builds the site before this step runs)."""

    def setUp(self):
        self.build_dir = REPO_ROOT / "book" / "_build" / "html"
        if not self.build_dir.is_dir():
            self.skipTest("no local book/_build/html -- build the site first to exercise this check")

    def test_every_registered_exercise_smoke_checks_clean(self):
        import exercise_registry

        for info in exercise_registry.load_exercises():
            errors = smoke_check_exercise(info.number, self.build_dir)
            self.assertEqual(errors, [], f"exercise {info.number}: {errors}")


if __name__ == "__main__":
    unittest.main()
