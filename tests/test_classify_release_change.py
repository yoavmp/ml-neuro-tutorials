"""Offline tests for scripts/classify_release_change.py (WP50).

Covers the fixture scenarios the WP50 spec names explicitly: a
markdown-only edit; a code-cell edit in one exercise; a changed
multiple-choice label inside a code cell; two exercises changing together
(both prose, and a prose+code mix); a shared helper/config change; an
unknown path; a missing published-base marker; and a prior failed push
followed by a fix (proving the union of changes since the last *successful*
deployment is what gets classified, not just the fix commit's own diff).

Two layers:

* `ClassifyPure*` exercises `classify()` directly with synthetic
  `ChangedPath` lists and a stubbed prose-checker -- no git, no filesystem,
  covers the path-classification/gate-decision logic in isolation.
* `ClassifyEndToEnd*` and `BaseResolution*` build a real, disposable git
  repository under a temp directory and drive the actual
  `classify_release()`/`resolve_base()`/`changed_paths()` entry points
  against real commits -- covers the git plumbing and the real notebook-JSON
  prose-diffing together, including the base-resolution edge cases.

Run:
    .venv/bin/python -m unittest discover -s tests -p 'test_classify_release_change.py'
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from classify_release_change import (  # noqa: E402
    GATE_EXERCISE,
    GATE_FULL,
    GATE_PROSE,
    GATE_SKIP,
    BaseResolution,
    ChangedPath,
    classify,
    classify_path,
    classify_release,
    notebooks_differ_beyond_prose,
    page_differs_beyond_prose,
    resolve_base,
)

TRUSTWORTHY_BASE = BaseResolution("0" * 40, True, "test fixture")


def _stub_prose_checker(verdicts: dict[int, bool]):
    def _checker(n, base_sha, head_ref, repo_root):
        ok = verdicts.get(n, False)
        return ok, "stub" if ok else "stub: escalated"

    return _checker


def _stub_page_checker(verdicts: dict[str, bool]):
    def _checker(name, base_sha, head_ref, repo_root):
        ok = verdicts.get(name, False)
        return ok, "stub" if ok else "stub: escalated"

    return _checker


class PathClassification(unittest.TestCase):
    def test_wp_docs(self):
        self.assertEqual(classify_path("WPs/reports/WP50_REPORT.md").kind, "wp_docs")

    def test_exercise_generator_script(self):
        c = classify_path("scripts/generate_exercise_03_notebook.py")
        self.assertEqual((c.kind, c.exercise), ("exercise", 3))

    def test_exercise_lite_template_and_portable_copy(self):
        self.assertEqual(classify_path("book/lite/files/exercise_05.ipynb").exercise, 5)
        self.assertEqual(classify_path("book/lite/files/exercise_05_portable.ipynb").exercise, 5)

    def test_exercise_download_requires_matching_chapter_and_exercise_number(self):
        self.assertEqual(classify_path("book/downloads/chapter_02/exercise_02_portable.ipynb").exercise, 2)
        # Mismatched chapter/exercise numbers should not be silently accepted as exercise-scoped
        # -- it falls through to the shared "book/downloads/" catch-all instead (full gate either way).
        mismatched = classify_path("book/downloads/chapter_02/exercise_03_portable.ipynb")
        self.assertNotEqual(mismatched.kind, "exercise")

    def test_exercise_browser_specs(self):
        self.assertEqual(classify_path("interactive/e2e-book/exercise-07-lite.spec.ts").exercise, 7)
        self.assertEqual(classify_path("interactive/e2e-book/chapter07.spec.ts").exercise, 7)

    def test_shared_manifest_and_workflow_and_data_export(self):
        self.assertEqual(classify_path("book/config/exercise_manifest.json").kind, "shared")
        self.assertEqual(classify_path(".github/workflows/deploy.yml").kind, "shared")
        self.assertEqual(classify_path("scripts/export_abide_lite_data.py").kind, "shared")
        self.assertEqual(classify_path("book/lite/files/data/abide_age_brain.csv").kind, "shared")
        self.assertEqual(classify_path("requirements.txt").kind, "shared")
        self.assertEqual(classify_path("interactive/playwright.book.config.ts").kind, "shared")

    def test_unrelated_shared_browser_spec_is_shared_not_exercise(self):
        # wp22's cross-chapter dark-mode spec touches every exercise at once -- never exercise-scoped.
        self.assertEqual(classify_path("interactive/e2e-book/wp22-cross-chapter-dark-mode.spec.ts").kind, "shared")

    def test_legacy_exercise_10_notebook_is_not_exercise_scoped(self):
        # book/chapters/chapter_10/exercise_10.ipynb is the preserved WP38/
        # WP38R legacy notebook, deliberately untouched and unpublished --
        # distinct from the real, published Exercise 10 ("Deep Learning",
        # WP58/WP59/WP69) at book/downloads/chapter_10/
        # exercise_10_deep_learning_portable.ipynb, which WP70's registry
        # *does* scope to exercise 10 (see test_exercise_10_own_paths_are_
        # exercise_scoped below). This legacy path must never be claimed by
        # either -- a change to it still forces the full gate.
        c = classify_path("book/chapters/chapter_10/exercise_10.ipynb")
        self.assertEqual(c.kind, "shared")

    def test_exercise_10_own_paths_are_exercise_scoped(self):
        # WP70: Exercise 10 ("Deep Learning") has no JupyterLite template by
        # design (PyTorch has no wheel for this course's pinned Pyodide
        # build), and its generator/reference/test files deviate from the
        # exercise_NN_* naming convention -- both handled via its
        # manifest "customPaths" override (see scripts/exercise_registry.py).
        for path in (
            "scripts/generate_exercise_10_deep_learning_notebook.py",
            "scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb",
            "tests/test_exercise_10_deep_learning_notebook.py",
            "book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb",
        ):
            self.assertEqual(classify_path(path).exercise, 10, path)

    def test_exercise_12_own_paths_are_exercise_scoped(self):
        # WP70: Exercise 12 is fully migrated/published (WP57) but was
        # never added to the old 0[1-9]-only pattern list -- any change to
        # its own files silently forced the full gate.
        for path in (
            "scripts/generate_exercise_12_notebook.py",
            "scripts/generate_exercise_12_transition_page.py",
            "scripts/reference_notebooks/exercise_12_reference.ipynb",
            "tests/test_exercise_12_lite_notebook.py",
            "tests/test_exercise_12_reference_execution.py",
            "tests/test_exercise_12_transition_page.py",
            "book/lite/files/exercise_12.ipynb",
            "book/lite/files/exercise_12_portable.ipynb",
            "book/downloads/chapter_12/exercise_12_portable.ipynb",
            "book/chapters/chapter_12/exercise_12.ipynb",
            "interactive/e2e-book/exercise-12-lite.spec.ts",
        ):
            self.assertEqual(classify_path(path).exercise, 12, path)

    def test_exercise_11_own_paths_are_exercise_scoped(self):
        # WP70's original gap (Exercise 11 never added to the old
        # 0[1-9]-only pattern list) still applies, under WP73's revised,
        # legacy/Colab-only file set (its own customPaths override --
        # no transition-page generator/test, no lite-served copies, no
        # exercise-11-lite.spec.ts any more).
        for path in (
            "scripts/generate_exercise_11_notebook.py",
            "scripts/reference_notebooks/exercise_11_reference.ipynb",
            "tests/test_exercise_11_notebook.py",
            "tests/test_exercise_11_reference_execution.py",
            "book/downloads/chapter_11/exercise_11_portable.ipynb",
        ):
            self.assertEqual(classify_path(path).exercise, 11, path)

    def test_exercise_09_extra_support_files_are_exercise_scoped(self):
        # Previously fell through to "shared script"/"shared Python test"
        # even before WP70 (the old 0[1-9] regexes never covered these
        # non-standard filenames either) -- fixed alongside the 10/11/12 gap.
        self.assertEqual(classify_path("scripts/compute_exercise_09_svr_benchmark.py").exercise, 9)
        self.assertEqual(classify_path("scripts/reference_notebooks/exercise_09_svr_benchmark.json").exercise, 9)
        self.assertEqual(classify_path("tests/test_exercise_09_svr_benchmark.py").exercise, 9)

    def test_exercise_07_explorer_cache_is_exercise_scoped(self):
        self.assertEqual(classify_path("scripts/generate_exercise_07_explorer_cache.py").exercise, 7)
        self.assertEqual(classify_path("tests/test_exercise_07_explorer_cache.py").exercise, 7)

    def test_exercise_03_and_04_v2_lite_templates_are_exercise_scoped(self):
        # WP60 moved Exercises 3/4's JupyterLite templates to a v2/
        # subdirectory; the pre-WP70 0[1-9] regex never matched that path,
        # so a change there always forced the full gate. Fixed via a
        # customPaths.liteNotebooks override on their manifest entries.
        self.assertEqual(classify_path("book/lite/files/v2/exercise_03.ipynb").exercise, 3)
        self.assertEqual(classify_path("book/lite/files/v2/exercise_04.ipynb").exercise, 4)
        self.assertEqual(classify_path("book/lite/files/exercise_03_portable.ipynb").exercise, 3)
        self.assertEqual(classify_path("book/lite/files/exercise_04_portable.ipynb").exercise, 4)

    def test_truly_unknown_path(self):
        self.assertEqual(classify_path("some/brand/new/surface.txt").kind, "unknown")

    def test_top_level_pages_are_page_kind(self):
        # WP56: Introduction, Contents, Resources, and References are
        # prose-fast-pathable top-level pages.
        for name in ("intro", "contents", "resources", "references"):
            c = classify_path(f"book/{name}.md")
            self.assertEqual(c.kind, "page")
            self.assertEqual(c.page, name)

    def test_removed_syllabus_page_is_not_special_cased(self):
        # WP56: Syllabus was removed and is deliberately not given a "page"
        # classification -- if its path ever reappears, it falls through to
        # "unknown" (conservative, full gate), not silently fast-pathed.
        self.assertEqual(classify_path("book/syllabus.md").kind, "unknown")


class NotebookProseDiff(unittest.TestCase):
    @staticmethod
    def _nb(cells, metadata=None):
        return {"cells": cells, "metadata": metadata or {"kernelspec": {}}, "nbformat": 4, "nbformat_minor": 5}

    @staticmethod
    def _md(text, cell_id="md1"):
        return {"cell_type": "markdown", "id": cell_id, "metadata": {}, "source": text}

    @staticmethod
    def _code(text, cell_id="code1"):
        return {"cell_type": "code", "id": cell_id, "metadata": {}, "outputs": [], "execution_count": None, "source": text}

    def test_markdown_only_wording_change_is_prose_only(self):
        old = self._nb([self._md("Hello"), self._code("x = 1")])
        new = self._nb([self._md("Hello, world"), self._code("x = 1")])
        self.assertIsNone(notebooks_differ_beyond_prose(old, new))

    def test_code_cell_source_change_escalates(self):
        old = self._nb([self._md("Hello"), self._code("x = 1")])
        new = self._nb([self._md("Hello"), self._code("x = 2")])
        self.assertIsNotNone(notebooks_differ_beyond_prose(old, new))

    def test_mc_label_change_inside_code_cell_escalates(self):
        old = self._nb([self._code('options = ["Option A: bias", "Option B: variance"]')])
        new = self._nb([self._code('options = ["Option A: bias", "Option C: noise"]')])
        self.assertIsNotNone(notebooks_differ_beyond_prose(old, new))

    def test_cell_count_change_escalates(self):
        old = self._nb([self._md("Hello")])
        new = self._nb([self._md("Hello"), self._md("New cell")])
        self.assertIsNotNone(notebooks_differ_beyond_prose(old, new))

    def test_notebook_metadata_change_escalates(self):
        old = self._nb([self._md("Hello")], metadata={"wp41": {"templateVersion": 1}})
        new = self._nb([self._md("Hello")], metadata={"wp41": {"templateVersion": 2}})
        self.assertIsNotNone(notebooks_differ_beyond_prose(old, new))

    def test_code_cell_output_change_escalates(self):
        old = self._nb([self._code("x = 1")])
        new_cells = [{**self._code("x = 1"), "outputs": [{"output_type": "stream", "text": "1\n"}]}]
        new = self._nb(new_cells)
        self.assertIsNotNone(notebooks_differ_beyond_prose(old, new))


class PageProseDiff(unittest.TestCase):
    """WP56: book/{intro,contents,resources,references}.md prose-only diff."""

    def test_wording_only_body_change_is_prose_only(self):
        old = "# Introduction\n\nThis course covers machine learning.\n"
        new = "# Introduction\n\nThis course covers machine learning methods.\n"
        self.assertIsNone(page_differs_beyond_prose(old, new))

    def test_wording_change_around_an_unchanged_link_is_prose_only(self):
        old = "# Resources\n\nSee [References](references.md) for citations.\n"
        new = "# Resources\n\nFor citable works, see [References](references.md).\n"
        self.assertIsNone(page_differs_beyond_prose(old, new))

    def test_heading_text_change_escalates(self):
        old = "# Introduction\n\nBody text.\n"
        new = "# Intro\n\nBody text.\n"
        self.assertIsNotNone(page_differs_beyond_prose(old, new))

    def test_added_heading_escalates(self):
        old = "# Contents\n\nBody text.\n"
        new = "# Contents\n\n## New section\n\nBody text.\n"
        self.assertIsNotNone(page_differs_beyond_prose(old, new))

    def test_markdown_link_destination_change_escalates(self):
        old = "# Resources\n\nSee [References](references.md).\n"
        new = "# Resources\n\nSee [References](references.html).\n"
        self.assertIsNotNone(page_differs_beyond_prose(old, new))

    def test_markdown_link_visible_text_change_is_prose_only(self):
        old = "# Resources\n\nSee [the References page](references.md).\n"
        new = "# Resources\n\nSee [References](references.md).\n"
        self.assertIsNone(page_differs_beyond_prose(old, new))

    def test_image_destination_change_escalates(self):
        old = "# Introduction\n\n![logo](logo.png)\n"
        new = "# Introduction\n\n![logo](logo2.png)\n"
        self.assertIsNotNone(page_differs_beyond_prose(old, new))

    def test_raw_html_href_change_escalates(self):
        old = '# Resources\n\nSee <a href="lite/files/data/a.csv">data</a>.\n'
        new = '# Resources\n\nSee <a href="lite/files/data/b.csv">data</a>.\n'
        self.assertIsNotNone(page_differs_beyond_prose(old, new))

    def test_fenced_directive_change_escalates(self):
        old = "# Contents\n\n```{tableofcontents}\n```\n"
        new = "# Contents\n\n```{tableofcontents}\nmaxdepth: 2\n```\n"
        self.assertIsNotNone(page_differs_beyond_prose(old, new))

    def test_fenced_code_block_change_escalates(self):
        old = "# Introduction\n\n```bash\npip install numpy\n```\n"
        new = "# Introduction\n\n```bash\npip install numpy pandas\n```\n"
        self.assertIsNotNone(page_differs_beyond_prose(old, new))

    def test_frontmatter_change_escalates(self):
        old = "---\ntitle: A\n---\n# Introduction\n\nBody.\n"
        new = "---\ntitle: B\n---\n# Introduction\n\nBody.\n"
        self.assertIsNotNone(page_differs_beyond_prose(old, new))


class ClassifyPureGateDecisions(unittest.TestCase):
    def test_wp_docs_only_skips(self):
        changed = [ChangedPath("M", "WPs/reports/WP50_REPORT.md")]
        result = classify(base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."))
        self.assertEqual(result.gate, GATE_SKIP)

    def test_prose_only_single_exercise(self):
        # exercise 5 (not 3/4): those two have a customPaths.liteNotebooks
        # override (WP70, the v2/ subdirectory) that would make this
        # arbitrary flat-path fixture not resolve to them anymore.
        changed = [ChangedPath("M", "book/lite/files/exercise_05.ipynb")]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            prose_checker=_stub_prose_checker({5: True}),
        )
        self.assertEqual(result.gate, GATE_PROSE)
        self.assertEqual(result.exercises, [5])

    def test_code_level_change_single_exercise(self):
        changed = [ChangedPath("M", "book/lite/files/exercise_05.ipynb")]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            prose_checker=_stub_prose_checker({5: False}),
        )
        self.assertEqual(result.gate, GATE_EXERCISE)
        self.assertEqual(result.exercises, [5])

    def test_two_exercises_both_prose_take_the_union_and_stay_prose(self):
        changed = [
            ChangedPath("M", "book/lite/files/exercise_01.ipynb"),
            ChangedPath("M", "book/lite/files/exercise_06.ipynb"),
        ]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            prose_checker=_stub_prose_checker({1: True, 6: True}),
        )
        self.assertEqual(result.gate, GATE_PROSE)
        self.assertEqual(result.exercises, [1, 6])

    def test_two_exercises_mixed_prose_and_code_escalate_to_exercise_gate(self):
        changed = [
            ChangedPath("M", "book/lite/files/exercise_01.ipynb"),
            ChangedPath("M", "book/lite/files/exercise_06.ipynb"),
        ]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            prose_checker=_stub_prose_checker({1: True, 6: False}),
        )
        self.assertEqual(result.gate, GATE_EXERCISE)
        self.assertEqual(result.exercises, [1, 6])

    def test_shared_config_change_forces_full_gate_even_alongside_exercise_change(self):
        changed = [
            ChangedPath("M", "book/lite/files/exercise_01.ipynb"),
            ChangedPath("M", "book/config/exercise_manifest.json"),
        ]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            prose_checker=_stub_prose_checker({1: True}),
        )
        self.assertEqual(result.gate, GATE_FULL)

    def test_unknown_path_forces_full_gate(self):
        changed = [ChangedPath("A", "some/brand/new/surface.txt")]
        result = classify(base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."))
        self.assertEqual(result.gate, GATE_FULL)

    def test_untrustworthy_base_forces_full_gate_regardless_of_changed_paths(self):
        changed = [ChangedPath("M", "book/lite/files/exercise_01.ipynb")]
        bad_base = BaseResolution(None, False, "missing marker")
        result = classify(base=bad_base, head_ref="HEAD", raw_changed=changed, repo_root=Path("."))
        self.assertEqual(result.gate, GATE_FULL)

    def test_prose_only_page_alone_takes_prose_gate(self):
        changed = [ChangedPath("M", "book/intro.md")]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            page_checker=_stub_page_checker({"intro": True}),
        )
        self.assertEqual(result.gate, GATE_PROSE)
        self.assertEqual(result.pages, ["intro"])

    def test_non_prose_page_alone_forces_full_gate(self):
        changed = [ChangedPath("M", "book/intro.md")]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            page_checker=_stub_page_checker({"intro": False}),
        )
        self.assertEqual(result.gate, GATE_FULL)

    def test_prose_page_and_prose_exercise_together_stay_prose(self):
        changed = [
            ChangedPath("M", "book/intro.md"),
            ChangedPath("M", "book/lite/files/exercise_01.ipynb"),
        ]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            prose_checker=_stub_prose_checker({1: True}),
            page_checker=_stub_page_checker({"intro": True}),
        )
        self.assertEqual(result.gate, GATE_PROSE)
        self.assertEqual(result.exercises, [1])
        self.assertEqual(result.pages, ["intro"])

    def test_non_prose_page_beats_prose_exercise_to_full_not_exercise_gate(self):
        # A page's own structural change is never merely "exercise"-scoped --
        # it always wins straight to the full gate, even alongside an
        # otherwise-prose-only exercise change.
        changed = [
            ChangedPath("M", "book/intro.md"),
            ChangedPath("M", "book/lite/files/exercise_01.ipynb"),
        ]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            prose_checker=_stub_prose_checker({1: True}),
            page_checker=_stub_page_checker({"intro": False}),
        )
        self.assertEqual(result.gate, GATE_FULL)

    def test_non_prose_exercise_with_prose_page_is_exercise_gate(self):
        changed = [
            ChangedPath("M", "book/intro.md"),
            ChangedPath("M", "book/lite/files/exercise_01.ipynb"),
        ]
        result = classify(
            base=TRUSTWORTHY_BASE,
            head_ref="HEAD",
            raw_changed=changed,
            repo_root=Path("."),
            prose_checker=_stub_prose_checker({1: False}),
            page_checker=_stub_page_checker({"intro": True}),
        )
        self.assertEqual(result.gate, GATE_EXERCISE)

    def test_rename_contributes_both_old_and_new_path(self):
        changed = [ChangedPath("R100", "scripts/generate_exercise_02_notebook_renamed.py", "scripts/generate_exercise_02_notebook.py")]
        result = classify(base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."))
        # The new path doesn't match the known generator-script pattern -> unknown -> full gate,
        # even though the old path alone would have been exercise-scoped. No path is dropped.
        self.assertEqual(result.gate, GATE_FULL)


class ClassifyWP70ExerciseRegistryGateDecisions(unittest.TestCase):
    """WP70: the manifest-driven registry replaces the old
    PUBLISHED_EXERCISE_NUMBERS = range(1, 10) hardcode -- these cover the
    scenarios WP70's own work order named explicitly."""

    def test_exercise_10_only_change_selects_narrow_exercise_10_gate(self):
        changed = [ChangedPath("M", "scripts/generate_exercise_10_deep_learning_notebook.py")]
        result = classify(
            base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."),
            prose_checker=_stub_prose_checker({10: False}),
        )
        self.assertEqual(result.gate, GATE_EXERCISE)
        self.assertEqual(result.exercises, [10])

    def test_exercise_11_only_change_selects_narrow_exercise_11_gate(self):
        changed = [ChangedPath("M", "book/downloads/chapter_11/exercise_11_portable.ipynb")]
        result = classify(
            base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."),
            prose_checker=_stub_prose_checker({11: False}),
        )
        self.assertEqual(result.gate, GATE_EXERCISE)
        self.assertEqual(result.exercises, [11])

    def test_exercise_12_only_change_selects_narrow_exercise_12_gate(self):
        changed = [ChangedPath("M", "tests/test_exercise_12_lite_notebook.py")]
        result = classify(
            base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."),
            prose_checker=_stub_prose_checker({12: False}),
        )
        self.assertEqual(result.gate, GATE_EXERCISE)
        self.assertEqual(result.exercises, [12])

    def test_exercises_1_through_9_retain_existing_narrow_gate_behavior(self):
        for n in range(1, 10):
            nn = f"{n:02d}"
            changed = [ChangedPath("M", f"scripts/generate_exercise_{nn}_notebook.py")]
            result = classify(
                base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."),
                prose_checker=_stub_prose_checker({n: False}),
            )
            self.assertEqual(result.gate, GATE_EXERCISE, n)
            self.assertEqual(result.exercises, [n], n)

    def test_changes_spanning_exercises_10_11_and_12_union_their_narrow_gates(self):
        changed = [
            ChangedPath("M", "scripts/generate_exercise_10_deep_learning_notebook.py"),
            ChangedPath("M", "book/downloads/chapter_11/exercise_11_portable.ipynb"),
            ChangedPath("M", "book/chapters/chapter_12/exercise_12.ipynb"),
        ]
        result = classify(
            base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."),
            prose_checker=_stub_prose_checker({10: True, 11: True, 12: True}),
        )
        self.assertEqual(result.gate, GATE_PROSE)
        self.assertEqual(result.exercises, [10, 11, 12])

    def test_shared_infrastructure_change_still_forces_full_gate(self):
        changed = [ChangedPath("M", "book/config/exercise_manifest.json")]
        result = classify(base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."))
        self.assertEqual(result.gate, GATE_FULL)

    def test_unknown_path_still_forces_full_gate(self):
        changed = [ChangedPath("M", "some/brand/new/surface.txt")]
        result = classify(base=TRUSTWORTHY_BASE, head_ref="HEAD", raw_changed=changed, repo_root=Path("."))
        self.assertEqual(result.gate, GATE_FULL)

    def test_exercise_registry_module_itself_is_shared_not_exercise_scoped(self):
        # A classifier-infrastructure change always needs the full gate --
        # never narrowed just because it happens to live under scripts/.
        self.assertEqual(classify_path("scripts/exercise_registry.py").kind, "shared")

    def test_a_future_registered_exercise_is_classified_correctly(self):
        # Proves the registry generalizes to a brand-new exercise number
        # with zero code changes -- only a manifest entry, exactly as
        # WPs/WP70_CI_EXERCISE_REGISTRY.md documents.
        import json
        import tempfile

        import exercise_registry

        manifest = exercise_registry.load_manifest()
        manifest["exercises"].append({
            "number": 13,
            "title": "Future Exercise",
            "migrationState": "migrated",
            "legacyStaticPagePath": "chapters/chapter_13/exercise_13.ipynb",
            "templateNotebookPath": "book/lite/files/exercise_13.ipynb",
            "browserWorkingCopyName": "exercise_13.ipynb",
            "liteUrl": "lite/notebooks/index.html?path=exercise_13.ipynb",
            "templateVersion": 1,
            "dataAssets": [],
            "extraPackages": [],
            "fallbackDownloadablePath": "downloads/chapter_13/exercise_13_portable.ipynb",
        })
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(manifest, fh)
            temp_manifest_path = Path(fh.name)
        try:
            e13 = exercise_registry.get_exercise(13, manifest_path=temp_manifest_path)
            self.assertTrue(e13.jupyterlite_supported)
            self.assertEqual(
                e13.generator_scripts,
                ("scripts/generate_exercise_13_notebook.py", "scripts/generate_exercise_13_transition_page.py"),
            )
            self.assertEqual(e13.reference_notebooks, ("scripts/reference_notebooks/exercise_13_reference.ipynb",))
            self.assertEqual(
                e13.test_files,
                (
                    "tests/test_exercise_13_lite_notebook.py",
                    "tests/test_exercise_13_reference_execution.py",
                    "tests/test_exercise_13_transition_page.py",
                ),
            )
            self.assertEqual(e13.lite_notebooks, ("book/lite/files/exercise_13.ipynb", "book/lite/files/exercise_13_portable.ipynb"))
            path_map = exercise_registry.path_to_exercise_map(manifest_path=temp_manifest_path)
            self.assertEqual(path_map.get("book/lite/files/exercise_13.ipynb"), 13)
        finally:
            temp_manifest_path.unlink()


class _TempGitRepo:
    """A minimal, disposable git repository for end-to-end classifier tests."""

    def __init__(self, tmp: Path):
        self.root = tmp
        self._git("init", "-q", "-b", "main")
        self._git("config", "user.email", "test@example.com")
        self._git("config", "user.name", "Test")

    def _git(self, *args: str) -> str:
        proc = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=True)
        return proc.stdout

    def write(self, relpath: str, content: str) -> None:
        path = self.root / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def commit_all(self, message: str) -> str:
        self._git("add", "-A")
        self._git("commit", "-q", "-m", message)
        return self._git("rev-parse", "HEAD").strip()

    def branch(self, name: str, at: str) -> None:
        self._git("branch", name, at)

    def set_branch_message(self, branch: str, message: str) -> None:
        # Make an empty commit on `branch` with the given message, used to simulate
        # peaceiris/actions-gh-pages's own "deploy: <sha>" marker commit.
        self._git("checkout", "-q", branch)
        self._git("commit", "-q", "--allow-empty", "-m", message)
        self._git("checkout", "-q", "main")


def _minimal_notebook_set(repo: _TempGitRepo, n: int, *, md_text: str, code_text: str) -> None:
    nn = f"{n:02d}"
    nb_text = json.dumps(
        {
            "cells": [
                {"cell_type": "markdown", "id": "md1", "metadata": {}, "source": md_text},
                {"cell_type": "code", "id": "code1", "metadata": {}, "outputs": [], "execution_count": None, "source": code_text},
            ],
            "metadata": {"wp41": {"exercise": n, "templateVersion": 1}},
            "nbformat": 4,
            "nbformat_minor": 5,
        }
    )
    for relpath in (
        f"book/lite/files/exercise_{nn}.ipynb",
        f"book/lite/files/exercise_{nn}_portable.ipynb",
        f"book/downloads/chapter_{nn}/exercise_{nn}_portable.ipynb",
        f"book/chapters/chapter_{nn}/exercise_{nn}.ipynb",
        f"scripts/reference_notebooks/exercise_{nn}_reference.ipynb",
    ):
        repo.write(relpath, nb_text)


class ClassifyEndToEndRealGit(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.repo = _TempGitRepo(Path(self._tmpdir.name))

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_markdown_only_edit_end_to_end_is_prose_gate(self):
        _minimal_notebook_set(self.repo, 1, md_text="Hello", code_text="x = 1")
        base_sha = self.repo.commit_all("base")
        _minimal_notebook_set(self.repo, 1, md_text="Hello, world", code_text="x = 1")
        head_sha = self.repo.commit_all("wording tweak")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_PROSE)
        self.assertEqual(result.exercises, [1])

    def test_code_cell_edit_end_to_end_is_exercise_gate(self):
        _minimal_notebook_set(self.repo, 1, md_text="Hello", code_text="x = 1")
        base_sha = self.repo.commit_all("base")
        _minimal_notebook_set(self.repo, 1, md_text="Hello", code_text="x = 2")
        head_sha = self.repo.commit_all("code change")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_EXERCISE)
        self.assertEqual(result.exercises, [1])

    def test_mc_label_change_inside_code_cell_end_to_end_is_exercise_gate(self):
        _minimal_notebook_set(self.repo, 2, md_text="Question", code_text='label = "Option A: bias"')
        base_sha = self.repo.commit_all("base")
        _minimal_notebook_set(self.repo, 2, md_text="Question", code_text='label = "Option B: variance"')
        head_sha = self.repo.commit_all("relabel the MC option")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_EXERCISE)

    def test_two_exercises_one_prose_one_code_end_to_end_unions_and_escalates(self):
        # exercise 6 (not 3/4): those two have a customPaths.liteNotebooks
        # override (WP70, the v2/ subdirectory) that _minimal_notebook_set's
        # flat-path fixture does not write to.
        _minimal_notebook_set(self.repo, 1, md_text="Hello", code_text="x = 1")
        _minimal_notebook_set(self.repo, 6, md_text="Hello", code_text="y = 1")
        base_sha = self.repo.commit_all("base")
        _minimal_notebook_set(self.repo, 1, md_text="Hello, world", code_text="x = 1")  # prose
        _minimal_notebook_set(self.repo, 6, md_text="Hello", code_text="y = 2")  # code
        head_sha = self.repo.commit_all("mixed change")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_EXERCISE)
        self.assertEqual(result.exercises, [1, 6])
        self.assertTrue(result.prose_detail[1][0])
        self.assertFalse(result.prose_detail[6][0])

    def test_shared_path_change_end_to_end_is_full_gate(self):
        _minimal_notebook_set(self.repo, 1, md_text="Hello", code_text="x = 1")
        self.repo.write("book/config/exercise_manifest.json", "{}")
        base_sha = self.repo.commit_all("base")
        self.repo.write("book/config/exercise_manifest.json", '{"schemaVersion": 1}')
        head_sha = self.repo.commit_all("manifest tweak")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_FULL)

    def test_unknown_path_end_to_end_is_full_gate(self):
        self.repo.write("README.md", "hello")
        base_sha = self.repo.commit_all("base")
        self.repo.write("README.md", "hello again")
        head_sha = self.repo.commit_all("readme tweak")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_FULL)

    def test_page_wording_only_edit_end_to_end_is_prose_gate(self):
        self.repo.write("book/intro.md", "# Introduction\n\nOriginal wording.\n")
        base_sha = self.repo.commit_all("base")
        self.repo.write("book/intro.md", "# Introduction\n\nRevised wording.\n")
        head_sha = self.repo.commit_all("wording tweak")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_PROSE)
        self.assertEqual(result.pages, ["intro"])
        self.assertTrue(result.page_detail["intro"][0])

    def test_page_heading_change_end_to_end_is_full_gate(self):
        self.repo.write("book/intro.md", "# Introduction\n\nBody.\n")
        base_sha = self.repo.commit_all("base")
        self.repo.write("book/intro.md", "# Intro\n\nBody.\n")
        head_sha = self.repo.commit_all("heading tweak")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_FULL)
        self.assertFalse(result.page_detail["intro"][0])

    def test_page_link_destination_change_end_to_end_is_full_gate(self):
        self.repo.write("book/resources.md", "# Resources\n\nSee [References](references.md).\n")
        self.repo.write("book/references.md", "# References\n\n1. A citation.\n")
        base_sha = self.repo.commit_all("base")
        self.repo.write("book/resources.md", "# Resources\n\nSee [References](references.html).\n")
        head_sha = self.repo.commit_all("link tweak")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_FULL)

    def test_page_added_end_to_end_is_full_gate(self):
        self.repo.write("book/intro.md", "# Introduction\n\nBody.\n")
        base_sha = self.repo.commit_all("base")
        self.repo.write("book/resources.md", "# Resources\n\nNew page.\n")
        head_sha = self.repo.commit_all("add a new page")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_FULL)

    def test_recognized_page_deleted_end_to_end_is_full_gate(self):
        # Deleting a recognized page (book/resources.md, book/references.md,
        # etc.) still classifies as "page" kind, so this exercises
        # page_is_prose_only()'s own existence-changed branch, not just the
        # generic "unknown path" blocker below.
        self.repo.write("book/resources.md", "# Resources\n\nSome content.\n")
        base_sha = self.repo.commit_all("base")
        (self.repo.root / "book" / "resources.md").unlink()
        head_sha = self.repo.commit_all("remove the resources page")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_FULL)
        self.assertFalse(result.page_detail["resources"][0])

    def test_unrecognized_removed_page_name_is_full_gate_via_unknown_path(self):
        # WP56: Syllabus was removed and is deliberately not given its own
        # "page" classification -- deleting it falls through to the
        # generic "unknown path" blocker, not the page-existence branch.
        self.repo.write("book/intro.md", "# Introduction\n\nBody.\n")
        self.repo.write("book/syllabus.md", "# Syllabus\n\nSome content.\n")
        base_sha = self.repo.commit_all("base")
        (self.repo.root / "book" / "syllabus.md").unlink()
        head_sha = self.repo.commit_all("remove the syllabus page")

        result = classify_release(self.repo.root, head_ref=head_sha, explicit_base=base_sha)
        self.assertEqual(result.gate, GATE_FULL)


class BaseResolutionRealGit(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.repo = _TempGitRepo(Path(self._tmpdir.name))

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_missing_gh_pages_marker_is_untrustworthy(self):
        self.repo.write("a.txt", "1")
        self.repo.commit_all("base")
        result = resolve_base(
            head_ref="HEAD", gh_pages_ref="refs/heads/gh-pages", explicit_base=None, repo_root=self.repo.root
        )
        self.assertFalse(result.trustworthy)
        self.assertIn("could not read", result.reason)

    def test_corrupt_gh_pages_marker_is_untrustworthy(self):
        self.repo.write("a.txt", "1")
        self.repo.commit_all("base")
        self.repo.branch("gh-pages", "HEAD")
        self.repo.set_branch_message("gh-pages", "not a deploy marker at all")
        result = resolve_base(
            head_ref="main", gh_pages_ref="gh-pages", explicit_base=None, repo_root=self.repo.root
        )
        self.assertFalse(result.trustworthy)
        self.assertIn("unrecognized publish marker", result.reason)

    def test_non_ancestor_marker_from_a_force_push_is_untrustworthy(self):
        self.repo.write("a.txt", "1")
        self.repo.commit_all("base")
        # An orphan commit, unrelated to main's history -- simulates a force-push/rewrite
        # where the previously-published SHA no longer descends into current history.
        self.repo._git("checkout", "-q", "--orphan", "orphaned")
        self.repo.write("a.txt", "orphaned content")
        orphan_sha = self.repo.commit_all("orphaned commit, not an ancestor of main")
        self.repo._git("checkout", "-q", "main")
        self.repo.branch("gh-pages", "HEAD")
        self.repo.set_branch_message("gh-pages", f"deploy: {orphan_sha}")

        result = resolve_base(head_ref="main", gh_pages_ref="gh-pages", explicit_base=None, repo_root=self.repo.root)
        self.assertFalse(result.trustworthy)
        self.assertIn("not an ancestor", result.reason)

    def test_valid_marker_is_trustworthy_and_is_an_ancestor(self):
        self.repo.write("a.txt", "1")
        base_sha = self.repo.commit_all("base")
        self.repo.branch("gh-pages", "HEAD")
        self.repo.set_branch_message("gh-pages", f"deploy: {base_sha}")
        self.repo.write("a.txt", "2")
        self.repo.commit_all("later commit")

        result = resolve_base(head_ref="main", gh_pages_ref="gh-pages", explicit_base=None, repo_root=self.repo.root)
        self.assertTrue(result.trustworthy)
        self.assertEqual(result.sha, base_sha)

    def test_prior_failed_push_then_a_fix_unions_both_changes_since_last_success(self):
        """A prior push's CI run failed (so gh-pages never advanced past the last success)
        but still added a shared-path file that was never published or reverted; a later
        push fixes the actual exercise content. The comparison base must stay the last
        *successful* publish, so the classifier still sees -- and escalates on -- the
        shared-path addition from the failed push, even though it is untouched by the fix
        commit itself. Comparing against the merely-previous push instead (the wrong base)
        would miss it entirely and wrongly fast-path the release."""
        _minimal_notebook_set(self.repo, 1, md_text="Hello", code_text="x = 1")
        success_sha = self.repo.commit_all("last successful publish source")
        self.repo.branch("gh-pages", "HEAD")
        self.repo.set_branch_message("gh-pages", f"deploy: {success_sha}")

        # This push's CI run is imagined to have failed -- gh-pages is never touched for it --
        # but it already added a shared-path file that is still sitting there, unpublished.
        self.repo.write("book/config/exercise_manifest.json", "{}")
        failed_sha = self.repo.commit_all("failed push: adds a shared-path file")

        # The fix only touches exercise 1's own wording; it never reverts the shared addition.
        _minimal_notebook_set(self.repo, 1, md_text="Hello, world", code_text="x = 1")
        fix_sha = self.repo.commit_all("fix: wording tweak")

        correct = classify_release(self.repo.root, head_ref=fix_sha, gh_pages_ref="gh-pages")
        self.assertEqual(correct.base.sha, success_sha)
        self.assertTrue(correct.base.trustworthy)
        changed = {p.path for p in correct.path_classes}
        self.assertIn("book/lite/files/exercise_01.ipynb", changed)
        self.assertIn("book/config/exercise_manifest.json", changed)
        self.assertEqual(
            correct.gate,
            GATE_FULL,
            "comparing against the last SUCCESSFUL publish must still catch the failed "
            "push's never-reverted shared-path change",
        )

        # Contrast: comparing against the merely-previous push (the wrong base) misses the
        # shared-path addition entirely, because it was already present and unchanged
        # between `failed_sha` and `fix_sha` -- it would wrongly fast-path as prose-only.
        wrong = classify_release(self.repo.root, head_ref=fix_sha, explicit_base=failed_sha)
        self.assertEqual(wrong.gate, GATE_PROSE)


if __name__ == "__main__":
    unittest.main()
