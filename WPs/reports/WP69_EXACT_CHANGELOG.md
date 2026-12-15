# WP69 — Exact changelog

`scripts/generate_exercise_10_deep_learning_notebook.py` grew from 1,289 to
~1,780 lines (`git diff --stat`: +1,054/-342 across the 4 changed files
overall). The two notebook files are derived mechanically from the
generator (`--write`, never hand-edited) and are not quoted line-by-line
here beyond representative excerpts, per WP66/WP68's own changelog
convention. This document quotes every logically distinct change to the
generator and the test file.

## scripts/generate_exercise_10_deep_learning_notebook.py

### Module docstring and constants

Added a `**WP69 revision:**` paragraph describing the new architecture and
comparison section; bumped `TEMPLATE_VERSION = 1` -> `2`.

**Before:**
```python
BATCH_SIZE = 64
HIDDEN_1 = 128
HIDDEN_2 = 32
LEARNING_RATE = 1e-3
WEIGHT_DECAY = 1e-4
MAX_EPOCHS = 50
PATIENCE = 8
TORCH_SEED = 42
LOGREG_C = 0.003
```

**After:**
```python
BATCH_SIZE = 64

HIDDEN_1 = 64
HIDDEN_2 = 32
DROPOUT = 0.5
LEARNING_RATE = 3e-4
WEIGHT_DECAY = 1e-2
MAX_EPOCHS = 50
PATIENCE = 8
MIN_DELTA = 1e-4
TORCH_SEED = 42
LOGREG_C = 0.003

COMPARISON_ARCHS = [("small", 8, 4), ("medium", HIDDEN_1, HIDDEN_2), ("large", 512, 128)]
```

### Hidden setup cell (`SETUP_SOURCE_TEMPLATE`)

Added `import time`; added `torch.set_num_threads(1)` guidance lives in
Section 1's code cell, not here. New helpers added (all referenced by name
in the change list below; full bodies in the file):

- Color constants: `_COLOR_TRAIN`, `_COLOR_VAL`, `_COLOR_SMALL`,
  `_COLOR_MEDIUM`, `_COLOR_LARGE`, `_COLOR_DUMMY`, `_COLOR_LOGREG`,
  `_COLOR_NETWORK`, `_ARCH_COLORS`.
- `plot_training_curves(...)` -- replaces the old single-axes
  `plot_learning_curves(...)` (removed) with a 2-panel loss/accuracy figure
  (patience-window shading, best-epoch marker, stop marker, 50%-chance
  line).
- `plot_confusion_matrices(...)` -- new, row of confusion matrices with a
  shared color scale.
- `plot_final_comparison_bar(...)` -- new, extracted from what was
  previously inline plotting code in Section 5 (now Section 6), with
  numeric bar annotations and a consistent per-model color map.
- `parameter_table(...)` -- new.
- `illustrate_dropout(...)` -- new.
- `run_comparison_architecture(...)` -- new (the Section 5 training
  helper).
- `architecture_diagram(...)`, `plot_comparison_grid(...)`,
  `plot_direct_comparison(...)`, `plot_capacity_bars(...)`,
  `comparison_summary_tables(...)` -- new (Section 5's four figures + two
  tables).

`confusion_counts` and `classification_report_row` are unchanged.

### Title and overview

**Before:** 6 numbered items ending in "6. answer questions...".
**After:** 7 numbered items --
```
3. define a small fully connected network, with dropout, and count its parameters
...
5. compare how smaller and larger versions of the same network behave
6. evaluate the trained network once on the test set and compare it with a baseline
7. answer questions about what the network is doing and why certain choices matter
```

### Section 1

Added to the torch-import cell, after `import torch.nn as nn`:
```python
torch.set_num_threads(1)
```
with an explanatory comment (quoted in the notebook itself, see
Section 1's cell `wp58-103-install-torch`).

### Section 2

- New cell `wp58-206b-imports`: `from torch.utils.data import TensorDataset, DataLoader`.
- Blank `wp58-207-tensors-blank`: every `torch.utils.data.TensorDataset`/
  `torch.utils.data.DataLoader` reference shortened to the bare, now-imported
  name (both student placeholder and reference solution).
- New cells `wp58-208b-eval-loader-intro` (md) and `wp58-208c-eval-loader`
  (code): `train_eval_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=False)`.

### Section 3

**Before** (blank `wp58-303-model-blank`, reference):
```python
class AutismClassifierNet(nn.Module):
    def __init__(self, input_dim, hidden1, hidden2):
        super().__init__()
        self.fc1 = nn.Linear(input_dim, hidden1)
        self.act1 = nn.ReLU()
        self.fc2 = nn.Linear(hidden1, hidden2)
        self.act2 = nn.ReLU()
        self.fc3 = nn.Linear(hidden2, 1)

    def forward(self, x):
        x = self.act1(self.fc1(x))
        x = self.act2(self.fc2(x))
        return self.fc3(x)
```

**After:**
```python
class AutismClassifierNet(nn.Module):
    def __init__(self, input_dim, hidden1, hidden2, dropout_p=0.5):
        super().__init__()
        self.fc1 = nn.Linear(input_dim, hidden1)
        self.act1 = nn.ReLU()
        self.drop1 = nn.Dropout(dropout_p)
        self.fc2 = nn.Linear(hidden1, hidden2)
        self.act2 = nn.ReLU()
        self.drop2 = nn.Dropout(dropout_p)
        self.fc3 = nn.Linear(hidden2, 1)

    def forward(self, x):
        x = self.drop1(self.act1(self.fc1(x)))
        x = self.drop2(self.act2(self.fc2(x)))
        return self.fc3(x)
```

(Student blank mirrors this with `...` placeholders for `fc1`/`fc2`/`fc3`
and the three `forward` lines; `drop1`/`drop2` are provided, not blank.)

New cells after the model CHECK cell: `wp58-304b-dropout-explain` (md),
`wp58-304c-illustrate-label` + `wp58-304d-dropout-figure` (the dropout
illustration), `wp58-305-paramcount-intro` (md) + `wp58-306-paramcount-table`
(code, `parameter_table(...)` + totals).

### Section 4

- Intro text (`wp58-402-loop-intro`): updated `model.train()`/`model.eval()`
  sentence from "this model has neither [dropout/batchnorm], but setting
  the mode explicitly is good practice" to "with dropout now part of this
  network, that switch changes what the network actually computes, not
  just a formality."
- `train_one_epoch`/`evaluate` blank (`wp58-403-loop-blank`): **unchanged**.
- Training-run cell (`wp58-406-train-run`): rewritten --

**Before** (excerpt):
```python
HIDDEN_1 = 128
HIDDEN_2 = 32
...
model = AutismClassifierNet(X_train_t.shape[1], HIDDEN_1, HIDDEN_2)
...
for epoch in range(MAX_EPOCHS):
    train_loss = train_one_epoch(model, train_loader, optimizer, loss_fn)
    val_loss, _, _ = evaluate(model, val_loader, loss_fn)
    train_losses.append(train_loss)
    val_losses.append(val_loss)

    if val_loss < best_val_loss - 1e-4:
        ...
```

**After** (excerpt):
```python
HIDDEN_1 = 64
HIDDEN_2 = 32
DROPOUT = 0.5
...
MIN_DELTA = 0.0001
...
model = AutismClassifierNet(X_train_t.shape[1], HIDDEN_1, HIDDEN_2, DROPOUT)
...
_train_generator = torch.Generator()
_train_generator.manual_seed(42)
train_loader_seeded = torch.utils.data.DataLoader(
    train_dataset, batch_size=BATCH_SIZE, shuffle=True, generator=_train_generator
)

train_losses, val_losses = [], []
train_accs, val_accs = [], []
...
stopped_epoch = None

for epoch in range(MAX_EPOCHS):
    train_one_epoch(model, train_loader_seeded, optimizer, loss_fn)
    train_loss, train_probs, train_targets = evaluate(model, train_eval_loader, loss_fn)
    val_loss, val_probs, val_targets = evaluate(model, val_loader, loss_fn)
    train_losses.append(train_loss)
    val_losses.append(val_loss)
    train_accs.append(float(((train_probs >= 0.5) == train_targets).mean()))
    val_accs.append(float(((val_probs >= 0.5) == val_targets).mean()))

    if val_loss < best_val_loss - MIN_DELTA:
        ...
```

- Plot cell (`wp58-407-plot-curves`): replaced the single-axes
  `plot_learning_curves`/`plt.show()` call with
  `plot_training_curves(...)` (2 panels) plus the printed checkpoint
  summary (epochs completed / best epoch / best val loss / train+val
  accuracy at best epoch / generalization gap in points).
- New markdown cell `wp58-407b-loss-vs-acc-note` ("why doesn't the
  lowest-loss epoch always have the highest accuracy?").
- CHECK cell (`wp58-408-train-check`): `min(val_losses) != best_val_loss`
  -> `min(val_losses) < best_val_loss - MIN_DELTA`.

### New Section 5 ("Does a Larger Network Perform Better?")

Entirely new `_section_5()` (14 cells): capacity/underfitting/overfitting
intro with a predict-first prompt, architecture table, a hidden helper cell
(`run_three_architectures`, calling `run_comparison_architecture` once per
`COMPARISON_ARCHS` entry with progress printing), a short visible
training-execution cell, Figures 1-4 (one ILLUSTRATE label + code cell
each), the two-part summary table, an interpretation markdown block, and
two new questions (`q-overfitting-evidence`, `q-training-loss-
generalization`) added to `_QUESTIONS`.

### Section 6 (was Section 5)

- Intro (`wp58-602-eval-intro`): added a sentence explaining the medium
  network was chosen in advance and small/large are not test-evaluated.
- Bar-chart cell (`wp58-604-compare-plot`): inline plotting code replaced
  with a call to `plot_final_comparison_bar(comparison_table, _final_colors)`.
- New cells `wp58-604a-confusion-label` + `wp58-605-confusion`
  (`plot_confusion_matrices(...)`).
- `wp58-606-honest-reading`: added a paragraph on why the dummy classifier
  can exceed 50% accuracy while having exactly 50% balanced accuracy.

### Section 7 (was Section 6)

Unchanged content; only the header (`## 6.` -> `## 7.`) and its position in
the file moved (after the new Section 5 and renumbered Section 6).

### `build_cells`

**Before:**
```python
cells.extend(_section_5())
cells.extend(_section_6())
```

**After:**
```python
cells.extend(_section_5())   # new: "Does a Larger Network Perform Better?"
cells.extend(_section_6())   # was _section_5(): Final Evaluation and Comparison
cells.extend(_section_7())   # was _section_6(): Interpretation and Limits
```

## tests/test_exercise_10_deep_learning_notebook.py

```diff
 QUESTION_IDS = {
     "q-tensor-shape", "q-logits-loss", "q-gradient-update",
     "q-train-only-scaling", "q-overfitting-earlystop", "q-test-set-choices",
+    "q-overfitting-evidence", "q-training-loss-generalization",
 }

 SECTION_TITLES = [
     "## 1. Setup and the Task",
     "## 2. Hold-Out Design and Tensors",
     "## 3. Build a Fully Connected Network",
     "## 4. Train and Validate",
-    "## 5. Final Evaluation and Comparison",
-    "## 6. Interpretation and Limits",
+    "## 5. Does a Larger Network Perform Better?",
+    "## 6. Final Evaluation and Comparison",
+    "## 7. Interpretation and Limits",
 ]

 SOLUTION_PHRASES = [
     "torch.tensor(X_train_s, dtype=torch.float32)",
-    "torch.utils.data.TensorDataset(X_train_t, y_train_t)",
-    "torch.utils.data.DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)",
+    "TensorDataset(X_train_t, y_train_t)",
+    "DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)",
     "nn.Linear(input_dim, hidden1)",
     "nn.Linear(hidden1, hidden2)",
-    "self.act1(self.fc1(x))",
-    "self.act2(self.fc2(x))",
+    "self.drop1(self.act1(self.fc1(x)))",
+    "self.drop2(self.act2(self.fc2(x)))",
     "return self.fc3(x)",
     ...
 ]
```

- `test_what_this_notebook_covers_has_six_numbered_items_matching_sections`
  renamed to `..._has_seven_numbered_items_matching_sections`, asserting 7.
- `test_architecture_parenthesis_is_short`: `"(128 units, then 32 units)"`
  -> `"(64 units, then 32 units)"`.
- `test_six_show_question_calls_present` renamed to
  `test_eight_show_question_calls_present`.

## Bugs found and fixed during development

- `test_no_engineering_vocabulary_leaks_to_student_text` failed once:
  the word "schematic" (a function named `architecture_schematic`, used in
  a visible Figure-1 cell, plus a docstring) contains the substring
  "schema", one of the test's blocked engineering-vocabulary terms. Not a
  real leak (ordinary English word, not the course's internal "schema"
  jargon), but renamed to `architecture_diagram` / "diagram" throughout to
  avoid relying on that distinction.
- Figure 4 panel A's top parameter-count label sat right at the plot's top
  edge (log-scale auto-margin too tight); added
  `axes[0].set_ylim(top=max(params) * 2.2)`.
- Figure 3's explanatory annotation initially overlapped the "large"
  curve's early values; moved from top-left to bottom-left of the panel.

Both figure fixes were caught by visually reviewing the executed
notebook's output images, not by the automated test suite (which does not
execute a kernel).
