"""Repository-wide content audit for WP25: the syllabus-aligned notebook
restructure (Exercise 3's KNN/bias-variance material merged into Exercise 2;
the old Exercise 4 classification lesson moved wholesale to become the new
Exercise 3; Exercises 4-12 added as placeholder pages; the pre-WP25 notebook
structure preserved on archive/pre-syllabus-notebook-structure, whose tip is
the immutable commit ``PRE_SYLLABUS_ARCHIVE_COMMIT`` below).

Standard-library ``unittest``; no network. Uses ``git`` (local, offline) only
to confirm the pre-syllabus commit's content and the Syllabus page's
byte-for-byte content against that commit -- no other test in this file
touches git.

WP26R note: these checks address the pre-syllabus content by immutable
**commit SHA**, never by the ``archive/pre-syllabus-notebook-structure``
branch name. A CI checkout (``actions/checkout@v4``) does not create other
branches locally, so a branch-name lookup fails there even though the
identical commit is reachable as an ancestor of ``main`` once the checkout
has full history (``fetch-depth: 0``, set in ``.github/workflows/deploy.yml``).
Confirming that the branch *ref itself* still points at this exact commit,
with no drift, is a release-time / repository check (performed against
``origin`` during deployment, e.g. WP26/WP26R's "confirm archive integrity"
steps) rather than an offline unit test -- verifying a remote branch pointer
inherently needs network access or a full local clone of that branch, which
this offline suite intentionally does not require.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_wp25_content_audit.py'
"""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# The exact WP24 tip: the pre-syllabus notebook structure's immutable commit.
# Also the tip of archive/pre-syllabus-notebook-structure (recorded in
# WPs/WP25_SYLLABUS_ALIGNED_NOTEBOOK_RESTRUCTURE.md and
# WPs/reports/WP24_REPORT.md; branch-pointer identity verified at deployment
# time, not here -- see module docstring).
PRE_SYLLABUS_ARCHIVE_COMMIT = "914841c4c6033f232d96ce33b6dbcc23eda1c766"

EXERCISE_TITLES = {
    1: "Exercise 1: Exploratory Data Analysis",
    2: "Exercise 2: Regression and Bias-Variance Trade-Off",
    # WP60 swapped Exercises 3 and 4's subjects (see WPs/reports/
    # WP60_REPORT.md) -- the titles below reflect the post-swap wording,
    # not WP25's own original assignment.
    3: "Exercise 3: Validation and Cross-Validation",
    4: "Exercise 4: Classification and Metrics",
    5: "Exercise 5: Regularization and Feature Selection",
    6: "Exercise 6: Decision Trees",
    7: "Exercise 7: Boosting and Gradient Boosting",
    8: "Exercise 8: Unsupervised Learning",
    9: "Exercise 9: Advanced Models",
    # WP38 gave Exercise 10 its final, notebook-facing title (the syllabus and
    # Word course overview are unchanged and still show the WP25 placeholder
    # wording "Common Machine Learning Mistakes" -- out of scope for WP38).
    10: "Exercise 10: Examples and Common Mistakes",
    # WP57 renamed Exercise 11's placeholder title; WP61/WP61D then built and
    # published it as a real, active notebook under the same title (see
    # WPs/reports/WP61D_REPORT.md) -- the syllabus/Word course overview
    # wording, if any, is unchanged and out of scope here, same as Exercise
    # 10's own precedent above.
    11: "Exercise 11: Embeddings and RSA",
    # WP57 built Exercise 12 as a real, published "Common Mistakes and
    # Pitfalls" notebook -- reassigned from the Exercise 10 slot it was once
    # envisioned to reuse, not the WP25 placeholder wording below. See
    # WPs/reports/WP57_RELEASE_REPORT.md.
    12: "Exercise 12: Common Mistakes and Pitfalls",
}

FINAL_PROJECT_NEEDLES = (
    "final project",
    "final-project",
    "capstone",
)


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    )
    return result.stdout


def _commit_exists(sha: str) -> bool:
    # Offline: only inspects the local object database populated by whatever
    # checkout is already present -- never fetches.
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


class PreSyllabusArchiveContentTests(unittest.TestCase):
    def test_pre_syllabus_commit_is_present_in_local_history(self):
        self.assertTrue(
            _commit_exists(PRE_SYLLABUS_ARCHIVE_COMMIT),
            f"{PRE_SYLLABUS_ARCHIVE_COMMIT} is not resolvable in this checkout -- "
            "needs full history (fetch-depth: 0), not just the tip commit.",
        )

    def test_pre_syllabus_commit_preserves_the_old_knn_exercise_3(self):
        text = _git(
            "show", f"{PRE_SYLLABUS_ARCHIVE_COMMIT}:book/chapters/chapter_03/exercise_03.ipynb"
        )
        self.assertIn("Exercise 3: KNN and the Bias", text)
        self.assertIn("knn_abc.json", text)

    def test_pre_syllabus_commit_preserves_the_old_classification_exercise_4(self):
        text = _git(
            "show", f"{PRE_SYLLABUS_ARCHIVE_COMMIT}:book/chapters/chapter_04/exercise_04.ipynb"
        )
        self.assertIn("Exercise 4: Classification with Logistic Regression", text)


class ExerciseOneThroughTwelveTitles(unittest.TestCase):
    def _title_of(self, n: int) -> str:
        # Exercises 1-12 are all real, published pages. Most are notebooks
        # (their own canonical page is the .ipynb, title in the first
        # cell). WP73 moved Exercise 11 to a static Colab/local-only
        # download page (book/chapters/chapter_11/exercise_11.md, the same
        # pattern Exercise 10's own placeholder.md already used) -- its
        # title is the first Markdown line instead.
        import json

        if n == 11:
            path = REPO_ROOT / "book" / "chapters" / "chapter_11" / "exercise_11.md"
            return path.read_text(encoding="utf-8").splitlines()[0].strip().lstrip("#").strip()

        path = REPO_ROOT / "book" / "chapters" / f"chapter_{n:02d}" / f"exercise_{n:02d}.ipynb"
        nb = json.loads(path.read_text(encoding="utf-8"))
        return "".join(nb["cells"][0]["source"]).strip().lstrip("#").strip()

    def test_every_exercise_title_matches_the_required_syllabus_wording(self):
        for n, expected in EXERCISE_TITLES.items():
            with self.subTest(exercise=n):
                self.assertEqual(self._title_of(n), expected)

    def test_titles_use_title_case_for_the_named_phrases(self):
        required_phrases = (
            "Regression and Bias-Variance Trade-Off",
            "Classification and Metrics",
            "Validation and Cross-Validation",
            "Regularization and Feature Selection",
            "Advanced Models",
            "Embeddings and RSA",
            "Common Mistakes and Pitfalls",
        )
        all_titles = " | ".join(EXERCISE_TITLES.values())
        for phrase in required_phrases:
            self.assertIn(phrase, all_titles)

    def test_no_exercise_13(self):
        self.assertNotIn(13, EXERCISE_TITLES)
        self.assertFalse((REPO_ROOT / "book" / "chapters" / "chapter_13").exists())


class NoFinalProjectReferences(unittest.TestCase):
    def test_no_final_project_reference_in_any_exercise_1_to_12_page(self):
        for n in range(1, 13):
            if n == 11:
                # WP73: Exercise 11's page is now exercise_11.md, not .ipynb
                # -- see _title_of's own comment above.
                path = REPO_ROOT / "book" / "chapters" / "chapter_11" / "exercise_11.md"
            else:
                path = REPO_ROOT / "book" / "chapters" / f"chapter_{n:02d}" / f"exercise_{n:02d}.ipynb"
            text = path.read_text(encoding="utf-8").lower()
            for needle in FINAL_PROJECT_NEEDLES:
                self.assertNotIn(needle, text, (n, needle))

    def test_no_final_project_reference_in_portable_notebooks(self):
        for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12):
            path = (
                REPO_ROOT
                / "book"
                / "downloads"
                / f"chapter_{n:02d}"
                / f"exercise_{n:02d}_portable.ipynb"
            )
            text = path.read_text(encoding="utf-8").lower()
            for needle in FINAL_PROJECT_NEEDLES:
                self.assertNotIn(needle, text, (n, needle))


class NoDuplicateActiveCopies(unittest.TestCase):
    def test_only_one_active_classification_notebook(self):
        # WP27 replaced the Exercise 4 placeholder with a real validation/
        # cross-validation notebook. It must not become a second copy of the
        # classification lesson that already lives in Exercise 3.
        ex4_nb = (REPO_ROOT / "book" / "chapters" / "chapter_04" / "exercise_04.ipynb").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("LogisticRegression", ex4_nb)
        self.assertNotIn("confusion matrix", ex4_nb.lower())
        self.assertFalse(
            (REPO_ROOT / "book" / "chapters" / "chapter_04" / "exercise_04.md").exists()
        )

    def test_only_one_active_copy_of_the_transferred_knn_material(self):
        # WP41 moved Exercise 2's KNN material off book/chapters/chapter_02/
        # (now a JupyterLite transition page, see
        # tests/test_exercise_02_transition_page.py) into
        # scripts/reference_notebooks/exercise_02_reference.ipynb (the
        # completed fixed-k=20 fit is a "YOUR CODE HERE" activity in the
        # student-facing template, so only the reference notebook has the
        # real, executed fit). It must appear exactly once there, and nowhere
        # in the other active chapter notebooks.
        reference = (
            REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_02_reference.ipynb"
        ).read_text(encoding="utf-8")
        self.assertEqual(reference.count("KNeighborsRegressor(n_neighbors=20)"), 1)

        transition = (
            REPO_ROOT / "book" / "chapters" / "chapter_02" / "exercise_02.ipynb"
        ).read_text(encoding="utf-8")
        self.assertNotIn("KNeighborsRegressor", transition)
        for n in (1, 3):
            other = (
                REPO_ROOT / "book" / "chapters" / f"chapter_{n:02d}" / f"exercise_{n:02d}.ipynb"
            ).read_text(encoding="utf-8")
            self.assertNotIn("KNeighborsRegressor(n_neighbors=20)", other)

    def test_no_active_knn_abc_assets_remain(self):
        self.assertFalse(
            (REPO_ROOT / "book" / "_static" / "widgets" / "configs" / "knn_abc.json").exists()
        )
        self.assertFalse(
            (
                REPO_ROOT
                / "book"
                / "_static"
                / "widgets"
                / "data"
                / "abide_knn_abc_manifest.json"
            ).exists()
        )
        self.assertFalse(
            (REPO_ROOT / "interactive" / "src" / "components" / "knn-abc.ts").exists()
        )


if __name__ == "__main__":
    unittest.main()
