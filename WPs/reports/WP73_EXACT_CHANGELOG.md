# WP73 — Exact changelog

`scripts/generate_exercise_11_notebook.py` grew from 1,274 to ~1,790 lines
(`git diff --stat` across the 17 tracked files this WP touches:
+3,472/-952, plus 4 file deletions and 4 new files — see the full list at
the end). The two notebook files are derived mechanically from the
generator (`--write`, never hand-edited) and are not quoted cell-by-cell
here beyond representative excerpts, per WP66/WP68/WP69's own changelog
convention. This document quotes every logically distinct change.

## Deleted files

- `book/chapters/chapter_11/exercise_11.ipynb` — the WP61D JupyterLite
  transition page. Replaced by a static `book/chapters/chapter_11/exercise_11.md`
  (new file, below), same book URL, mirroring `chapter_10/placeholder.md`'s
  own pattern. Preserved in git history (every prior commit touching this
  path is unaffected).
- `book/lite/files/exercise_11.ipynb` and
  `book/lite/files/exercise_11_portable.ipynb` — the JupyterLite-served
  student copies. No longer built (Exercise 11 no longer runs in the
  browser). `book/lite/files/data/haxby_rsa_patterns.csv` and its
  `.manifest.json` are **not** deleted — `load_haxby_rsa_table()`'s public
  fallback URL still points at that path and is now the *only* path Colab
  or a bare download actually uses.
- `scripts/generate_exercise_11_transition_page.py` — produced the deleted
  `.ipynb` transition page above; Exercise 10's own equivalent page has no
  generator either (a short hand-maintained `.md` file), so this generator
  has no replacement, by design.
- `tests/test_exercise_11_lite_notebook.py`, `tests/test_exercise_11_mds_compat.py`,
  `tests/test_exercise_11_transition_page.py` — superseded by
  `tests/test_exercise_11_notebook.py` (new; structural/content checks,
  MDS-removal checks, JupyterLite-artifact checks) and
  `tests/test_book_structure.py`'s own new
  `test_exercise_11_is_published_as_a_colab_local_download_page` (the
  transition-page test's replacement, mirroring Exercise 10's own
  book-structure test rather than a dedicated file, exactly as Exercise 10
  has no dedicated transition-page test file either).
- `interactive/e2e-book/exercise-11-lite.spec.ts` — real-browser coverage
  of the now-removed in-browser JupyterLite kernel path (MDS cells, the
  old widgets). `interactive/e2e-book/launch-buttons.spec.ts`'s own
  Chapter 11 case (updated, not deleted) now covers the new static page.

## New files

- `WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md` — this WP's
  spec, including the full Gate A dataset audit.
- `book/chapters/chapter_11/exercise_11.md` — the new static Colab/
  local-only book page (13 lines, mirrors `chapter_10/placeholder.md`
  exactly in structure).
- `tests/test_exercise_11_notebook.py` — offline structural/content tests
  (24 tests): notebook validity, no stray JupyterLite artifacts, MDS fully
  removed, every blank/check/question present and correctly shaped, no
  leaked solution text (including the one real bug this test caught — see
  below), student/reference byte-for-byte sync outside tagged blanks, the
  generator is its own source of truth, and the new book page's content.
- `tests/test_exercise_11_reference_execution.py` — **replaces** the prior
  file of the same name (old MDS-era `exec()` harness) with a new one: a
  real `nilearn` stimulus download, a real pretrained ResNet-18 forward
  pass over all 663 images, real RSA against the existing neural RDM, and
  numerical-agreement/timing assertions. Skips cleanly (not failing CI)
  when torch/torchvision/nilearn are not importable, exactly mirroring
  `tests/test_exercise_10_deep_learning_scenarios.py`'s own established
  pattern.

## `scripts/generate_exercise_11_notebook.py`

### Module docstring

Rewritten to describe the CNN/embeddings redesign, the Colab migration,
and a condensed Gate A summary (full audit lives in the WP doc, not
repeated verbatim here per the authoring standard against leaking internal
process into files other than the WP doc/report themselves — this is the
generator's own maintainer-facing docstring, not student-facing text).
`TEMPLATE_VERSION = 1` -> `2`. `KERNELSPEC`'s `"wp61"` metadata object
gained `"runtime": "colab-or-local-only"` (same field Exercise 10's
`KERNELSPEC` already carries).

### Output paths

**Before:**
```python
LITE_TEMPLATE_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_11.ipynb"
PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_11" / "exercise_11_portable.ipynb"
LITE_FILES_PORTABLE_COPY_PATH = REPO_ROOT / "book" / "lite" / "files" / "exercise_11_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_11_reference.ipynb"
```

**After:**
```python
PORTABLE_PATH = REPO_ROOT / "book" / "downloads" / "chapter_11" / "exercise_11_portable.ipynb"
REFERENCE_PATH = REPO_ROOT / "scripts" / "reference_notebooks" / "exercise_11_reference.ipynb"
```

`main()`'s `--write`/`--check` loops no longer iterate three student
output paths, only `PORTABLE_PATH` (mirrors
`generate_exercise_10_deep_learning_notebook.py`'s own `main()` shape
exactly).

### New module-level constant

```python
STIMULUS_DIRNAMES = {
    "bottle": "bottles", "cat": "cats", "chair": "chairs", "face": "faces",
    "house": "houses", "scissors": "scissors", "shoe": "shoes",
}
```
(Gate A finding: nilearn's stimulus directories are plurally named; this
course's existing neural condition labels are singular.)

### Hidden setup cell (`SETUP_SOURCE_TEMPLATE`)

Removed entirely:
- `import sys`, `import inspect` (no longer needed).
- The `if sys.platform == "emscripten": ... await micropip.install(["ipywidgets"])` branch — JupyterLite-only; Colab/local Jupyter already have ipywidgets.
- `from sklearn.manifold import MDS` and the whole `make_mds()` function
  (WP72's cross-scikit-learn-version compatibility shim — moot once MDS
  itself is gone).

Added:
- A Colab widget-manager enabler:
  ```python
  try:
      from google.colab import output as _colab_output
      _colab_output.enable_custom_widget_manager()
  except ImportError:
      pass
  ```
- `STIMULUS_DIRNAMES` (templated in via a new `_stimulus_dirnames_literal()`
  helper, same pattern as `_category_list_literal()`).
- `add_cell_borders(ax, n)` — thin black grid lines between every RDM
  heatmap cell, shared by every RDM figure in the notebook (previously the
  Section-1 per-category heatmap had its own private one-off
  `axhline`-only loop; the Section-2 RDM heatmap had none at all).
- `correlation_distance_rdm(patterns)` — the `1 - r` pairwise-distance
  function, shared by the neural RDM's own worked logic (the student's own
  `neural_rdm` blank still writes its own loop, unchanged, since that is
  the lesson), the CNN RDM, and every one of the four per-layer CNN RDMs in
  Section 5.5 (previously this logic was only inline, once, in the
  Section-5 "correlation vs. Euclidean" widget as `_corr_distance_rdm`).
- Five new question entries in `_QUESTIONS`:
  `q-cnn-why-before-fc`, `q-compare-different-features`,
  `q-cnn-vs-hypotheses` (new, Section 5's three questions).
  (`q-mds-distortion` removed — see below.)

Removed from `_QUESTIONS`:
- `q-mds-distortion` (the whole 2-D-embedding question).

### Section 1 (`_section_1_load`)

Unchanged through the existing heatmap/question; appended:
- A new 🟦 RUN FIRST cell (`wp61-112-stimuli-load`) calling
  `nilearn.datasets.fetch_haxby(subjects=[], fetch_stimuli=True)` and
  defining `collect_stimulus_images()` / `IMAGE_PATHS` / `IMAGE_CATEGORIES`
  (used again in Section 5).
- A new 🟫 ILLUSTRATE cell (`wp61-114-grid`) — the 2x4 representative-image
  grid (deterministic: first alphabetically sorted file per category).

### Section 2 (`_section_2_rdm`)

Unchanged except the heatmap cell (`wp61-208-plot`), which now calls
`add_cell_borders(ax, len(CATEGORIES))` after `ax.imshow(...)`.

### Section 3 — removed entirely

`_section_3_mds()` (the whole "2-D Embedding of the RDM" section: its
header, intro, the `make_mds()`-calling plot cell, the reflection question,
and the `q-mds-distortion` check) is deleted outright, not renamed.

### Section 3 (renumbered from Section 4; `_section_3_model_comparison`,
was `_section_4_model_comparison`)

Content unchanged (face example, animacy blank/check, grouping widget);
header text `## 4. ...` -> `## 3. ...`; both RDM-heatmap-producing cells
(`wp61-403-face-example`'s and `wp61-408-widget`'s) gained
`add_cell_borders(...)` calls. Function renamed to match its new section
number (cell ids unchanged, per this generator's established
cross-WP id-stability convention).

### Section 4 (renumbered from Section 5; `_section_4_interpret`, was
`_section_5_interpret`)

Header `## 5. ...` -> `## 4. ...`. Summary bullet list's p-value paragraph
gained one clause noting the same reasoning applies to Section 5's
correlations too. The "correlation vs. Euclidean distance" widget
(`wp61-506-widget`) is substantially rewritten:

**Before (shape):** a dropdown toggling between one RDM-heatmap + one
2-D-MDS-embedding-scatter pair, both recomputed from a precomputed
`_DISTANCE_EMBEDDINGS` dict built with `make_mds().fit_transform(...)`.

**After (shape):** two RDMs always shown side by side (not toggled),
each with its own independent color scale and colorbar and
`add_cell_borders(...)`; two category dropdowns (`_cat_dd_a`/`_cat_dd_b`)
highlight the selected cell (red rectangle, both `(i,j)` and `(j,i)`) in
both heatmaps, print both numeric distances, and plot the two categories'
`CATEGORY_PATTERNS` rows beneath as two labeled line plots. No MDS, no
scatter plot, anywhere.

The old final "Closing notes" markdown cell (`wp61-507-closing`) is moved
(not duplicated) to the very end of the notebook, after the new Section 5,
with one added bullet about CNN-layer correlations being descriptive
evidence too.

### Section 5 — entirely new (`_section_5_embeddings`)

~470 new lines across 5.1–5.7, summarized in the WP spec's "Notebook
structure" section and verified against real measured numbers in
`WPs/reports/WP73_REPORT.md`. Highlights not already covered above:

- 5.2's extraction blank (`wp61-611-extract-blank`) originally supplied a
  hint comment that spelled out the exact three solution lines verbatim —
  caught by this WP's own new
  `tests/test_exercise_11_notebook.py::StudentBlanksAndChecks::test_blanks_contain_no_executable_solution_even_commented`
  test, and fixed to a paraphrased hint instead (see "Bugs caught and
  fixed" below).
- The same cell's final line was `embeddings = np.concatenate(all_batches, axis=0)`,
  unguarded — raises `ValueError` if a student leaves the blank
  unfilled (`all_batches == []`). Fixed to
  `np.concatenate(all_batches, axis=0) if all_batches else np.zeros((len(IMAGE_PATHS), 512))`,
  matching this notebook's established "an incomplete activity degrades
  gracefully, never crashes" convention everywhere else. Caught by a real
  `exec()` run of the unfilled student notebook (see
  `WPs/reports/WP73_REPORT.md`), not by a unit test.
- 5.5's layer-comparison widget originally built its 3-panel figure with
  `plt.tight_layout()` over a mixed `gridspec_kw={"width_ratios": ...}` +
  shared-colorbar layout, which emitted a
  `UserWarning: ... Axes that are not compatible with tight_layout`
  and visibly overlapped the colorbar with the middle panel's tick labels.
  Fixed: `constrained_layout=True` on `plt.subplots(...)`, `fig.colorbar(im,
  ax=[axes[0], axes[1]], ...)` explicit axes list, `plt.tight_layout()`
  call removed. Caught visually from a real rendered screenshot (see the
  report).

## Manifest and book wiring

### `book/config/exercise_manifest.json`

Exercise 11's entry: `"migrationState": "migrated"` -> `"legacy"`;
`"legacyStaticPagePath"`: `"chapters/chapter_11/exercise_11.ipynb"` ->
`"chapters/chapter_11/exercise_11.md"`; `templateNotebookPath`,
`browserWorkingCopyName`, `liteUrl`, `templateVersion` all `null`'d;
`dataAssets` unchanged (the CSV/manifest.json stay in use); new
`customPaths` block (mirrors Exercise 10's own override shape):
```json
"customPaths": {
  "generatorScripts": ["scripts/generate_exercise_11_notebook.py"],
  "referenceNotebooks": ["scripts/reference_notebooks/exercise_11_reference.ipynb"],
  "testFiles": ["tests/test_exercise_11_notebook.py", "tests/test_exercise_11_reference_execution.py"],
  "portableNotebooks": ["book/downloads/chapter_11/exercise_11_portable.ipynb"],
  "transitionPages": [],
  "expensiveTestFiles": ["tests/test_exercise_11_reference_execution.py"],
  "expensiveGeneratorScripts": []
}
```
Top-level `$comment` gained one clause describing this change.

### `book/_toc.yml`, `book/_config.yml`

Comment-only updates (the `file:` entries themselves are unchanged) —
describe Exercise 11's new Colab/local-only status instead of its old
JupyterLite-migrated one.

### `book/_static/launch-buttons.js`

Header comment and the `PAGE_TO_PORTABLE` inline comment updated: Exercise
11 moves from "deliberately omitted because it's a migrated exercise's own
transition page" to "deliberately omitted because it's a Colab/local-only
download page with its own inline download+Colab link" — the same
category Exercise 10 was already in. `scripts/generate_exercise_11_transition_page.py`
removed from the generator-script cross-reference list (file deleted).
`PAGE_TO_PORTABLE` itself was already `{}` (empty) before this WP and
still is — no functional map change, comment-only.

### `interactive/e2e-book/launch-buttons.spec.ts`

Header comment updated (same history-narration fix as `_toc.yml`/
`_config.yml` above). The "Chapter 11" test renamed and rewritten:

**Before:**
```ts
test("Chapter 11 (migrated to JupyterLite) gets no top-bar Colab button", async ({ page }) => {
  await page.goto("/ml-neuro-tutorials/chapters/chapter_11/exercise_11.html");
  await expect(page.locator('[data-testid="colab-launch-button"]')).toHaveCount(0);
});
```

**After:**
```ts
test("Chapter 11 (Colab/local-only download page) gets no top-bar Colab button", async ({ page }) => {
  await page.goto("/ml-neuro-tutorials/chapters/chapter_11/exercise_11.html");
  await expect(page.locator('[data-testid="colab-launch-button"]')).toHaveCount(0);
});
```
(Same URL — jupyter-book resolves the `.md` file to the same built path
the old `.ipynb` transition page used.)

## `book/intro.md`, `book/resources.md`, `book/references.md`

- `intro.md`: "PyTorch for Exercise 10 (optional)" ->
  "PyTorch for Exercises 10 and 11 (optional)"; added `torchvision`/`nilearn`
  mention; example install command gained `torchvision`.
- `resources.md`: Haxby bullet extended to mention the stimulus images
  themselves (same dataset/license); added ImageNet, torchvision, and
  nilearn documentation links; PyTorch bullet now mentions both Exercises
  10 and 11.
- `references.md`: added entries 6 (Kriegeskorte, Mur & Bandettini 2008,
  RSA) and 7 (He, Zhang, Ren & Sun 2016, ResNet); entry 5 (Haxby et al.
  2001) extended to mention the stimulus images.

## Test file changes (beyond the new/deleted files above)

- `tests/test_book_structure.py`: `test_exercises_one_through_nine_eleven_and_twelve_are_published_in_order`'s
  per-exercise `.ipynb`-on-disk existence loop no longer includes 11 (it's
  `.md` now); `test_exercise_11_is_published_as_an_active_jupyterlite_notebook`
  replaced with `test_exercise_11_is_published_as_a_colab_local_download_page`
  (mirrors `test_exercise_10_is_published_as_a_colab_local_download_page`'s
  own assertions against the new `.md` file).
- `tests/test_exercise_manifest.py`: `test_only_exercises_1_through_9_11_and_12_are_migrated`
  renamed to `test_only_exercises_1_through_9_and_12_are_migrated`;
  expected `migrated` list drops `11`.
- `tests/test_exercise_registry.py`: `test_jupyterlite_numbers_excludes_only_exercise_10`
  renamed to `test_jupyterlite_numbers_excludes_exercises_10_and_11`;
  `test_available_specs_are_existence_checked_against_real_tree` no longer
  expects an `exercise-11-lite` spec name; new
  `test_exercise_11_has_no_jupyterlite_or_lite_notebooks`.
- `tests/test_run_selected_checks.py`: `PretestCommandsExercise11And12`
  split into `PretestCommandsExercise11` (new shape: no transition-page
  generator/test, `test_exercise_11_notebook.py` instead of
  `test_exercise_11_lite_notebook.py`) and `PretestCommandsExercise12`
  (unchanged assertions, just no longer sharing a loop with 11).
  `PostbuildCommandsSpecSelection.test_exercise_11_contributes_only_its_lite_spec_not_a_nonexistent_page_spec`
  replaced with `test_exercise_11_contributes_no_playwright_spec` (Exercise
  11 now contributes zero spec names, so `postbuild_commands([11], ...)`
  emits no playwright command at all); `test_union_across_10_11_12` updated
  to no longer expect `"exercise-11-lite"` in the union.
- `tests/test_classify_release_change.py`: `test_exercise_11_and_12_own_paths_are_exercise_scoped`
  split into `test_exercise_12_own_paths_are_exercise_scoped` (unchanged
  assertions) and `test_exercise_11_own_paths_are_exercise_scoped` (new
  path list, matching the `customPaths` override); the two `classify()`
  integration tests that changed `book/lite/files/exercise_11.ipynb`
  (a now-deleted, no-longer-exercise-11-owned path) now change
  `book/downloads/chapter_11/exercise_11_portable.ipynb` instead.

## Bugs caught and fixed during this WP's own verification

1. **Leaked near-complete solution in a hint comment** — Section 5.2's
   extraction blank's starter-code hint spelled out the three real
   solution lines almost verbatim in a comment. Caught by
   `tests/test_exercise_11_notebook.py`'s own new leaked-solution check;
   fixed to a paraphrased hint (quoted above).
2. **Unguarded `np.concatenate([])` crash on an unfilled blank** — the
   same cell's final line raised `ValueError` if left unfilled. Caught by
   running the real, unfilled student notebook end to end (not a unit
   test — see `WPs/reports/WP73_REPORT.md`); fixed with a graceful
   zero-array fallback.
3. **Colorbar/tick-label overlap in the layer-comparison widget** — a
   `tight_layout()` + mixed-width-ratio + shared-colorbar combination
   visibly overlapped the middle panel's category labels. Caught from a
   real rendered screenshot; fixed with `constrained_layout=True` and an
   explicit colorbar-axes list.

## Full file list (`git status --short`, this WP's own changes only)

```
 M book/_config.yml
 M book/_static/launch-buttons.js
 M book/_toc.yml
D  book/chapters/chapter_11/exercise_11.ipynb
?? book/chapters/chapter_11/exercise_11.md
 M book/config/exercise_manifest.json
 M book/downloads/chapter_11/exercise_11_portable.ipynb
 M book/intro.md
D  book/lite/files/exercise_11.ipynb
D  book/lite/files/exercise_11_portable.ipynb
 M book/references.md
 M book/resources.md
D  interactive/e2e-book/exercise-11-lite.spec.ts
 M interactive/e2e-book/launch-buttons.spec.ts
 M scripts/generate_exercise_11_notebook.py
D  scripts/generate_exercise_11_transition_page.py
 M scripts/reference_notebooks/exercise_11_reference.ipynb
 M tests/test_book_structure.py
 M tests/test_classify_release_change.py
D  tests/test_exercise_11_lite_notebook.py
D  tests/test_exercise_11_mds_compat.py
?? tests/test_exercise_11_notebook.py
 M tests/test_exercise_11_reference_execution.py
D  tests/test_exercise_11_transition_page.py
 M tests/test_exercise_manifest.py
 M tests/test_exercise_registry.py
 M tests/test_run_selected_checks.py
?? WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md
```

## Follow-up round — Section 5.6 fairness fix and layer-widget robustness

Requested after author review. Only `scripts/generate_exercise_11_notebook.py`
changed (regenerated into both notebooks); no other file in the list
above was touched this round.

### New shared helper (hidden setup cell)

Added, right before `correlation_distance_rdm`:
```python
def rdm_is_ready(rdm, n):
    """True if `rdm` looks like a completed n x n RDM -- present, right
    shape, finite, and not a degenerate constant matrix (e.g. still all
    zeros because its blank has not been filled in yet; a constant matrix
    has zero variance, so any correlation against it is NaN). Used before
    computing RSA against `neural_rdm` so an incomplete Section 2 produces
    a friendly message instead of a silent NaN."""
    return (
        rdm is not None
        and getattr(rdm, "shape", None) == (n, n)
        and np.all(np.isfinite(rdm))
        and not np.allclose(rdm, rdm.flat[0])
    )
```

### `wp61-627-layer-extract` (layer1-4 extraction, precomputed once)

**Before:**
```python
_layer_rdms = {name: correlation_distance_rdm(ce) for name, ce in _layer_category_embeddings.items()}
_layer_match_r = {
    name: np.corrcoef(upper_triangle(neural_rdm), upper_triangle(rdm))[0, 1]
    for name, rdm in _layer_rdms.items()
}
print("RSA correlation with the neural RDM, by layer:")
for name, r in _layer_match_r.items():
    print(f"  {name} (dim={_LAYER_DIMS[name]}): r = {r:.3f}")
```

**After:**
```python
_layer_rdms = {name: correlation_distance_rdm(ce) for name, ce in _layer_category_embeddings.items()}

# Computed once here, alongside _layer_rdms above, so the widget below
# never has to decide whether neural_rdm is ready at render time.
_NEURAL_RDM_READY = "neural_rdm" in globals() and rdm_is_ready(neural_rdm, len(CATEGORIES))

if _NEURAL_RDM_READY:
    _layer_match_r = {
        name: np.corrcoef(upper_triangle(neural_rdm), upper_triangle(rdm))[0, 1]
        for name, rdm in _layer_rdms.items()
    }
    print("RSA correlation with the neural RDM, by layer:")
    for name, r in _layer_match_r.items():
        print(f"  {name} (dim={_LAYER_DIMS[name]}): r = {r:.3f}")
else:
    _layer_match_r = {name: float("nan") for name in _LAYER_DIMS}
    print("Neural RDM not ready yet: complete Section 2's neural_rdm task, then rerun this cell to see real RSA correlations here.")
```

### `wp61-628-layer-widget` (`_layer_render`)

**Before:**
```python
def _layer_render(_change=None):
    name = _layer_dd.value
    rdm = _layer_rdms[name]
    r = _layer_match_r[name]

    with _layer_output:
        _layer_output.clear_output(wait=True)
        shared_vmin = min(neural_rdm.min(), rdm.min())
        ...
```

**After:**
```python
def _layer_render(_change=None):
    name = _layer_dd.value
    rdm = _layer_rdms[name]

    with _layer_output:
        _layer_output.clear_output(wait=True)
        if not _NEURAL_RDM_READY:
            print("Neural RDM not ready yet: complete Section 2's neural_rdm task first, then rerun the cell above and this one to compare it against the CNN's layers.")
            return
        r = _layer_match_r[name]
        shared_vmin = min(neural_rdm.min(), rdm.min())
        ...
```
(Previously this function referenced `neural_rdm` unconditionally, which
would raise `NameError` rather than just producing `nan` if `neural_rdm`
did not exist in the namespace at all, not only when it existed but was
invalid.)

### Section 5.6 (`wp61-630-header` through `wp61-631-final-comparison`)

Added one new markdown cell, `wp61-630a-fairness-note`, between the
header and the code cell, explaining the mismatched-pair-count problem
and the fix in plain language.

**Before (`wp61-631-final-comparison`):**
```python
if all(name in globals() for name in ("face_match_r", "animacy_match_r", "cnn_match_r")):
    _final_labels = ["Face vs. other\n(hypothesis)", "Animate vs.\ninanimate (hypothesis)", "ResNet-18\nfinal embedding"]
    _final_values = [face_match_r, animacy_match_r, cnn_match_r]

    print(f"{'Representation':<28} {'RSA correlation with neural RDM':>32}")
    for label, value in zip(["Face vs. other", "Animate vs. inanimate", "ResNet-18 final embedding"], _final_values):
        print(f"{label:<28} {value:>32.3f}")

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(_final_labels, _final_values, color=["tab:blue", "tab:green", "tab:red"])
    ax.set_ylim(-1, 1)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("correlation with neural RDM")
    ax.set_title("Which representation best matches the brain?")
    plt.tight_layout()
    plt.show()
else:
    print("Not complete yet: finish Section 3's hypotheses and Section 5.4's RSA task first.")
```

**After:**
```python
if (
    all(name in globals() for name in ("neural_rdm", "cnn_rdm", "face_hypothesis_rdm", "animacy_hypothesis_rdm"))
    and rdm_is_ready(neural_rdm, len(CATEGORIES))
    and rdm_is_ready(cnn_rdm, len(CATEGORIES))
):
    _FINAL_CATEGORIES = [c for c in CATEGORIES if c != "scrambledpix"]
    _FINAL_POSITIONS = [CATEGORIES.index(c) for c in _FINAL_CATEGORIES]

    # Every RDM below is restricted to the same 7 categories, in the same
    # order -- excluding scrambledpix from both axes of every matrix, so
    # all three correlations come from the same 21 category pairs.
    neural_rdm_7cat = neural_rdm[np.ix_(_FINAL_POSITIONS, _FINAL_POSITIONS)]
    cnn_rdm_7cat = cnn_rdm[np.ix_(_FINAL_POSITIONS, _FINAL_POSITIONS)]
    face_hypothesis_rdm_7cat = face_hypothesis_rdm[np.ix_(_FINAL_POSITIONS, _FINAL_POSITIONS)]
    # animacy_hypothesis_rdm (Section 3) is already defined over exactly
    # these 7 categories, in this same order.

    face_match_r_7cat = np.corrcoef(upper_triangle(neural_rdm_7cat), upper_triangle(face_hypothesis_rdm_7cat))[0, 1]
    animacy_match_r_7cat = np.corrcoef(upper_triangle(neural_rdm_7cat), upper_triangle(animacy_hypothesis_rdm))[0, 1]
    cnn_match_r_7cat = np.corrcoef(upper_triangle(neural_rdm_7cat), upper_triangle(cnn_rdm_7cat))[0, 1]

    _final_labels = [...]  # unchanged labels
    _final_values = [face_match_r_7cat, animacy_match_r_7cat, cnn_match_r_7cat]

    print("All three compared over the same 7 categories, 21 category pairs:")
    print(f"{'Representation':<28} {'RSA correlation with neural RDM':>32}")
    for label, value in zip([...], _final_values):
        print(f"{label:<28} {value:>32.3f}")

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(_final_labels, _final_values, color=["tab:blue", "tab:green", "tab:red"])
    ax.set_ylim(-1, 1)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylabel("correlation with neural RDM")
    ax.set_title("Which representation best matches the brain?\n(7 categories, 21 pairs, for all three)")
    plt.tight_layout()
    plt.show()
else:
    print("Not complete yet: finish Section 2's neural_rdm, Section 3's hypotheses, and Section 5.3/5.4's CNN RDM/RSA tasks first.")
```

New variables introduced, scoped to this cell only, never overwriting the
originals: `face_match_r_7cat`, `animacy_match_r_7cat`, `cnn_match_r_7cat`,
`neural_rdm_7cat`, `cnn_rdm_7cat`, `face_hypothesis_rdm_7cat`,
`_FINAL_CATEGORIES`, `_FINAL_POSITIONS`. `face_match_r`, `animacy_match_r`,
and `cnn_match_r` themselves are untouched, exactly as Sections 3/5.4 left
them.

### Regenerated outputs

`book/downloads/chapter_11/exercise_11_portable.ipynb` and
`scripts/reference_notebooks/exercise_11_reference.ipynb` -- both via
`scripts/generate_exercise_11_notebook.py --write --student --reference`,
never hand-edited. Also copied to
`~/Desktop/wp73_exercise_11_review/exercise_11_student.ipynb` and
`.../exercise_11_teacher_reference.ipynb` (outside the repository, not
tracked by git) and `~/Desktop/wp73_exercise_11_review/screenshots/07_final_comparison.png`
(replaced; the other six screenshots are unaffected and were not
recaptured).

## Final round — Section 5.5 "Include scrambled images" checkbox, and deploy

Only `scripts/generate_exercise_11_notebook.py` changed again (regenerated
into both notebooks); this round also commits and deploys the whole WP73
branch of work (see the report's "Deployment" section for commit hashes
and CI results).

### `wp61-626-layer-intro` (markdown)

Added one sentence describing the new checkbox and that it recomputes
instantly from the already-extracted embeddings.

### `wp61-627-layer-extract`

**Before:** built one 8-category `_layer_rdms`/`_layer_match_r` pair only.

**After:** builds both an "included" (8-category, renamed
`_layer_rdms_included`/`_layer_match_r_included`) and an "excluded"
(7-category, `_layer_rdms_excluded`/`_layer_match_r_excluded`, built from
`_CATEGORIES_EXCLUDED = [c for c in CATEGORIES if c != "scrambledpix"]`)
variant, both from the same already-computed `_layer_embeddings` (no new
CNN forward pass). `_layer_rdms`/`_layer_match_r` are kept as aliases to
the "included" dicts, so nothing outside this cell needed to change name.
Also computes `_neural_rdm_excluded` (the 7x7 subset of `neural_rdm`) and
a single fixed `_LAYER_GLOBAL_VMIN`/`_LAYER_GLOBAL_VMAX` across every RDM
either setting can ever show (both neural-RDM variants and all eight
per-layer RDMs), so the widget's color scale never changes with the
checkbox or the layer dropdown. The printed summary now reports both
included and excluded `r` per layer.

### `wp61-628-layer-widget` (`_layer_render`)

Added `_include_scrambled_cb = widgets.Checkbox(value=True, description="Include scrambled images", indent=False)`,
observed the same way as `_layer_dd`. `_layer_render` now branches on
`_include_scrambled_cb.value` to pick `(categories, neural_m, rdm,
match_r)` from the included or excluded precomputed dicts, uses
`_LAYER_GLOBAL_VMIN`/`_LAYER_GLOBAL_VMAX` (previously a per-render
`shared_vmin`/`shared_vmax` computed from just the two RDMs being shown --
now fixed), sizes/labels both RDM axes from `len(categories)`/`categories`
instead of the hardcoded `CATEGORIES`, and the bar chart draws from
whichever `match_r` dict is active (still fixed `ax.set_ylim(0, 1)`,
unchanged). The printed status line now reports "included"/"excluded"
plus the live category and unique-pair counts (8/28 or 7/21).
`display(widgets.VBox([controls_row(_layer_dd, _include_scrambled_cb), ...]))`
-- the checkbox sits next to the layer dropdown in the same controls row.

### New reflection cell

Added `wp61-629a-reflection` (markdown, right after the existing
`wp61-629-layer-prompts` exploration bullets):
```markdown
> **Does excluding scrambled images change which CNN layer best matches
> the neural representation? What does this tell us about the dependence
> of RSA results on stimulus selection?**
```
A plain written-answer blockquote (this notebook's existing convention
for free-response prompts) -- no new checked `show_question()` was added,
since none was requested for this specific prompt.

### Verified values (real execution, both settings, all four layers)

| Layer | Included | Excluded |
|---|---|---|
| `layer1` | 0.3265 | 0.5562 |
| `layer2` | 0.3705 | 0.6329 |
| `layer3` | 0.5920 | 0.6307 |
| `layer4` | 0.4113 | 0.5617 |

Matches the previously-measured values exactly (same underlying
embeddings, just a different averaging/restriction step -- no new CNN
inference). Confirmed two ways: (1) the real end-to-end
`tests.test_exercise_11_reference_execution` run (unaffected, still
10/10), and (2) directly driving `_layer_dd.value`/`_include_scrambled_cb.value`
through all 8 layer x setting combinations and reading each render's own
printed line.

## CI-caught fixes (deployment attempts 1 and 2)

### `tests/test_wp25_content_audit.py`

**Before:**
```python
def _title_of(self, n: int) -> str:
    import json

    path = REPO_ROOT / "book" / "chapters" / f"chapter_{n:02d}" / f"exercise_{n:02d}.ipynb"
    nb = json.loads(path.read_text(encoding="utf-8"))
    return "".join(nb["cells"][0]["source"]).strip().lstrip("#").strip()
```
```python
def test_no_final_project_reference_in_any_exercise_1_to_12_page(self):
    for n in range(1, 13):
        path = REPO_ROOT / "book" / "chapters" / f"chapter_{n:02d}" / f"exercise_{n:02d}.ipynb"
        text = path.read_text(encoding="utf-8").lower()
        for needle in FINAL_PROJECT_NEEDLES:
            self.assertNotIn(needle, text, (n, needle))
```

**After:** both special-case `n == 11` to read `book/chapters/chapter_11/exercise_11.md`'s
first line instead of a now-nonexistent `.ipynb`; `EXERCISE_TITLES[11]`
itself unchanged.

### `interactive/e2e-book/warning-sweep.spec.ts`

**Before:** `const EXERCISES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12];`

**After:** `const EXERCISES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 12];` (plus a
one-line comment explaining why 11 is now absent, same reason as 10).

## Final round — dataset paragraph, RDM grid alignment, and Section 5.2 preview

Only `scripts/generate_exercise_11_notebook.py` changed (regenerated into
both notebooks).

### Section 1's dataset-description paragraph (`wp61-102-intro`)

**Before:**
```
We load a small, already-prepared part of the dataset: for each of 12
scanning runs and each of 8 categories, one **response pattern** across the
retained VT voxels -- that category's recorded activity, averaged across
its retained time points within the run. Preprocessing details, exclusions,
and source information are documented in
[haxby_rsa_patterns.manifest.json](https://raw.githubusercontent.com/yoavmp/ml-neuro-tutorials/main/book/lite/files/data/haxby_rsa_patterns.manifest.json).
```

**After:**
```
We load a small, already-prepared part of the dataset: for each of 12
scanning runs and each of 8 categories, one **response pattern** across the
retained VT voxels -- that category's recorded activity, averaged across
its retained time points within the run.
```

### New `draw_rdm()` helper (hidden setup cell), replacing `add_cell_borders()`

**Before:**
```python
def add_cell_borders(ax, n):
    """Thin black lines between every row/column of an n x n heatmap --
    used on every RDM figure in this notebook so individual cells are easy
    to pick out by eye, not just by color."""
    for i in range(1, n):
        ax.axhline(i - 0.5, color="black", linewidth=0.6)
        ax.axvline(i - 0.5, color="black", linewidth=0.6)
```

**After:**
```python
def draw_rdm(ax, matrix, categories, cmap="viridis", vmin=None, vmax=None, highlight_cells=None):
    """... (full docstring in the generator) ..."""
    n = len(categories)
    edges = np.arange(n + 1) - 0.5
    mesh = ax.pcolormesh(edges, edges, matrix, cmap=cmap, vmin=vmin, vmax=vmax, shading="flat", edgecolors="black", linewidth=0.6)
    ax.set_xlim(edges[0], edges[-1])
    ax.set_ylim(edges[-1], edges[0])
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(categories, rotation=45, ha="right")
    ax.set_yticklabels(categories)
    ax.set_aspect("equal")
    if highlight_cells:
        import matplotlib.patches as mpatches

        for (r, c) in highlight_cells:
            ax.add_patch(mpatches.Rectangle((c - 0.5, r - 0.5), 1, 1, fill=False, edgecolor="red", linewidth=2.5))
    return mesh
```

One call replaces both the `imshow(...)` call and the following
3-5 lines of manual tick/label setup at each of six call sites:

- Section 2's neural RDM plot (`wp61-208-plot`): `im = draw_rdm(ax, neural_rdm, CATEGORIES, cmap="viridis")`.
- Section 3's face-hypothesis example (`wp61-403-face-example`):
  `draw_rdm(axes[0], face_hypothesis_rdm, CATEGORIES, cmap="Greys")`.
- Section 3's "try your own grouping" widget (`wp61-408-widget`):
  `draw_rdm(axes[0], hyp_rdm, _GROUPING_CATEGORIES, cmap="Greys")`.
- Section 4's correlation-vs-Euclidean widget: `_draw_rdm_with_highlight`
  now delegates entirely to `draw_rdm(ax, rdm, CATEGORIES, cmap="viridis",
  highlight_cells={(i, j), (j, i)})`; its own now-redundant local
  `import matplotlib.patches as mpatches` (the cell's top-level import,
  not the one inside `draw_rdm`) was removed.
- Section 5.3's neural-vs-CNN comparison (`wp61-620-compare-plot`):
  `im = draw_rdm(ax, rdm, CATEGORIES, cmap="viridis", vmin=shared_vmin, vmax=shared_vmax)`
  in the existing `for ax, rdm, title in (...)` loop.
- Section 5.5's layer-comparison widget (`wp61-628-layer-widget`):
  `im = draw_rdm(ax, m, categories, cmap="viridis", vmin=_LAYER_GLOBAL_VMIN, vmax=_LAYER_GLOBAL_VMAX)`
  in its existing loop -- `categories` is already the 7- or 8-category
  list selected by the checkbox, so both grid sizes go through the same
  code path.

### Section 5.2's embedding-matrix preview (`wp61-613-inspect`)

**Before:**
```python
fig, ax = plt.subplots(figsize=(8, 3))
im = ax.imshow(embeddings[:40, :80], aspect="auto", cmap="viridis")
ax.set_xlabel("embedding feature index (first 80 of 512)")
ax.set_ylabel("image index (first 40)")
ax.set_title("A slice of the embedding matrix")
plt.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
plt.tight_layout()
plt.show()
```

**After:**
```python
_preview_categories_arr = np.array(IMAGE_CATEGORIES)
_preview_rows = np.concatenate([np.where(_preview_categories_arr == c)[0][:5] for c in CATEGORIES])
_preview_embeddings = embeddings[_preview_rows][:, :80]

fig, ax = plt.subplots(figsize=(8, 4.5))
im = ax.imshow(_preview_embeddings, aspect="auto", cmap="viridis")
for i in range(5, len(_preview_rows), 5):
    ax.axhline(i - 0.5, color="black", linewidth=0.8)
ax.set_yticks([5 * k + 2 for k in range(len(CATEGORIES))])
ax.set_yticklabels(CATEGORIES)
ax.set_xlabel("Embedding feature index (first 80 of 512)")
ax.set_ylabel("Image category")
ax.set_title("CNN embeddings -- five images per category")
plt.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
plt.tight_layout()
plt.show()
```
Still plain `imshow` (continuous heatmap, no per-cell borders) -- only
`add_cell_borders`/`draw_rdm`'s per-cell pcolormesh grid was requested for
actual RDMs, not this preview.

## Full file list, this final round

```
 M scripts/generate_exercise_11_notebook.py
 M book/downloads/chapter_11/exercise_11_portable.ipynb
 M scripts/reference_notebooks/exercise_11_reference.ipynb
 M tests/test_wp25_content_audit.py
 M interactive/e2e-book/warning-sweep.spec.ts
```

## Deployment record

Commit `eca3ac5` deployed successfully via CI run
[`51794173013`](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/51794173013)
(`GATE: full`, 1h29m57s). gh-pages marker `3f84d78`
(`deploy: eca3ac539fe8aac73b96e79fe22f1ceda6ee2099`). Live bytes fetched
and confirmed to contain `draw_rdm`/`pcolormesh`, the five-images-per-
category preview, the scrambled-images checkbox, no MDS, and no
`haxby_rsa_patterns.manifest.json` link in Section 1. See
`WPs/reports/WP73_REPORT.md`'s own "Deployment" section for the full
record, including the two earlier CI-caught fixes (`3a95d21`, `025a55d`)
that were required before this run could succeed.
