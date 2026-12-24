# WP73: Exercise 11 -- Embeddings and RSA: CNN Integration and Colab Migration

## Objective

Redesign Exercise 11 ("Embeddings and Representational Similarity Analysis")
to introduce embeddings through a real pretrained CNN (ResNet-18) applied to
the **original Haxby et al. (2001) visual stimuli**, and compare the
resulting CNN representational structure against the neural RDM already
built in this notebook. Central question: *does a neural network trained to
recognize objects represent visual categories similarly to the human
brain?*

Exercise 11 moves from JupyterLite (in-browser Pyodide) to **Google
Colab/local-Jupyter-only**, following Exercise 10's established pattern
(WP58/WP59/WP69), because PyTorch has no Pyodide wheel. MDS is removed
completely. The existing active-learning format (seven color-coded cell
labels, hidden-answer `show_question()`, deterministic answer shuffling,
concise explanations) is preserved and extended.

## Gate A -- Dataset and feasibility audit (performed before writing any
notebook code)

Ran directly, in this environment:

```python
from nilearn import datasets
haxby = datasets.fetch_haxby(subjects=[], fetch_stimuli=True)
stimuli = haxby.stimuli
```

Findings:

- **Source and reliability.** nilearn fetches
  `http://data.pymvpa.org/datasets/haxby2001/stimuli-2010.01.14.tar.gz`
  (10,463,676 bytes) over plain HTTP -- confirmed `200 OK`, no redirect,
  direct `Content-Length`. (HTTPS to the same host fails a certificate
  check from this machine; nilearn's own fetcher uses HTTP, which works.)
  This is the same URL the canonical `nilearn` library has used for over a
  decade; it is a reasonable, if not bulletproof, dependency for a Colab
  cell. `pip install nilearn` is required (Colab does not ship it by
  default) but the fetch itself needs no authentication and completed in
  ~4-5 seconds end to end in two independent clean-`HOME` runs.
- **`subjects=[]` avoids the raw fMRI scans.** A fresh fetch with
  `subjects=[]` downloaded only `MD5SUMS` (tiny), `mask.nii.gz` (~3 KB),
  and the stimuli tarball -- 12 MB total on disk, no `subj*/` directory.
  Confirmed by fetching into an isolated, empty `$HOME`.
- **Directory structure and correspondence to neural categories.** The
  extracted tree is:
  `stimuli/{bottles,cats,chairs,faces,houses,scissors,shoes}/` (48 images
  each, except `shoes/` with 47) plus
  `stimuli/controls/{scrambled_bottles,scrambled_cats,scrambled_chairs,
  scrambled_faces,scrambled_houses,scrambled_scissors,scrambled_shoes}/`
  (48 images each, except `scrambled_houses/` with 40). All 14
  subdirectories are grayscale (`mode="L"`), 400x400 JPEGs.
  `haxby.stimuli` is a `dict` whose top-level keys are exactly
  `cats, houses, bottles, controls, chairs, scissors, shoes, faces`, with
  `controls` itself a nested `dict` of the 7 `scrambled_*` lists.
  Cross-checked against this repo's own cached `subj2/labels.txt` (already
  on disk from WP61's data export): the neural condition labels are
  exactly `bottle, cat, chair, face, house, scissors, scrambledpix, shoe`
  (108 trials each) -- a clean 1:1 correspondence (plural stimulus
  directory name -> singular neural label) for 7 categories, and
  `controls/scrambled_*` (pooled across its 7 subfolders, 328 images
  total) **does correspond to `scrambledpix`**: the original experiment's
  single "scrambled control" condition was built from scrambled versions
  of multiple source categories' images, shown as one undifferentiated
  condition -- exactly what nilearn's `controls/` tree preserves. This is
  a real, verified correspondence, not an assumption.
- **Conclusion: all eight categories are usable throughout, including the
  CNN comparisons.** The fallback path described in the work order (7
  verified categories only, dropping `scrambledpix` from CNN comparisons)
  is **not needed** -- `scrambledpix`'s stimuli are reliably identified and
  plentiful. All eight categories are kept in every section, including the
  new CNN RDM and RSA comparisons in Section 5. (Section 3's existing
  animacy hypothesis still excludes `scrambledpix` on its own, orthogonal,
  conceptual grounds -- scrambled images have no animacy -- unchanged from
  WP61R.)
- **Licensing.** `stimuli/README` (part of the download): copyright held by
  the original authors (Haxby et al. 2001), distributed under **CC
  BY-SA 3.0**; face-stimulus names were changed for privacy. This course's
  [Resources](../book/resources.md) page already cites the PyMVPA
  distribution page and its license for the neural-data export; this WP
  adds the same citation/license note for the stimulus images themselves
  (same dataset, same license, no new legal question).
- **No fabricated or substituted imagery.** Every displayed/processed image
  in the new notebook is one of these verified, original stimulus files --
  nothing downloaded from an unrelated source, nothing synthesized.

## Scope

### In scope
- `scripts/generate_exercise_11_notebook.py` -- substantial rewrite:
  remove MDS; add stimulus download/display; add the CNN
  embedding/RDM/RSA pipeline and its two blanks; add the layer-comparison
  widget; redesign the correlation-vs-Euclidean activity; renumber
  sections 3 (was 4) and 4 (was 5); add new Section 5.
  Drop JupyterLite output paths; keep only the portable (Colab/local)
  and reference outputs, mirroring
  `scripts/generate_exercise_10_deep_learning_notebook.py`'s shape.
- `book/chapters/chapter_11/exercise_11.ipynb` (the JupyterLite transition
  page) -- replaced by a static `book/chapters/chapter_11/exercise_11.md`
  page mirroring `book/chapters/chapter_10/placeholder.md`'s structure
  (Colab button + download link, no JupyterLite link). The old transition
  page generator (`scripts/generate_exercise_11_transition_page.py`) is
  removed -- Exercise 10's own equivalent page has no generator either; it
  is a short, hand-maintained static file.
- `book/config/exercise_manifest.json` Exercise 11 entry -> `migrationState:
  "legacy"`, lite fields nulled, `customPaths` override added (mirrors
  Exercise 10's override shape: generator/test/transition-page lists
  trimmed to what actually exists post-migration).
- `book/lite/files/exercise_11.ipynb` and
  `book/lite/files/exercise_11_portable.ipynb` deleted (no longer served
  through JupyterLite). `book/lite/files/data/haxby_rsa_patterns.csv` and
  its manifest **stay** -- they are the public raw-GitHub fallback source
  `load_haxby_rsa_table()` already depends on for any environment without
  the sibling data file (Colab included), unrelated to the Lite kernel
  itself.
- `interactive/e2e-book/exercise-11-lite.spec.ts` deleted (tests an
  in-browser kernel path that no longer exists). `launch-buttons.spec.ts`'s
  Exercise 11 case updated to assert the no-overlay-button Exercise-10-like
  behavior instead of the transition-page behavior.
- Tests: retire `tests/test_exercise_11_lite_notebook.py`,
  `tests/test_exercise_11_mds_compat.py`,
  `tests/test_exercise_11_transition_page.py`; add
  `tests/test_exercise_11_notebook.py` (offline structural/content checks,
  mirroring `test_exercise_10_deep_learning_notebook.py`'s shape) and a
  rewritten `tests/test_exercise_11_reference_execution.py` (real kernel
  execution of the completed teacher notebook: nilearn download, PyTorch
  CNN forward pass, RSA, and the renumbered Section 2/3/4 content);
  `tests/test_book_structure.py` and `tests/test_exercise_manifest.py`
  updated for the new legacy/Colab-only state (mirroring their own existing
  Exercise 10 assertions).
- `book/intro.md`, `book/resources.md`, `book/references.md`,
  `book/_toc.yml` (comment only -- the `file:` entry itself does not
  change), `book/_config.yml` (comment only) -- updated wherever they
  describe Exercise 11 as a JupyterLite notebook or omit the new
  CNN/torchvision/ImageNet/ResNet citations.

### Out of scope / explicitly preserved
- Exercises 1-10 and 12: untouched.
- The underlying Haxby neural-response export
  (`book/lite/files/data/haxby_rsa_patterns.csv`,
  `scripts/export_haxby_rsa_data.py`) and its numbers: untouched.
- No merge, push, or deploy. Local implementation only, per the work order.

## Notebook structure (final)

1. **Load the Response Patterns** -- unchanged neural-data loading,
   heatmap, question, *plus* a new 🟦 RUN FIRST stimulus-download cell
   (nilearn `fetch_haxby(subjects=[], fetch_stimuli=True)`, no fMRI) and a
   🟫 ILLUSTRATE 2x4 grid of one representative (deterministically chosen)
   grayscale image per category, titled, no ticks.
2. **Build the Neural RDM** -- unchanged task/check/question; the RDM
   heatmap (and every later RDM heatmap in this notebook) now draws thin
   black grid lines between cells.
3. **Comparing the Neural RDM with Category Hypotheses** (was Section 4) --
   unchanged face-vs-other example, animacy blank/check, grouping activity;
   renumbered only.
4. **Interpretation and Limits** (was Section 5) -- unchanged summary and
   `q-face-match-implications` question; the correlation-vs-Euclidean
   activity is redesigned per the work order (two RDMs side by side with
   independent colorbars and black borders, two category dropdowns that
   highlight the matching cell in both matrices, print both distances, and
   plot the two categories' average voxel patterns beneath -- no MDS, no
   scatter plot). Closing remarks move to the very end of the notebook
   (after the new Section 5), adapted to mention the CNN comparison too.
5. **Embeddings: Comparing Brains and Neural Networks** (new) --
   5.1 what is an embedding / ResNet-18 architecture note / question;
   5.2 RUN FIRST load ResNet-18 + RUN FIRST prepare images (grayscale ->
   RGB, `weights.transforms()`, `DataLoader`, device selection) + YOUR CODE
   extract embeddings (forward pass only; infra supplied) + CHECK + INSPECT
   (counts, shape, example rows, comparison table) + question;
   5.3 YOUR CODE category-average embeddings + correlation-distance CNN RDM
   + CHECK + ILLUSTRATE (neural vs. CNN RDM, same color scale, black
   borders, no scatter);
   5.4 YOUR CODE RSA (upper triangle, Pearson r, `cnn_match_r`) + CHECK,
   printed clearly, no naive p-value;
   5.5 EXPLORE layer-comparison widget (layer1-4, pooled once, cached, a
   dropdown driving two RDMs + r + a highlighted bar chart, optional
   category-pair highlighting, no scatter, three exploration prompts);
   5.6 final table + bar chart (face hypothesis, animacy hypothesis,
   ResNet-18 final-layer RSA, recomputed live, not hand-typed) + final
   QUESTION;
   5.7 takeaways (five bullets, as specified) + the (moved) closing notes
   from old Section 5.

## Implementation notes

- **New imports in the hidden setup cell:** `torch`, `torch.nn`,
  `torchvision.models.{resnet18, ResNet18_Weights}`, `PIL.Image`,
  `nilearn.datasets`. Each wrapped in `try: import X except ImportError:
  %pip install X; import X`, matching Exercise 10's own install-cell
  idiom, so a bare Colab runtime with nothing preinstalled still works
  (Colab does preinstall `torch`/`torchvision`/`PIL`; it does not
  preinstall `nilearn`).
- **Device selection:** `device = torch.device("cuda" if
  torch.cuda.is_available() else "cpu")`; every tensor/model moved
  explicitly; the whole pipeline is written and verified to run correctly,
  if more slowly, on CPU alone (Colab's default, free-tier runtime).
- **Colab widget manager:** the hidden setup cell calls
  `from google.colab import output; output.enable_custom_widget_manager()`
  inside a `try/except ImportError` (no-op outside Colab, e.g. local
  Jupyter), so every `ipywidgets` activity in this notebook (both the
  carried-over ones and the two new CNN ones) renders correctly in Colab.
- **One pretrained-network download, cached:** ResNet-18 ImageNet weights
  are fetched once (`ResNet18_Weights.DEFAULT`); the layer-wise comparison
  (5.5) extracts `layer1`-`layer4` activations in a single forward pass per
  image (via forward hooks or manual sequential application), never
  re-running the network per widget interaction -- all four layers'
  pooled embeddings and RDMs are computed once and cached before the
  dropdown is displayed.
- **Numerical agreement check:** the final 512-d embedding used throughout
  5.2-5.4 must equal the pooled `layer4` output used in 5.5's layer
  comparison, within floating-point tolerance -- verified directly (see
  Verification below), not assumed.

## Verification plan

- Execute the teacher/reference notebook end to end in a fresh environment
  (real nilearn download, real ResNet-18 download and forward pass, real
  RSA), recording: image counts per category, embedding matrix shape,
  category order, every measured RSA correlation (face, animacy, CNN
  final-layer, all four CNN layers), and CPU extraction runtime separate
  from download time.
- Execute the unfilled student notebook far enough to confirm every
  blank/check pair fails gracefully before completion and every supplied
  cell runs standalone.
- Confirm the final 512-d embedding numerically matches the pooled
  `layer4` activation from the layer-comparison extraction.
- Confirm no `MDS`, `make_mds`, `sklearn.manifold`, or embedding-scatter
  code remains anywhere in the generator or its generated outputs.
- Exercise the interactive controls (category dropdowns, layer dropdown)
  programmatically against the underlying callback functions (no live
  browser/Colab session is available in this environment -- see
  Limitations in the report).
- Screenshot the principal figures (stimulus grid, neural RDM, neural-vs-
  CNN RDM, layer-comparison bar chart, final comparison bar chart) from a
  real headless rendering of the teacher notebook.
- Run the narrowly-scoped existing/updated test files for Exercise 11 and
  the book-structure/manifest/launch-button tests this WP touches; do not
  re-run unrelated exercises' suites or rebuild the full JupyterLite site
  (Exercise 11 no longer ships through it).

## Deliverables

1. Updated student notebook (`book/downloads/chapter_11/exercise_11_portable.ipynb`).
2. Teacher-filled reference notebook
   (`scripts/reference_notebooks/exercise_11_reference.ipynb`).
3. Local preview of the updated `book/chapters/chapter_11/exercise_11.md`
   landing page.
4. A local folder with both notebooks for Colab inspection.
5. Measured RSA results for every hypothesis and CNN layer (in the report).
6. Screenshots of the principal figures (in the report).
7. This spec, `WPs/reports/WP73_REPORT.md`, and
   `WPs/reports/WP73_EXACT_CHANGELOG.md`.

Not merged, pushed, or deployed -- author review in Colab first, per the
work order.

## Addendum 1 (post-review follow-up) — Section 5.6 fairness fix and
layer-widget robustness

Requested after author review of the first pass. Local corrections only:

- **Section 5.6** compared the face hypothesis and the CNN's final
  embedding (8 categories, 28 pairs) against the animacy hypothesis
  (7 categories, 21 pairs -- already excluding `scrambledpix` on its own
  conceptual grounds) without first putting all three on the same footing.
  Fixed: Section 5.6 now restricts every representation to the same 7
  categories/21 pairs before comparing. Sections 1-5.5 are unchanged.
  Also reported (report only, no notebook change): the 7-category RSA for
  all four CNN layers, to assess `scrambledpix`'s influence on the
  layer-wise exploration.
- **Section 5.5's layer-comparison widget** could silently show `NaN`
  correlations if `neural_rdm` was missing, invalid, constant, or all
  zero (Section 2 left incomplete). Fixed with a new `rdm_is_ready()`
  helper and a friendly "complete Section 2 first" message in both the
  precompute cell and the widget itself.

See `WPs/reports/WP73_REPORT.md`'s "Follow-up correction" section for the
full detail, exact code, and real measured values.

## Addendum 2 (final enhancement + deploy) — Section 5.5 "Include
scrambled images" checkbox

Final requested enhancement before deployment: Section 5.5's layer-
comparison widget gained an **Include scrambled images** checkbox
(checked by default). Toggling it dynamically updates, from the
already-extracted per-image CNN embeddings (no CNN inference repeated):
both RDMs and their category labels (8 vs. 7 categories), the selected
layer's RSA correlation, the four-layer bar chart, and the displayed
category/pair counts (28 vs. 21) -- all under one fixed color scale and a
fixed bar-chart y-axis, computed once up front so toggling never changes
either. A new bold reflection question was added beneath the activity, as
specified. Section 5.6 remains completely independent of the checkbox's
state (it has always built its own 7-category restriction separately).
Verified against the previously-measured per-layer included/excluded
values (exact match, both from a real execution and from directly driving
the widget's own dropdown/checkbox through every combination). See
`WPs/reports/WP73_REPORT.md`'s final section for the deployment record
(commit hashes, CI run, live verification).
