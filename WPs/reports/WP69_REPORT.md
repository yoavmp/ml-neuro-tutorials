# WP69 Report — Exercise 10: Architecture, Regularization and Model Comparison

Branch: `feature/wp69-exercise10-architecture-comparison`. See
`WPs/WP69_EXERCISE_10_ARCHITECTURE_REGULARIZATION_COMPARISON.md` for the
full work order.

**Update:** approved, merged into `main` (via `feature/wp70-ci-exercise-registry`,
which also fixed Exercise 10's CI classification -- see
`WPs/reports/WP70_REPORT.md`), and deployed. Deployed SHA
`432b3c9aae46f17cfcd7aa21a6ca17e24ceb8c2d`; full deployment and live
verification evidence in WP70's own report, since both shipped together in
one push.

## Summary of changes

`scripts/generate_exercise_10_deep_learning_notebook.py` was substantially
revised (TEMPLATE_VERSION 1 -> 2) and regenerates both
`book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb`
(student) and
`scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb`
(instructor-solved, via the existing `--student`/`--reference` generator
modes). `tests/test_exercise_10_deep_learning_notebook.py` was updated to
match. No other exercise, shared component, or site file was touched (see
**Changed files** below).

### Section-by-section summary

- **Opening ("What this notebook covers")**: now 7 numbered items (was 6),
  matching the new section count.
- **Section 1 (Setup and the Task)**: unchanged except
  `torch.set_num_threads(1)` added to the PyTorch-import cell (these
  networks are tiny; one thread avoids threading overhead -- see
  **Runtime** below).
- **Section 2 (Hold-Out Design and Tensors)**: `from torch.utils.data
  import TensorDataset, DataLoader` now provided in advance (the existing
  tensors/DataLoader blank uses the bare names instead of
  `torch.utils.data.X`); a new, fully implemented `train_eval_loader` cell
  (unshuffled, same training rows/batch size) follows the blank's CHECK
  cell, with a short explanation of why an unshuffled evaluation loader is
  needed once the network has dropout.
- **Section 3 (Build a Fully Connected Network)**: the architecture is now
  configuration C from the exploratory report --
  `Linear(1440,64) -> ReLU -> Dropout(0.5) -> Linear(64,32) -> ReLU ->
  Dropout(0.5) -> Linear(32,1)`, `dropout_p=0.5` constructor argument,
  `Dropout` instances provided, applied in the (still-blank) `forward`.
  Added: a dropout explanation (random zeroing, why it may help,
  `model.train()`/`model.eval()`, why evaluation disables it) with a
  programmatically generated illustration (`illustrate_dropout`, crossed-out
  inactive units during training vs. all-active during evaluation); a
  parameter-count demonstration (`parameter_table`) showing per-layer
  weights/biases/parameters, the formula, the total, and training
  participant count.
- **Section 4 (Train and Validate)**: hyperparameters updated to
  `HIDDEN_1=64, HIDDEN_2=32, DROPOUT=0.5, LEARNING_RATE=0.0003,
  WEIGHT_DECAY=0.01, MAX_EPOCHS=50, PATIENCE=8, MIN_DELTA=0.0001`; brief
  explanations of learning rate, weight decay, and patience added to the
  training-cell intro. `train_one_epoch`/`evaluate` and their four YOUR
  CODE blanks are **unchanged**. The orchestration cell now evaluates both
  `train_eval_loader` and `val_loader` in eval mode on the same
  end-of-epoch weights every epoch (replacing the old train-mode running
  loss) and tracks train/val accuracy; a dedicated, explicitly seeded
  `torch.Generator()` now drives the training DataLoader's shuffling
  (previously implicit/ambient). The single learning-curve figure is
  replaced by a two-panel figure (loss with a shaded patience window, best-
  epoch marker, and stop marker; accuracy with a labeled 50% line) plus a
  printed checkpoint summary and a short note on why the lowest-loss epoch
  need not have the highest accuracy. The CHECK cell's `best_val_loss`
  comparison now tolerates `MIN_DELTA`.
- **New Section 5 ("Does a Larger Network Perform Better?")**: a fully
  implemented, mandatory ILLUSTRATE section (no new YOUR CODE blanks)
  comparing small `[8,4]`, medium `[64,32]`, and large `[512,128]` networks
  at identical hyperparameters, seed, and 50 full epochs (never stopped
  early). The training loop (`run_comparison_architecture`, in the hidden
  setup cell) resets seeds per architecture and builds a dedicated,
  identically seeded DataLoader generator -- the same recipe the main
  training cell now uses -- so the medium run reproduces the main run's
  trajectory exactly (verified bit-for-bit; see **Verification** below).
  Four figures (architecture diagram; 2x3 learning-curve grid with shared
  per-row axis limits; a zoomed direct validation-loss/accuracy overlay; three
  capacity bar charts) plus a two-part summary table (best-epoch metrics
  vs. final-epoch metrics + runtime), an interpretation discussion, and two
  new checked questions (`q-overfitting-evidence`,
  `q-training-loss-generalization`).
- **Section 6 (was Section 5, Final Evaluation and Comparison)**: unchanged
  dummy/logreg/network test-set comparison (medium network only -- small
  and large are never evaluated on the test set, with a sentence explaining
  why); the bar chart now has numeric annotations and consistent
  model-identity colors; a new row of three confusion matrices (shared
  class ordering/color scale, actual counts); a new explanation of why the
  dummy classifier can exceed 50% accuracy while having exactly 50%
  balanced accuracy.
- **Section 7 (was Section 6, Interpretation and Limits)**: unchanged --
  all six original questions preserved verbatim (their premises were
  re-checked against the new architecture/hyperparameters and remain
  accurate, e.g. the overfitting-early-stopping question's "train loss
  falls, val loss falls then rises" premise matches the new network's
  actual behavior).

### Consistent colors across every figure

Defined once in the hidden setup cell and reused everywhere: training =
blue, validation = orange; small/medium/large architectures = aqua/
violet/red (the trained network's own final bar/confusion-matrix color is
the same violet as "medium," since it is the same network); dummy = gray,
logistic regression = yellow.

## Verification

### Automated tests

```
.venv/bin/python -m unittest tests.test_exercise_10_deep_learning_notebook
# Ran 31 tests in 0.158s -- OK
.venv/bin/python -m unittest tests.test_exercise_10_notebook   # legacy Exercise 10, untouched
# Ran 20 tests in 0.067s -- OK
```

One test failure was found and fixed during development:
`test_no_engineering_vocabulary_leaks_to_student_text` flagged the
substring `"schema"` inside the word "schematic" (used in a hidden-cell
docstring and a function name, `architecture_schematic`). Renamed to
`architecture_diagram` / "diagram" throughout -- not a real vocabulary
leak, just a substring collision, but the fix avoids relying on that
distinction.

### Fresh-kernel execution (solved/reference notebook)

Executed via `nbclient` in a temporary directory outside the repo (network
required, same approach as `scripts/smoke_portable_notebook.py`), fresh
Python 3.12 virtualenv, `torch==2.2.2`, `numpy==1.26.4`,
`scikit-learn==1.10.0`. **Zero errors across all 88 cells**, three
independent full runs (to check for flakiness): total wall time 202.3s,
85.5s, and 136.6s (dominated by the ~10MB ABIDE-II download each time; no
caching was used between runs to keep the check honest -- actual compute
is seconds, see below).

**Actual seed-42 results** (not manipulated to match the exploratory
report's reference expectations, per the work order):

| Metric | Main run (Section 4) |
|---|---|
| Epochs completed | 27 (early stopping triggered) |
| Selected best epoch | 19 |
| Best validation BCE | 0.6653 |
| Training accuracy at best epoch | 88.2% |
| Validation accuracy at best epoch | 61.2% |
| Generalization gap (accuracy) | 27.0 points |

| Architecture | Params | Best epoch | Best val. BCE | Val. acc at best | Stopped-if-patience-applied | 50-epoch train time |
|---|---|---|---|---|---|---|
| Small `[8,4]` | 11,569 | 45 | 0.6733 | 62.7% | 44 | 1.1-1.2s |
| Medium `[64,32]` | 94,337 | 19 | 0.6653 | 61.2% | 27 | 1.4s |
| Large `[512,128]` | 803,585 | 4 | 0.6784 | 60.7% | 12 | 4.3-4.7s |

The work order's own "reference expectations" were small ~36-40, medium
~13-15, large ~4-5 (drawn from an earlier, informal single-seed script
using a different, non-shipping helper module during the exploratory
phase). The actual shipped notebook's numbers (45 / 19 / 4) land in the
same qualitative pattern -- large overfits almost immediately, small is
far more gradual, medium is in between -- but differ quantitatively, as
expected: the reference expectations came from different code, not this
notebook's exact implementation. **No seed or setting was changed to force
closer agreement**, per the work order's explicit instruction.

Final test-set comparison (medium network, evaluated once):

| Model | Accuracy | Balanced accuracy | ROC-AUC |
|---|---|---|---|
| Dummy (majority class) | 53.7% | 50.0% | 0.500 |
| Logistic regression (C=0.003) | 55.2% | 54.7% | 0.601 |
| Neural network (medium) | 57.2% | 56.5% | 0.610 |

Total comparison-section training time for all three architectures
combined: **~6.8-7.3 seconds** (well under the work order's 60-second
concern threshold, and under the ~10-13s single-thread reference
benchmark) -- `torch.set_num_threads(1)` plus these networks' small size
account for the headroom.

### Reproducibility: medium comparison run vs. the main training run

Injected an extra verification cell comparing `train_losses`/`val_losses`/
`train_accs`/`val_accs` from the main run against
`comparison_results["medium"]` element-wise, for all 27 epochs the main
run actually completed:

```
train_loss exact match: True
val_loss exact match: True
train_acc exact match: True
val_acc exact match: True
main best_epoch: 19   medium comparison best_epoch: 19
max abs diff train_loss: 0.0
max abs diff val_loss: 0.0
```

**Bit-exact**, confirming the dedicated-seeded-generator reproducibility
strategy works as specified: the medium network's trajectory in Section 5
is identical to the main network's trajectory in Section 4, for every
epoch up through the main run's own early-stopping point.

### Other checks performed

- Parameter count: the live cell prints `Total trainable parameters:
  94,337` -- matches the work order's stated expectation exactly
  (92,224 + 2,080 + 33).
- Dropout is active during `model.train()` (Section 4's training loop uses
  it) and inactive during `model.eval()` (every `evaluate()` call);
  verified by inspecting `nn.Dropout`'s own `training` flag behavior
  through `model.train()`/`model.eval()` calls already exercised by the
  existing `train_one_epoch`/`evaluate` functions (unchanged).
- Best-weight restoration: `model.load_state_dict(best_state)` runs after
  the loop; `wp58-408-train-check`'s CHECK cell passed.
- Section 5 never reads or modifies `model`, `train_losses`, `val_losses`,
  `train_accs`, `val_accs`, `best_epoch`, `best_val_loss`, or `optimizer`
  from Section 4 -- `run_comparison_architecture` builds entirely local
  variables; confirmed by the reproducibility check above (the main run's
  own variables were untouched after Section 5 executed, since the
  comparison ran *after* Section 4 in-order and the diff above used the
  main run's original values).
- No test-set variable (`X_test_t`, `y_test_t`, `X_test_s`, `y_test`) is
  referenced anywhere in Section 5's code (hidden helper or visible cells);
  confirmed by reading the generator source (the only place `X_test`-family
  names appear is Section 2's split cell and Section 6's final evaluation).
- Student and reference notebooks stay synchronized by construction (one
  shared cell list rendered twice); `test_student_and_reference_share_identical_scaffold`
  passed, confirming the only cells that differ between the two are the
  three YOUR CODE blanks (tensors, model, training loop) -- unchanged from
  before this WP.
- `test_reference_blanks_contain_the_real_solution`: passed -- the solved
  notebook has no `...`/`YOUR CODE HERE` remaining.
- Interactive questions: all 8 `show_question(...)` calls present (6
  original + 2 new), `correct_index` never appears outside the hidden
  setup cell (shuffled per-question, same mechanism as before).

## Deviations and decisions

- **Dedicated DataLoader generator in the main training cell.** The work
  order's Section 2 instructions say to retain the existing YOUR CODE
  assignment for creating DataLoaders "as is" -- that blank is unchanged
  (plain `shuffle=True`, no generator). The *orchestration* cell in
  Section 4 (always fully implemented, never a blank) now builds its own
  `train_loader_seeded` with an explicit, dedicated `torch.Generator()`
  for the actual training loop, so that recipe can be exactly reused by
  Section 5's comparison helper -- this is what makes the "medium
  reproduces the main run" guarantee exact rather than incidental. The
  original blank's `train_loader` (ambient/implicit shuffling) is kept for
  Section 2's own CHECK cell, where only its shape/dtype matter.
- **Figure 2's shared axis range vs. "keep differences visible."** Figure 2
  deliberately uses identical, shared loss/accuracy axis limits across all
  three columns (as the work order specifies), which compresses the
  small/medium networks' loss differences since the large network's loss is
  much higher. Figure 3 is the dedicated "zoomed, differences visible" view
  (work order's own wording for Figure 3) -- its y-range is set from the
  small+medium data only, with a text note that the large network's curve
  may extend beyond the panel (see Figure 2 for its full scale). This
  reconciles the two figures' different, explicitly stated jobs.
- **Figure 4's bars start at an honest baseline** (0 for panels B/C, the
  log scale's natural floor for panel A) rather than a truncated range --
  per the work order's "not visually exaggerated" instruction, truncating a
  bar axis would be the exaggeration, not the fix.
- **94,337-parameter fact stated via the live cell's own output**, not
  hardcoded into markdown prose, consistent with "do not hardcode
  performance values" -- though the work order explicitly expects this
  number as a structural (not stochastic) fact, the notebook itself never
  asserts it in prose; only the live computation does.

## Runtime and classroom usability

- Comparison-section-only compute: ~6.8-7.3s for all three architectures'
  full 50 epochs combined (well under the 60s concern threshold).
- Full end-to-end solved-notebook execution (data download + everything):
  85-202s depending on network conditions on this machine; the ABIDE-II
  download (~10MB, one-time per kernel) dominates that range, not model
  training.
- `torch.set_num_threads(1)` added per the work order's thread-count
  guidance; these networks are small enough that extra threads add
  overhead rather than speed.
- Progress printed per architecture only (`Training small network
  (1/3)...` etc.), no per-epoch output, per the work order.

## Remaining concerns / open items for author review

- Figure 3's small explanatory annotation sits close to the bottom markers
  in some runs (cosmetic; text remains legible, muted gray, does not
  obscure the curves).
- The final test-set comparison (this run) has the network narrowly ahead
  of logistic regression (57.2% vs. 55.2% accuracy, 0.610 vs. 0.601
  ROC-AUC) -- a different outcome from the exploratory report's broader,
  many-seed CV finding that logistic regression is, if anything, slightly
  ahead on average. Both are correct and expected: this notebook reports
  one seed's one test-set draw, honestly, exactly as its own text already
  cautions ("do not expect the network to beat the baseline... report
  whatever `comparison_table` actually shows").
- Comparison-architecture best-epoch numbers (45/19/4) differ from the
  work order's own stated reference expectations (36-40/13-15/4-5); see
  **Verification** above for why, and confirmation that nothing was
  manipulated to close that gap.

## Changed files

```
 M book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb
 M scripts/generate_exercise_10_deep_learning_notebook.py
 M scripts/reference_notebooks/exercise_10_deep_learning_reference.ipynb
 M tests/test_exercise_10_deep_learning_notebook.py
 A WPs/WP69_EXERCISE_10_ARCHITECTURE_REGULARIZATION_COMPARISON.md
 A WPs/reports/WP69_REPORT.md
 A WPs/reports/WP69_EXACT_CHANGELOG.md
```

No other exercise, shared data/config module, or site file was touched.
`exploratory/exercise_10_architecture_search/` (the prior session's
architecture-search sandbox, including this WP's ad hoc verification
scripts `run_reference_notebook.py`, `verify_reproducibility.py`,
`extract_outputs.py`, and the extracted figure PNGs) remains untracked and
out of scope for this WP's commits.

## Completion boundary

Not merged, not pushed, no CI triggered, nothing deployed. Branch
`feature/wp69-exercise10-architecture-comparison` is ready for author
review of the notebooks and figures.
