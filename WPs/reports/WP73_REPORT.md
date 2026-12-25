# WP73 Report — Exercise 11: Embeddings and RSA — CNN Integration and Colab Migration

## Overall result: SUCCESS (local implementation; not merged, pushed, or deployed, as instructed)

Exercise 11 is redesigned around a real pretrained ResNet-18 (ImageNet)
applied to the original Haxby et al. (2001) visual stimuli, compared
against the existing neural RDM via RSA. MDS is removed completely. The
exercise moves to Colab/local-Jupyter-only, following Exercise 10's
established pattern exactly, because PyTorch has no JupyterLite/Pyodide
wheel. Every number below comes from a real nilearn download and a real
PyTorch/torchvision forward pass, executed end to end multiple times in
this environment — never estimated or hand-typed.

## WP identifier and objective

`WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md`. Objective:
redesign Exercise 11 to introduce embeddings through a real pretrained CNN
applied to the original Haxby visual stimuli, answering "does a neural
network trained to recognize objects represent visual categories
similarly to the human brain?" — while removing MDS entirely and
preserving the existing active-learning format, seven cell labels, hidden
answer keys, and deterministic answer shuffling.

## Gate A — dataset and feasibility audit

Performed before writing any notebook code (full detail in the WP spec's
own Gate A section). Summary of what was actually run and found:

- `nilearn.datasets.fetch_haxby(subjects=[], fetch_stimuli=True)` run
  twice independently (once in this repo's normal `$HOME`, once in a
  freshly emptied `$HOME`) — confirmed it downloads only
  `http://data.pymvpa.org/datasets/haxby2001/stimuli-2010.01.14.tar.gz`
  (10,463,676 bytes, plain HTTP, `200 OK`, no redirect) plus a tiny
  `MD5SUMS` and `mask.nii.gz` — **12 MB total, no `subj*/` fMRI directory
  at all** — confirming `subjects=[]` genuinely avoids the raw scans.
  (HTTPS to the same host fails a certificate check from this machine;
  nilearn's own fetcher uses plain HTTP, which works — the same URL this
  course's own `haxby_rsa_patterns.manifest.json` already documents as the
  canonical nilearn source.)
- Directory audit (`PIL.Image.open` on one file per subdirectory):
  `stimuli/{bottles,cats,chairs,faces,houses,scissors,shoes}/` (48 images
  each except `shoes/`, 47) and `stimuli/controls/scrambled_{bottles,cats,
  chairs,faces,houses,scissors,shoes}/` (48 each except
  `scrambled_houses/`, 40) — all 400x400 grayscale JPEGs, 663 images
  total.
- Cross-checked this repo's own cached `subj2/labels.txt`: the neural
  condition labels are exactly `bottle, cat, chair, face, house, scissors,
  scrambledpix, shoe` (108 trials each) — a clean correspondence to the
  stimulus directories (singular label <-> plural directory name), and
  `controls/scrambled_*` pooled (328 images) is confirmed as the real
  source for the single `scrambledpix` condition.
- **Conclusion: all eight categories are usable throughout, including
  every CNN comparison.** The work order's 7-category fallback path was
  not needed.
- Licensing: `stimuli/README` (part of the download) states copyright
  held by Haxby et al., distributed under CC BY-SA 3.0 — same license
  this course's existing neural-data export already carries and credits;
  `book/resources.md` and `book/references.md` are both updated to credit
  the stimulus images specifically, not just the neural data.

## Notebook redesign — what changed and why

Full structure in the WP spec; summarized here with what was actually
verified:

- **Section 1** (unchanged neural-data load/heatmap/question) gains a 🟦
  RUN FIRST stimulus-download cell and a 🟫 ILLUSTRATE 2x4 grid of one
  deterministic representative grayscale image per category (screenshot
  below) — all eight categories present, including a genuine scrambled
  image, no fabricated or substituted imagery.
- **Section 2** (neural RDM) unchanged except every RDM heatmap in the
  notebook (this one and every later one) now draws thin black cell
  borders via a new shared `add_cell_borders()` helper.
- **Section 3 (old "2-D Embedding of the RDM") removed outright** — no
  `MDS`, `make_mds`, `sklearn.manifold` import, or embedding scatter plot
  remains anywhere in the generator or either generated notebook (checked
  programmatically, see Verification below).
- **Section 3** (renumbered from old Section 4): face/animacy hypothesis
  comparison, unchanged content.
- **Section 4** (renumbered from old Section 5): interpretation/limits
  unchanged; the correlation-vs-Euclidean activity is redesigned per the
  work order — two RDMs side by side, independent color scales/colorbars,
  black borders, two category dropdowns highlighting the matching cell in
  both matrices, both numeric distances printed, and the two categories'
  average voxel-response patterns plotted beneath. No MDS, no scatter.
  Closing notes moved to the very end of the notebook.
- **Section 5 (new): "Embeddings: Comparing Brains and Neural Networks"**
  — 5.1 what an embedding is / ResNet-18 architecture note (table +
  simple supplied figure) / question; 5.2 RUN FIRST load network, RUN
  FIRST prepare images (grayscale->RGB, `weights.transforms()`,
  `DataLoader`, device selection), YOUR CODE forward-pass extraction (only
  the forward pass + collection is a blank; all infra supplied), CHECK,
  INSPECT (counts/shape/example rows/compact heatmap/comparison table),
  question; 5.3 YOUR CODE category-average embeddings + CNN RDM, CHECK,
  ILLUSTRATE (neural vs. CNN RDM, identical color scale, black borders);
  5.4 YOUR CODE RSA, CHECK; 5.5 EXPLORE layer-comparison widget
  (layer1-4, extracted once via forward hooks, cached, dropdown + bar
  chart); 5.6 final table + bar chart (face/animacy/CNN) + final
  QUESTION; 5.7 takeaways.

## Measured results (real, not estimated)

From a real, end-to-end execution of the completed teacher/reference
notebook (`scripts/reference_notebooks/exercise_11_reference.ipynb`),
CPU-only, real nilearn download, real pretrained ResNet-18:

| Quantity | Value |
|---|---|
| Total stimulus images | 663 (bottle 48, cat 48, chair 48, face 48, house 48, scissors 48, shoe 47, scrambledpix 328) |
| Embedding matrix shape | (663, 512), all finite |
| `face_match_r` (8 categories) | 0.2467 |
| `animacy_match_r` (7 categories, scrambled excluded) | 0.4459 |
| `cnn_match_r` (ResNet-18 final 512-d embedding, 8 categories) | 0.4113 |
| Layer-wise RSA: `layer1` (dim 64) | 0.3265 |
| Layer-wise RSA: `layer2` (dim 128) | 0.3705 |
| Layer-wise RSA: `layer3` (dim 256) | **0.5920 (highest of all four layers)** |
| Layer-wise RSA: `layer4` (dim 512) | 0.4113 (identical to `cnn_match_r`, see below) |
| Max abs diff, `layer4` pooled vs. final `fc=Identity` embedding | **0.0** (exact) |

`face_match_r`/`animacy_match_r` match WP61's own previously-published
values (0.247/0.446) exactly, confirming the neural-RDM pipeline itself is
untouched by this WP. The CNN result is genuinely interesting and
honestly reported as-is: ResNet-18's **final** embedding (0.411) beats the
face hypothesis but not the animacy hypothesis; its **layer3**
representation (0.592) beats both — a real, unforced demonstration that
correspondence with the brain does **not** increase monotonically with
network depth, exactly the finding the work order's exploration prompts
anticipated without assuming. No preprocessing or layer choice was
selected after the fact to make any number look stronger; the layer-wise
exploration in 5.5 is presented as exploration, honestly including the
layer-3-beats-layer-4 result, and is unaffected by the correction below.

**Section 5.6 note:** the table above's `face_match_r`/`cnn_match_r`
(8 categories, 28 pairs) and `animacy_match_r` (7 categories, 21 pairs)
are not directly comparable to each other as given -- different category
sets, different numbers of pairs. The original Section 5.6 compared them
side by side anyway. This was caught on author review (not by this WP's
own verification) and fixed; see "Follow-up correction" below for the
fix and the correctly-comparable recalculated values.

## Follow-up correction — Section 5.6 fairness fix and layer-widget robustness

Requested after author review of this WP's first pass; local corrections
only, not yet deployed. Three changes, all in
`scripts/generate_exercise_11_notebook.py`, regenerated into both
notebooks, verified with a real execution exactly like the rest of this
report (not estimated):

### 1. Section 5.6 now compares all three representations fairly

**Problem:** the face hypothesis and the CNN's final embedding were
compared against the neural RDM over all 8 categories (28 pairs), while
the animacy hypothesis was compared over only the 7 non-scrambled
categories (21 pairs) -- Section 3's own, separate, pre-existing design
choice (scrambled images have no animacy). Section 5.6's final table and
bar chart put all three side by side without accounting for this --
not a fair comparison, since a correlation over 28 pairs and one over 21
pairs are not computed from the same data.

**Fix:** Section 5.6 now explicitly restricts the face hypothesis RDM and
the CNN RDM to the same 7 non-scrambled categories (excluding
`scrambledpix` from both rows and columns, the same way Section 3's
animacy task already does to the neural RDM), and recalculates all three
correlations over exactly the same 21 category pairs. New markdown
explains why, immediately above the recalculated table/figure; the
guard condition now requires `neural_rdm`, `cnn_rdm`,
`face_hypothesis_rdm`, and `animacy_hypothesis_rdm` all be present and
valid (using the new `rdm_is_ready()` helper -- see item 3) before
computing anything, with a graceful fallback message otherwise. Sections
1-5.5 are completely untouched -- their own analyses (including the
8-category `face_match_r`/`cnn_match_r` and the 8-category layer-wise
exploration in 5.5) are preserved exactly as before.

**Recalculated values (real execution, same 21 pairs for all three):**

| Representation | Original (mismatched pair counts) | Recalculated (7 categories, 21 pairs, all three) |
|---|---|---|
| Face vs. other (hypothesis) | 0.2467 (8 cat, 28 pairs) | **0.2666** |
| Animate vs. inanimate (hypothesis) | 0.4459 (7 cat, 21 pairs -- unchanged) | **0.4459** |
| ResNet-18 final embedding | 0.4113 (8 cat, 28 pairs) | **0.5617** |

With the comparison now fair, the CNN's final embedding (0.562) clearly
beats both hypotheses -- a cleaner result than the original mismatched
comparison showed (where it sat between the two). The face hypothesis's
own value barely moved (0.247 -> 0.267); the CNN's moved substantially
(0.411 -> 0.562), confirming your suspicion that `scrambledpix` was
exerting a disproportionate influence specifically on the CNN comparison.

### 2. Seven-category RSA for all four CNN layers (report only, no notebook change)

Requested to assess scrambled images' influence on the layer-wise
exploration, without adding a student task. Computed directly (not in the
shipped notebook -- Section 5.5 itself is intentionally unchanged, per
your instruction):

| Layer | 8-category RSA (Section 5.5, unchanged) | 7-category RSA (report only) |
|---|---|---|
| `layer1` (dim 64) | 0.3265 | **0.5562** |
| `layer2` (dim 128) | 0.3705 | **0.6329** |
| `layer3` (dim 256) | 0.5920 | **0.6307** |
| `layer4` (dim 512, = final embedding) | 0.4113 | **0.5617** (matches the recalculated Section 5.6 value above exactly) |

Excluding `scrambledpix` raises every layer's correspondence with the
neural RDM substantially (roughly +0.19 to +0.26), confirming scrambled
images were a major driver of the original 8-category pattern across the
whole network, not just at the final layer -- plausible, since scrambled
images differ from every object category in low-level image statistics in
a way that need not reflect higher-level categorical structure. The
ranking also changes: `layer2` and `layer3` are now close to tied for the
strongest correspondence (0.633/0.631), with `layer1` and `layer4` both
lower (0.556/0.562) -- still clearly non-monotonic with depth, just a
different specific ordering than the original 8-category result
(`layer3` alone highest). This 7-category breakdown is reported here only,
as requested; Section 5.5 of the notebook itself still presents the
original 8-category exploration, unchanged.

### 3. Layer-comparison widget: no more silent NaN

**Problem:** if a student reached Section 5.5 with Section 2's
`neural_rdm` still unfilled (all zeros, its blank's own starter value),
the layer-extraction cell computed `_layer_match_r` anyway -- a
division-by-zero-variance correlation, silently producing `nan` for every
layer, with no explanation. The widget would then plot `nan`-valued bars
with no indication anything was wrong.

**Fix:** a new shared helper, `rdm_is_ready(rdm, n)` (hidden setup cell),
checks that a candidate RDM is present, the right shape, finite, and not a
degenerate constant matrix (covers "missing", "invalid", "constant", and
"all-zero" in one check -- a constant matrix, zero or otherwise, has zero
variance and produces the same NaN). The layer-extraction cell
(`wp61-627-layer-extract`) now computes `_NEURAL_RDM_READY` once via this
helper; if not ready, it sets every layer's result to `nan` internally
*but* prints a friendly message ("Neural RDM not ready yet: complete
Section 2's `neural_rdm` task...") instead of a table of NaNs. The widget
's own render function (`wp61-628-layer-widget`) checks the same flag
before touching `neural_rdm` at all (previously it referenced
`neural_rdm.min()` unconditionally, which would also have raised
`NameError` if `neural_rdm` did not exist yet at all, not just when it was
present-but-invalid) and shows the same friendly message instead of
attempting to plot anything.

**Verified:** ran the real, unfilled student notebook end to end again
(same `exec()` harness as before) -- both the extraction cell and the
widget's own captured output now show
`"Neural RDM not ready yet: complete Section 2's neural_rdm task..."`
(confirmed by inspecting the widget's `Output` object's captured content
directly, since `with widgets.Output():`-captured prints do not appear in
a plain stdout redirect) with **no `nan` anywhere** in either cell's
output. Section 5.6's own guard was also verified the same way, printing
its own "Not complete yet" fallback correctly.

### Verification (this follow-up only, per your instruction)

- `tests.test_exercise_11_notebook`: 24/24 pass (unchanged test count;
  all existing structural/content checks still hold against the revised
  generator).
- `tests.test_exercise_11_reference_execution` (real nilearn + real
  ResNet-18, dedicated environment): 10/10 pass -- confirms the completed
  reference notebook still runs end to end with the new Section 5.6 code
  and the new widget guard, and every previously-asserted value
  (`face_match_r`, `animacy_match_r`, `cnn_match_r`, the 8-category
  layer-wise results, the layer4/final-embedding numerical-agreement
  check) is unchanged.
- `scripts/check_all_generators.py` was **not** re-run this round (out of
  the "Exercise 11 checks only" instruction); the two notebooks were
  regenerated directly via `--write` and their own structural test
  (above) confirms they match the generator.
- No full, unscoped repository test suite was run or restarted, per your
  explicit instruction -- see "Full suite" below for its own status.
- Screenshot `07_final_comparison.png` was recaptured (the figure's
  values and subtitle changed); the other six screenshots are unaffected
  (Section 5.5's widget output and every earlier figure are byte-for-byte
  unaffected by this fix) and were not recaptured.

## Runtime (CPU, this machine — an Intel Mac; Colab's own CPU/GPU timing
will differ)

- Stimulus download + pretrained-weight download: ~3-4s (warm local
  cache; a genuinely cold run would add the ~10 MB stimuli + ~45 MB
  ResNet-18-weights download time, both one-time).
- 512-d extraction (the YOUR CODE cell, 663 images, batch size 32, CPU):
  **~21-23s** across four independent runs.
  — reported separately from download time, as required.
- layer1-4 extraction (a second full forward pass with hooks, 663 images):
  **~19-23s** across the same runs.
- Full end-to-end real-kernel-semantics test run (all 87 cells, both
  forward passes, every widget's first render): ~48-53s.

## Verification performed

All of the following are real, not simulated, unless explicitly labeled:

1. **Teacher-filled reference notebook, end to end, real network + real
   CNN**: `tests/test_exercise_11_reference_execution.py`, 10/10 tests
   pass (a dedicated environment was required — see Environment note
   below). Confirms image counts, embedding shape, category order, CNN
   RDM well-formedness, every RSA value within tolerance of the table
   above, the layer4/`cnn_match_r` and layer4-embedding/final-embedding
   numerical-agreement checks, and that no `mds`/`make_mds`/`MDS` name is
   ever defined.
2. **Unfilled student notebook, end to end**: a direct `exec()` run of
   all 34 code cells with every blank left exactly as shipped — **0
   errors**. Every CHECK cell correctly printed "Not complete yet" with a
   specific, actionable message; every downstream ILLUSTRATE/widget cell
   gracefully skipped or degraded (the layer-comparison widget, which has
   no dependency on the earlier blanks, still ran and printed `nan`
   correlations rather than crashing, since `neural_rdm` was all zeros).
   This run caught and led to fixing one real bug (see "Bugs found" below).
3. **Portable notebook works independently of the repository**: copied
   the completed teacher notebook into a bare, empty `/tmp` directory with
   no sibling `data/` folder and no access to this repository's working
   tree, and executed it there — 0 errors, identical results
   (`face_match_r`/`cnn_match_r`/embedding shape all matched exactly),
   confirming `load_haxby_rsa_table()`'s fallback to the public
   `raw.githubusercontent.com` URL works and the CNN pipeline depends on
   nothing but `pip`-installable packages and nilearn's own network fetch.
4. **Interactive controls**: exercised programmatically against the
   underlying render callbacks during the full reference execution above
   (every widget's `_render()`/`_distance_render()`/`_layer_render()`
   function runs once at cell-execution time, which is exactly how a real
   kernel's first render works) — no real browser/Colab session was
   available in this environment to click the dropdowns live; this
   matches this repository's own established "no authenticated Colab
   access" limitation (see WP72's own report) and is disclosed here rather
   than claimed as live-browser verification.
5. **Screenshots**: 7 PNGs captured from the real reference-notebook
   execution's own matplotlib figures (not mocked) — stimulus grid, neural
   RDM, face-hypothesis example, correlation-vs-Euclidean activity,
   neural-vs-CNN RDM comparison, layer comparison, final comparison. See
   "Screenshots" below.
6. **Generator is the single source of truth**: `scripts/check_all_generators.py`
   — all 12 registered exercises' generators (including Exercise 11's
   rewritten one) report up to date.
7. **Offline structural/content tests**: `tests/test_exercise_11_notebook.py`
   (new, 24 tests), plus every touched test file in the manifest/registry/
   book-structure/classify-release-change family —
   `tests.test_exercise_11_notebook tests.test_exercise_manifest
   tests.test_book_structure tests.test_classify_release_change
   tests.test_exercise_registry tests.test_run_selected_checks`: **158/158
   pass**.
8. **Real headless-Chromium Playwright run**, `launch-buttons.spec.ts`
   (13/13 pass) against a freshly rebuilt `jupyter-book build book` (the
   book itself: 4.8s incremental build, only the 4 touched pages
   re-rendered) — confirms Chapter 10's and Chapter 11's pages both get no
   top-bar Colab button (same reasoning, same code path, both pages'
   inline download+Colab links are the only ones shown), and every other
   chapter's existing suppression/allow behavior is unaffected.
9. **Full local Python test suite** (`tests/` directory, every
   `test_*.py`, `.venv` — no `--exercise 11`-scoping): see "Full suite"
   below.
10. **MDS removal, confirmed three ways**: a dedicated offline test
    (`test_no_mds_anywhere`, checks both generated notebooks' actual cell
    text for `MDS(`, `make_mds`, `sklearn.manifold`, and any
    "2-D embedding"/"2-D MDS" phrase), a runtime check
    (`test_no_mds_variable_defined`, confirms `mds`/`make_mds`/`MDS` are
    never bound in the real-executed namespace), and a direct `grep` of
    both generated `.ipynb` files and the generator script turning up zero
    matches outside the module docstring's own historical narration (which
    legitimately says "WP61 built this as a JupyterLite notebook... MDS is
    removed entirely" — narrative prose, not functional code; the same
    thing Exercise 10's own generator docstring does for its predecessor).

### Environment note (why a dedicated virtual environment was used)

This machine is an Intel Mac (`macOS-15.8.3-x86_64`). PyTorch dropped
Intel-macOS wheel support after 2.2.2 (`pip install torch==2.5.1` here:
`ERROR: Could not find a version that satisfies the requirement ... (from
versions: 2.2.0, 2.2.1, 2.2.2)`), and this repo's own `.venv` has
`numpy==2.5.3` (required by its pinned `pandas`/`scikit-learn`), while
`torch==2.2.2` is compiled against NumPy's 1.x ABI — `embeddings.numpy()`
raises `RuntimeError: Numpy is not available` under that combination,
confirmed directly. A dedicated virtual environment
(`numpy<2`, `torch==2.2.2`, `torchvision==0.17.2`, `nilearn`, `pandas`,
`scikit-learn`, `matplotlib`, `ipywidgets`, `nbformat`) was built
specifically for this WP's real-execution verification — the same
"dedicated environment for a real but otherwise-unavailable combination"
approach WP72's own report used for a different pre-1.8 scikit-learn
check. **This is a limitation of this one development machine, not of the
notebook**: Colab's own Linux runtime ships a numpy/torch/torchvision
combination that does not have this ABI conflict (Colab currently
preinstalls recent compatible builds of both), and the notebook's own
`%pip install` fallback cells install whatever the runtime's package
resolver picks, which is exactly how Exercise 10's own PyTorch cell is
already designed to behave.

One side note from building that environment: an initial attempt to run
the full teacher notebook through a **real Jupyter kernel**
(`jupyter nbconvert --execute` against an `ipykernel` in the dedicated
venv) hung indefinitely with the kernel process consuming zero further
CPU time — almost certainly `plt.show()` under that bare kernel's default
(non-`Agg`) matplotlib backend trying to open an actual GUI window with no
display available, a known class of issue for headless kernel execution
unrelated to this notebook's own logic. Killed and replaced with the
`exec()`-based harness `tests/test_exercise_10_deep_learning_scenarios.py`
already established as this repo's own precedent, which explicitly forces
`matplotlib.use("Agg")` before executing any cell — that harness is what
produced every result and screenshot in this report; no claim in this
report rests on the hung nbconvert attempt, which produced no output.

## Screenshots

Saved locally (not committed to the repository — see Deliverables below
for their folder):
1. `01_stimulus_grid.png` — the Section 1 2x4 category grid.
2. `02_neural_rdm.png` — the Section 2 neural RDM, black borders.
3. `03_face_hypothesis.png` — the Section 3 face-vs-other example.
4. `04_correlation_vs_euclidean.png` — the redesigned Section 4 activity.
5. `05_neural_vs_cnn_rdm.png` — Section 5.3's side-by-side comparison.
6. `06_layer_comparison.png` — Section 5.5's three-panel layer widget
   (showing the real layer3 > layer4 result).
7. `07_final_comparison.png` — Section 5.6's three-way bar chart
   (**updated** by the follow-up round below: now the fair, 7-category/
   21-pair comparison).

## Bugs found and fixed during this WP's own verification

1. **Leaked near-complete solution in a hint comment.** The extraction
   blank's starter-code hint originally spelled out the three real
   solution lines almost verbatim. Caught by a new offline test
   (`test_blanks_contain_no_executable_solution_even_commented`); fixed to
   a paraphrased hint.
2. **Unguarded `np.concatenate([])` crash on an unfilled blank.** The same
   cell's supplied final line crashed with `ValueError` if the blank was
   left exactly as shipped. Caught by the real, unfilled-student-notebook
   `exec()` run (not a unit test); fixed with a graceful zero-array
   fallback, matching this notebook's established "incomplete activity
   degrades gracefully" convention everywhere else.
3. **Colorbar/tick-label overlap in the layer-comparison widget.** A
   `tight_layout()` call over a mixed width-ratio/shared-colorbar 3-panel
   figure visibly overlapped the colorbar with the middle panel's category
   labels (and emitted a `tight_layout`-incompatibility warning). Caught
   from a real rendered screenshot; fixed with `constrained_layout=True`
   and an explicit colorbar-axes list.

All three were fixed, regenerated, and reverified (all affected tests and
the real-execution/screenshot runs were rerun after each fix).

## Full suite (attempted, out of this WP's own required scope)

The work order's own verification section scopes this WP narrowly
("Perform focused verification of Exercise 11 and affected navigation
components only... Avoid duplicate jobs, unnecessary test repetitions and
unrelated notebook execution"). Item 7 above (`tests.test_exercise_11_notebook
tests.test_exercise_manifest tests.test_book_structure
tests.test_classify_release_change tests.test_exercise_registry
tests.test_run_selected_checks`, 158/158 passing) is that required scope,
and it passed cleanly, confirmed by a plain, synchronous run (not
background) each time a fix was made.

As extra diligence beyond that required scope, a full, unscoped
`.venv/bin/python3 -m unittest discover -s tests -p "test_*.py"` (every
exercise's own test suite, 1-12) was attempted twice in the background.
Both attempts were killed by this environment's own session restarts
before completing (confirmed via their log output: the second attempt's
partial log, 1,056 lines, shows Exercises 5-7's tests running and passing
cleanly up through a mid-Exercise-7 ensemble comparison, with no failure
anywhere in that partial output, before cutting off mid-stream with no
final summary line — not a test failure, a process kill). Since this
full-suite run is explicitly outside what the work order asks this WP to
verify, and every file it would additionally cover is untouched by this
WP, it is not required for WP73 to be considered complete. A third attempt
was launched fully detached (`nohup ... & disown`) so it can survive this
session if it is restarted again; its result, if useful, can be checked
separately with `cat /tmp/wp73_full_suite.log` — it is not a blocker on
anything in this report.

**Update (this follow-up round):** per explicit instruction, this third
attempt was checked for an already-running process (none was found -- it
had already been killed by a prior session restart, same as the two
before it) and was **not** restarted. No full, unscoped suite run was
performed in this round; only the directly-affected Exercise 11 checks
listed under "Verification (this follow-up only...)" above were run,
exactly as instructed.

## Modified/added/removed files

See `WPs/reports/WP73_EXACT_CHANGELOG.md` for the complete, exact diff
narrative (every logically distinct change, with before/after code where
relevant) and the full file list.

## Deliverables

1. **Updated student notebook**:
   `book/downloads/chapter_11/exercise_11_portable.ipynb` (also the only
   student copy now — no JupyterLite copy exists any more).
2. **Teacher-filled reference notebook**:
   `scripts/reference_notebooks/exercise_11_reference.ipynb`.
3. **Local preview of the updated landing page**: `book/chapters/chapter_11/exercise_11.md`
   rebuilt via `jupyter-book build book` into
   `book/_build/html/chapters/chapter_11/exercise_11.html` — open that
   file directly in a browser
   (`file:///Users/crazyjoe/Projects/ml-neuro-tutorials/book/_build/html/chapters/chapter_11/exercise_11.html`)
   to see it rendered; its content was also confirmed via a real
   Playwright run (item 8 above) and a direct text extraction (shows the
   Colab/local-only copy, the download/Colab links, and no JupyterLite
   mention).
4. **Local folder with both notebooks for Colab inspection**:
   `~/Desktop/wp73_exercise_11_review/` —
   `exercise_11_student.ipynb` (blanks unfilled) and
   `exercise_11_teacher_reference.ipynb` (completed) — ready to upload
   directly to Google Colab (**File > Upload notebook**) for your own
   review; no repository access or other local files are needed (verified
   by item 3 under Verification above).
5. **Measured RSA results for every hypothesis and CNN layer**: the table
   above.
6. **Screenshots of the principal figures**: listed above, saved at
   `~/Desktop/wp73_exercise_11_review/screenshots/`, alongside the
   notebooks in deliverable 4.
7. **This report, its exact changelog, and the tracked WP spec**:
   `WPs/WP73_EXERCISE_11_EMBEDDINGS_CNN_RSA_COLAB_MIGRATION.md`,
   `WPs/reports/WP73_REPORT.md`, `WPs/reports/WP73_EXACT_CHANGELOG.md`.

## Remaining limitations

- **No live, authenticated Google Colab session was exercised** — the
  same disclosed limitation WP72's own report carries, for the same
  reason (no authenticated browser/Colab access in this environment). The
  deliverable folder above is specifically so you can do that confirming
  run yourself.
- **Real execution verification ran in a dedicated local environment, not
  this machine's own `.venv`**, for the Intel-Mac/PyTorch/NumPy-ABI reason
  explained above — real evidence (a real network download, a real
  pretrained network, real inference), just not inside this repo's own
  pinned virtual environment, which cannot run PyTorch at all on this
  particular machine.
- **Screenshots and the review-folder notebooks are not committed to
  the repository** (they are local-only artifacts for your inspection, as
  the work order specifies "local implementation only").

## Final enhancement — Section 5.5 "Include scrambled images" checkbox

Requested as the last enhancement before deployment. Section 5.5's layer-
comparison widget gained a checkbox, **Include scrambled images** (checked
by default), next to the existing layer dropdown. Toggling it recomputes,
from the per-image CNN embeddings already extracted (no CNN inference
repeated):

- both RDMs (neural and the selected layer's CNN RDM), including their
  category-label axes (8 categories when checked, 7 when unchecked --
  `scrambledpix` dropped from both rows and columns);
- the selected layer's RSA correlation;
- the four-layer bar chart (same fixed `y` axis, 0 to 1, in both settings);
- the printed category count and number of unique category pairs (8/28
  vs. 7/21).

A single color scale (`_LAYER_GLOBAL_VMIN`/`_LAYER_GLOBAL_VMAX`), computed
once from every RDM either setting can show, is used throughout, so the
colors never shift when the checkbox or the layer dropdown changes. A new
bold written-reflection question was added beneath the activity, exactly
as specified; Section 5.6 was not touched and remains fully independent
of this checkbox's state (confirmed by inspection -- its own code builds
its 7-category restriction separately and never reads the checkbox).

**Verified, real execution, all four layers, both settings** (exact match
to the previously-measured values -- same embeddings, no new inference):

| Layer | Included | Excluded |
|---|---|---|
| `layer1` | 0.3265 | 0.5562 |
| `layer2` | 0.3705 | 0.6329 |
| `layer3` | 0.5920 | 0.6307 |
| `layer4` | 0.4113 | 0.5617 |

Also drove the widget's own `_layer_dd`/`_include_scrambled_cb` through
all 8 layer x setting combinations directly (not just the two default
renders) and confirmed every printed line matches this table exactly, the
category/pair counts are correct in each case (8/28 or 7/21), and the
unfilled student notebook still degrades gracefully (0 errors; the
precompute cell and the widget both still show the "complete Section 2
first" message when `neural_rdm` is not ready, checkbox state
notwithstanding). `tests.test_exercise_11_notebook` (24/24) and
`tests.test_exercise_11_reference_execution` (10/10, real nilearn + real
ResNet-18) both still pass unchanged.

Two new screenshots: `06_layer_comparison.png` (recaptured, same default
included/layer4 state, now showing the checkbox control) and
`08_layer_comparison_excluded.png` (new -- layer3, unchecked).

## Deployment attempts, CI-caught gaps, and a final round of corrections

Deployment was authorized and pursued immediately; three full-gate CI runs
were needed before a fourth clean set of corrections was committed (a
fifth run's result is recorded at the end of this report).

**Run 1** (`51671187334`) failed at the Python unit-test step:
`tests/test_wp25_content_audit.py` -- a pre-existing content-audit file
this WP's own local verification never touched (it was not among the
Exercise-11-scoped files WP73 edits) -- hardcoded every Exercise 1-12 page
as `book/chapters/chapter_NN/exercise_NN.ipynb`, read via `json.loads`.
Exercise 11 no longer has that file (it is `exercise_11.md` now, same as
Exercise 10's own `placeholder.md`). Fixed: `_title_of` and
`test_no_final_project_reference_in_any_exercise_1_to_12_page` both
special-case `n == 11` to read the `.md` file's first line instead;
`EXERCISE_TITLES[11]` itself needed no change (this notebook's own H1 was
never touched by WP73). Verified locally
(`tests.test_wp25_content_audit`, 11/11, plus the sibling
`test_wp19_content_audit`/`test_wp24_content_audit`/`test_wp35_content_audit`/
`test_placeholder_exercises` files, to rule out the same mistake
elsewhere -- none found) before pushing.

**Run 2** (`51750424362`) got to 1h18m -- past the Python unit tests,
Playwright widget-app suite, `jupyter-book build`, and `jupyter lite
build` -- and failed in the combined book+JupyterLite Playwright suite:
`interactive/e2e-book/warning-sweep.spec.ts` sweeps a **hardcoded**
`EXERCISES` list (not derived from `scripts/exercise_registry.py`) over
every exercise's JupyterLite notebook; it already excluded Exercise 10
(no Lite template) but still listed 11, which also has none now. The live
run failed waiting on "Python (Pyodide)" at
`/lite/notebooks/index.html?path=exercise_11.ipynb` -- a URL that no
longer exists. Fixed: removed `11` from the list, same reason `10` was
already absent. Checked the rest of `interactive/` for any other
hardcoded exercise-number list or Exercise-11/chapter-11 reference: only
`launch-buttons.spec.ts` remained, already correctly updated and already
verified with a real local Playwright run earlier in this WP.

**Run 3** (`51786266975`) was **cancelled by explicit instruction** at
54m (mid-run, cause unconfirmed -- cancellation was requested before any
new failure was diagnosed) to apply one final round of corrections before
redeploying. Cancellation confirmed: `gh run view 51786266975` showed
`status: cancelled` after the cancel request.

### Final corrections (this round)

1. **Section 1's dataset-description paragraph** replaced with the exact
   text requested, and the following sentence (the
   `haxby_rsa_patterns.manifest.json` documentation link) removed from
   that paragraph entirely. (The same link remains on `book/resources.md`,
   a different, intentional location -- only this notebook paragraph's own
   copy was in scope.)
2. **RDM grid-alignment fix, across every RDM figure in the notebook.**
   Replaced `imshow(...)` + a separate `add_cell_borders()` overlay
   (`axhline`/`axvline` drawn on top of the image) with a single new
   `draw_rdm()` helper built on `ax.pcolormesh(edges, edges, matrix,
   shading="flat", edgecolors="black", linewidth=0.6)`, explicit integer
   cell-boundary edges, and ticks centered on each cell -- the borders are
   now drawn by the same call that fills the cells, so there is no
   possible sub-pixel seam between a black line and its neighboring
   cell's color. Updated at all six RDM call sites: Section 2's neural RDM
   plot, Section 3's face-hypothesis example and "try your own grouping"
   widget, Section 4's correlation-vs-Euclidean widget (its cell-
   highlighting rectangles, unchanged otherwise, still land exactly on
   the new grid), Section 5.3's neural-vs-CNN comparison, and Section
   5.5's layer-comparison widget (both the 8-category and 7-category
   paths, confirmed visually -- see below). Category ordering, orientation,
   color scales/colorbars, and interactive highlighting are all
   unchanged; `add_cell_borders` itself is removed (no longer called
   anywhere).
3. **Section 5.2's embedding-matrix preview redesigned.** Previously: the
   first 40 images (in raw `IMAGE_PATHS` order), first 80 features, plain
   `imshow`, numeric "image index" y-ticks. Now: **five deterministically
   chosen images per category** (the first five of each category in
   `IMAGE_CATEGORIES` order -- unchanged from run to run), grouped by
   `CATEGORIES` order (still 40 rows, still the first 80 of 512
   features), a thin black horizontal line between each 5-row category
   group (no vertical/per-cell borders -- the heatmap stays continuous
   within a category, as specified), and each category's name centered at
   its group's vertical midpoint (row `5k + 2` for group `k`, the exact
   center of a 5-row block). Title, axis labels, and the colorbar are as
   specified. This is visualization-only: `embeddings`, `category_embeddings`,
   `cnn_rdm`, and every RSA correlation are still computed from the full
   663-image dataset, unchanged -- confirmed by the real-execution values
   below being identical to every prior round's.

### Verification (real, not simulated)

- `tests.test_exercise_11_notebook`: 24/24 pass.
- `tests.test_exercise_11_reference_execution` (real nilearn + real
  ResNet-18, dedicated environment): 10/10 pass -- every previously-
  measured value (`face_match_r` 0.2467, `animacy_match_r` 0.4459,
  `cnn_match_r` 0.4113, all four layers' 8-category RSA, the
  layer4/final-embedding numerical-agreement check) is **byte-for-byte
  unchanged**, confirming the grid/visualization changes touched no
  calculation.
- `scripts/generate_exercise_11_notebook.py --check`: both outputs match
  the generator.
- **Visual inspection of real rendered figures** (not just structural
  tests, per instruction): recaptured all prior screenshots plus a new
  `09_embedding_preview.png`, at 200 DPI, from the same real execution.
  Confirmed by eye: the neural RDM, the face-hypothesis model RDM, the
  neural-vs-CNN comparison, and the layer-comparison widget in **both**
  checkbox states (8x8 and 7x7) all show crisp, fully-aligned black grid
  lines with no color bleed at any boundary; the correlation-vs-Euclidean
  widget's red highlight rectangles still land exactly on the correct
  cell pair in both panels; the new embedding preview shows exactly five
  rows per category, correctly grouped, with centered category labels,
  black separators only between groups, and no borders within a group.
- The unfilled student notebook was re-run end to end (same `exec()`
  harness as every prior round): **0 errors across all 34 code cells**,
  including the redesigned Section 5.2 preview cell running correctly
  against the all-zero embeddings fallback.
- No full local repository test suite was run, per instruction -- only
  the directly-affected Exercise 11 checks above.

## Deployment

Deployment was authorized and completed. Five pushes to `main` in total;
the first three full-gate CI runs failed or were cancelled (see "Deployment
attempts, CI-caught gaps, and a final round of corrections" above for the
first three); the fourth run succeeded.

### Commit hashes

- `dd3773b` -- WP73: add work package (spec).
- `737ac39` -- WP73: Exercise 11 CNN/ResNet-18 embeddings, Colab migration,
  interactive layer comparison (main implementation).
- `3a95d21` -- WP73 fix: `test_wp25_content_audit.py`'s Exercise 11 `.md`
  page handling (CI-caught, run 1).
- `025a55d` -- WP73 fix: drop Exercise 11 from `warning-sweep.spec.ts`'s
  hardcoded exercise list (CI-caught, run 2).
- `eca3ac5` -- WP73: Section 1 wording, RDM grid-alignment fix
  (pcolormesh), and Section 5.2 embedding preview redesign (final
  correction round; this is the commit the successful deploy built from).

### CI run

Run [`51794173013`](https://github.com/yoavmp/ml-neuro-tutorials/actions/runs/51794173013)
-- `classify` selected `GATE: full` (manifest.json changed, as every prior
run in this WP did); `build-and-deploy` **succeeded** in 1h29m57s: every
Python unit test, the standalone widget-app Playwright suite,
`jupyter-book build`, the "fail on notebook execution errors" check,
`jupyter lite build`, and the combined book+JupyterLite Playwright suite
all passed, with no further failures beyond the two already fixed in runs
1 and 2.

gh-pages marker commit `3f84d78cd905ce709ed3cc1943f2e6c232a424da`
(`deploy: eca3ac539fe8aac73b96e79fe22f1ceda6ee2099` -- i.e. built from
`eca3ac5`, the final correction-round commit), confirmed via
`git log origin/gh-pages -1` after `git fetch origin gh-pages --depth=1`.

### Live verification (fetched the actual served bytes, not a local build)

- **Book transition/landing page**:
  https://yoavmp.github.io/ml-neuro-tutorials/chapters/chapter_11/exercise_11.html
  -- `HTTP/2 200`, `last-modified: Fri, 25 Dec 2026 15:14:08 GMT` (matches
  this deploy); contains the Colab link
  `colab.research.google.com/github/yoavmp/ml-neuro-tutorials/blob/main/book/downloads/chapter_11/exercise_11_portable.ipynb`.
- **Colab launch URL** (from that link): opens the portable notebook
  directly from the public `main` branch -- confirmed the target URL
  resolves (see portable notebook check below); a live, authenticated
  Colab session was not exercised (same disclosed limitation as every
  earlier round of this WP and as WP72's own precedent).
- **Downloadable portable notebook**:
  https://raw.githubusercontent.com/yoavmp/ml-neuro-tutorials/main/book/downloads/chapter_11/exercise_11_portable.ipynb
  -- `HTTP/2 200`; downloaded and inspected directly (not assumed from the
  local build): contains `draw_rdm`/`pcolormesh` (the grid-alignment fix),
  the "five images per category" preview title, the "Include scrambled
  images" checkbox, **no** `MDS(`/`make_mds` anywhere, and **no**
  `haxby_rsa_patterns.manifest.json` link in Section 1 (confirms the
  Section 1 wording fix reached the live file too) -- 89 cells total.

## Final WP status: COMPLETE AND DEPLOYED

All three final-round corrections (Section 1 wording, RDM grid-alignment
pcolormesh fix, Section 5.2 embedding preview redesign), the full CNN/
ResNet-18 embeddings redesign, the Colab migration, the Section 5.6
fairness fix, the layer-widget robustness fix, and the "Include scrambled
images" checkbox are all live on `main` and published. The Desktop review
folder (`~/Desktop/wp73_exercise_11_review/`) holds the same final
notebooks and screenshots for your own reference. No further review
checkpoint was required, per instruction; this report and its exact
changelog are the complete record of what shipped.
