# WP69 — Exercise 10: Deep Learning — Architecture, Regularization and Model Comparison

## Status and scope

Update Exercise 10 ("Deep Learning") based on the completed exploratory
architecture analysis in `exploratory/exercise_10_architecture_search/`
(see `REPORT.md` and `EXECUTIVE_SUMMARY.md` there). Implemented on a new
feature branch from `main`. **Do not merge, push, trigger a workflow,
publish, or deploy** -- the author wants to review the resulting notebooks
and comparison figures first.

The exercise is taught during approximately 30 minutes of live coding; the
instructor completes the YOUR CODE sections together with the students.
Preserve the existing coding assignments. Keep all additional experiments
and visualization code fully implemented and ready to run.

Read the existing notebook
(`book/downloads/chapter_10/exercise_10_deep_learning_portable.ipynb`) and
the exploratory `REPORT.md` before making changes. Follow the existing
generator (`scripts/generate_exercise_10_deep_learning_notebook.py`,
WP58/WP59 conventions) and `NOTEBOOK_AUTHORING_STANDARDS.md`.

## Requirements (verbatim from the author's work order)

### General requirements

- Preserve the existing visual language, activity labels, widgets,
  automated checks and notebook styling.
- Preserve compatibility with Google Colab and local Jupyter.
- Preserve the existing dataset, preprocessing, participant splits, random
  seed and baseline models.
- Keep explanations concise, intuitive and suitable for undergraduate
  neuroscience students encountering PyTorch for the first time.
- Avoid unnecessary mathematical or implementation complexity.
- Do not introduce additional datasets or feature engineering.
- Update all affected explanations, section numbers, references, checks
  and introductory learning objectives.

### Setup and data preparation

Keep the existing setup, ABIDE-II dataset, train/validation/test split,
imputation and standardization unchanged. Retain the existing YOUR CODE
assignment for converting NumPy arrays into float32 tensors, reshaping
labels into column vectors, creating TensorDatasets, and creating training
and validation DataLoaders. Provide `from torch.utils.data import
TensorDataset, DataLoader` in advance. Add a fully implemented, unshuffled
training evaluation DataLoader named `train_eval_loader`, using the
existing training dataset and batch size, placed after the corresponding
student assignment, with a brief explanation of why it is useful.

### Network architecture

Replace the original architecture with configuration C from the
exploratory report: `Linear(1440, 64) -> ReLU -> Dropout(0.5) ->
Linear(64, 32) -> ReLU -> Dropout(0.5) -> Linear(32, 1)`. Keep the
implementation as a custom `nn.Module` with an explicit `__init__` and
`forward` (not `nn.Sequential`). Preserve the existing YOUR CODE blanks for
the linear layers and forward pass; provide the Dropout layer definitions
in advance, with students applying them in the forward pass. Dropout
probability is a constructor argument with default `0.5`. Output stays a
raw logit.

Add a short explanation of dropout (random zeroing during training, why
this may reduce reliance on particular hidden units, `model.train()` vs.
`model.eval()`, why dropout is disabled during evaluation) with a small,
programmatically generated matplotlib illustration of the same network
during training and evaluation, with some hidden units visually inactive
during training.

Add a parameter-count demonstration after the model definition and its
check: layer name, input/output dimension, weights, biases, total
trainable parameters, plus total parameter count and number of training
participants, and the formula `parameters = (input units x output units) +
output units`. Note that parameter count alone does not determine
generalization.

### Training and evaluation

Preserve `train_one_epoch`/`evaluate` and their four YOUR CODE blanks. New
hyperparameters: `HIDDEN_1=64, HIDDEN_2=32, LEARNING_RATE=0.0003,
WEIGHT_DECAY=0.01, DROPOUT=0.5, MAX_EPOCHS=50, PATIENCE=8,
MIN_DELTA=0.0001, BATCH_SIZE=64, LOGREG_C=0.003, SEED=42`. Adam +
`BCEWithLogitsLoss`. Short explanations of learning rate, weight decay and
patience where introduced.

Learning-curve calculation change: with dropout, the previous
mid-epoch/train-mode running loss is no longer comparable to validation
loss. For every epoch: `train_one_epoch` updates the network, then
`evaluate` is called on `train_eval_loader` and on `val_loader` (both in
eval mode, same end-of-epoch weights), storing both losses plus train/val
accuracy; early stopping still uses validation BCE loss. Restore best
weights after early stopping. Update the automated checks for the new
implementation, accounting for `MIN_DELTA` when checking the selected
checkpoint.

### Main training visualization

Two side-by-side panels: (A) loss -- training/validation BCE vs. epoch,
dashed line + marker at the selected best epoch, the early-stopping
patience interval, and the stopping epoch if triggered; (B) accuracy --
training/validation accuracy (%) vs. epoch, same checkpoint line, a labeled
50% reference line. Consistent colors across all notebook figures. Print
epochs completed, selected best epoch, best validation loss, train/val
accuracy at the selected epoch, and the accuracy generalization gap in
percentage points. Briefly explain why the lowest-val-loss epoch need not
have the highest validation accuracy.

### New section -- "Does a larger network perform better?"

Placed after the main training visualization, before final test-set
evaluation. Mandatory ILLUSTRATE section, fully implemented, no new YOUR
CODE blanks. Intro on capacity/underfitting/overfitting/generalization;
ask students to predict the winner first.

Compare three networks (small `[8,4]`, medium `[64,32]`, large `[512,128]`)
using the same `AutismClassifierNet` class students completed, identical
other settings (lr=0.0003, wd=0.01, dropout=0.5, batch=64, Adam,
BCEWithLogitsLoss, seed=42, 50 epochs). Reset random seeds separately
before each model; use a dedicated, identically seeded DataLoader generator
for identical batch ordering across architectures, and the same
reproducibility strategy as the main network so the medium model's
trajectory matches the main run until early stopping. Train all three for
the full 50 epochs (no early termination) and retrospectively identify the
epoch of minimum validation loss, the early-stopping-selected checkpoint,
and the epoch at which early stopping would have terminated training.
Fresh model/optimizer instances; never modify the main trained model or its
state; never touch the test set. Comparison implementation lives in a
collapsed helper cell; the visible execution cell stays short.

Four dynamically generated figures (never hardcode the exploratory
report's numbers): (1) compact architecture schematic with parameter
counts, representative neurons only; (2) 2x3 learning-curve grid (small /
medium / large columns, loss/accuracy rows) with identical axis limits per
row, shared 1-50 epoch range, dashed best-epoch line + marker, one shared
legend; (3) direct validation-loss/accuracy overlay of all three
architectures without the training curves dominating the scale; (4) three
compact bar charts (log-scale parameter count, minimum validation BCE,
epoch of minimum validation BCE) with numeric labels and honest,
non-exaggerated scales. Plus a comparison summary table (split into two if
needed for Colab width) distinguishing best-epoch metrics from epoch-50
metrics, including validation ROC-AUC and training runtime.

Interpretation text (why a larger network can reach lower training loss
without better validation performance, why a flat validation curve isn't
automatically good generalization, why early stopping helps, why the
optimal epoch may depend on network size, why matched hyperparameters
isolate architecture but don't establish each architecture's best
achievable performance -- no claim that one architecture always wins) plus
two new interactive multiple-choice questions (strongest evidence of
overfitting; whether lower training loss implies better generalization).

### Final evaluation and baseline comparison

Keep dummy / logistic regression (C=0.003) / the restored medium network
`[64, 32]` on the test set, evaluated once. Do not test-evaluate the small
or large demonstration networks; explain the medium network was chosen in
advance and the comparison is illustrative. Preserve existing metrics.
Improve the grouped bar chart (numeric annotations, clear labels, reference
line, consistent colors) and add a compact row of three confusion matrices
(identical class ordering/color scale, actual counts, Control/Autism
labels). Briefly explain why the majority-class classifier can exceed 50%
accuracy while having 50% balanced accuracy.

### Final interpretation and existing questions

Preserve all existing multiple-choice questions; review/update anything
affected by dropout or the new training procedure. Retain the discussion of
small samples, high-dimensional data, site/scanner heterogeneity, model
complexity, generalization, and why neural networks need not outperform
simpler models. Never hardcode exploratory-report performance numbers into
the teaching narrative.

### Runtime and classroom usability

Target: all three comparison networks run live within a 30-minute session,
comfortably under 60 seconds total on an ordinary CPU (reference
benchmark: ~10-13s for all three over 50 epochs on one thread). No GPU
required; appropriate CPU thread count to avoid threading overhead on
these small networks. Print brief per-architecture progress
(`Training small network (1/3)...`), not per-epoch output. If runtime
consistently exceeds 60 seconds, investigate and report before reducing
epochs or switching to precomputed results.

### Student and instructor versions

Two synchronized portable notebooks via the existing generator
`mode` parameter: student (`--student`, blanks unfilled, no saved error
output, no preselected answers) and instructor-solved (`--reference`,
blanks filled with simple commented code, all cells executed, all
figures/results saved, questions unanswered). The solved version is never
exposed through the student website or downloadable student materials
(unchanged: it already lives at `scripts/reference_notebooks/`, not under
`book/downloads/`).

### Verification

Execute the solved notebook from a fresh kernel, in order; verify checks
pass, parameter counts are correct, losses are eval-mode, dropout is
active/inactive correctly, best-weight restoration works, the medium
comparison network reproduces the main trajectory up to early stopping,
all three comparison networks complete 50 epochs, the main model/history
are untouched by the comparison, no test-set leakage into training/
comparison, figures render, questions work, student/solved stay
synchronized, and no regressions in other exercises. Report actual seed-42
results (selected epochs, validation metrics, runtimes) -- do not
manipulate results or change seeds to force agreement with the
exploratory report's reference expectations (small ~36-40, medium ~13-15,
large ~4-5).

### Delivery

Updated student + solved notebooks, preview images of every new
visualization, summary of modified sections, actual runtime measurements,
validation results and remaining concerns, list of changed files. Do not
deploy. Do not modify unrelated exercises.

## Completion boundary

Commit implementation and `WPs/reports/WP69_REPORT.md` plus
`WPs/reports/WP69_EXACT_CHANGELOG.md` on the feature branch. State commit
SHA and clean/dirty state. Stop before merge, push, CI, or deployment.
