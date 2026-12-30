import { expect, test, type Locator, type Page } from "@playwright/test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

// Real-browser proof for Exercise 12 ("Common Mistakes and Pitfalls", WP76)
// against the combined jupyter-book + jupyter-lite build. Repairs are typed
// in from the committed reference notebook, so this spec can never drift from
// the solutions the Python tests verify. Set EXERCISE_12_BASE_URL to run the
// same checks against a deployed site.

// Generous: Run All boots a whole Python runtime, and CI machines are slow.
test.setTimeout(720_000);

const BASE = process.env.EXERCISE_12_BASE_URL ?? "";
const NOTEBOOK_URL = `${BASE}/lite/notebooks/index.html?path=exercise_12.ipynb`;
const MOD = process.platform === "darwin" ? "Meta" : "Control";

type Cell = { id: string; cell_type: string; source: string | string[]; metadata: { tags?: string[] } };
const readCells = (file: string): Cell[] =>
  (JSON.parse(fs.readFileSync(file, "utf8")).cells as Cell[]).map((c) => ({
    ...c,
    source: Array.isArray(c.source) ? c.source.join("") : c.source,
  }));
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const reference = readCells(path.join(root, "scripts/reference_notebooks/exercise_12_reference.ipynb"));
const repairs = reference
  .filter((c) => c.metadata.tags?.some((t) => t.startsWith("wp76-repair-")))
  .map((c) => ({ name: c.metadata.tags![0]!.replace("wp76-repair-", ""), source: (c.source as string).trim() }));

// [example, prefix of its readout, smallest, middle, largest, default setting]
const SLIDERS = [
  ["scaler", "n = ", 20, 100, 1004, 80],
  ["pca", "n = ", 20, 100, 1004, 80],
  ["selection", "n = ", 20, 100, 1004, 80],
  ["scaling", "", 10, 50, 360, 20],
] as const;
const stored = JSON.parse(fs.readFileSync(path.join(root, "scripts/exercise_12_reference_results.json"), "utf8"));
const mean = (values: number[]) => values.reduce((a, b) => a + b, 0) / values.length;

/** The MSEs that the readout must show for one setting, from the stored results. */
function expectedNumbers(name: string, value: number): string[] {
  if (name === "scaling") return [stored.correct_reference.scaling[value].KNN.toFixed(2)];
  return [stored.mistake_baseline, stored.correct_reference].map((r) => mean(r[name][value]).toFixed(2));
}

/** A fingerprint of the pixels that the browser shows, not of a file name. */
async function pixels(cell: Locator): Promise<string> {
  return cell.locator(".jp-OutputArea img").first().evaluate(async (img: HTMLImageElement) => {
    await img.decode();
    const canvas = document.createElement("canvas");
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    const context = canvas.getContext("2d")!;
    context.drawImage(img, 0, 0);
    const digest = await crypto.subtle.digest("SHA-1", context.getImageData(0, 0, canvas.width, canvas.height).data);
    return [...new Uint8Array(digest)].map((b) => b.toString(16)).join("");
  });
}

async function setSlider(cell: Locator, name: string, prefix: string, value: number) {
  const handle = cell.locator(".noUi-handle").first();
  const readout = cell.locator(".widget-readout").first();
  await handle.focus();
  await handle.press("Home");
  for (let i = 0; i < 12 && (await readout.innerText()) !== String(value); i++) await handle.press("ArrowRight");
  await expect(readout).toHaveText(String(value));
  const note = cell.locator(".widget-html b", { hasText: `${prefix}${value}` }).first();
  await expect(note, `${name} at ${value}`).toBeVisible({ timeout: 240_000 });
  for (const number of expectedNumbers(name, value)) await expect(note.locator(".."), `${name} at ${value}`).toContainText(number);
  await expect(cell.locator(".jp-OutputArea img"), name).toHaveCount(1);
  return pixels(cell);
}

/** Minimum, middle, maximum, default: each graph differs, and the default comes back exactly. */
async function sweep(page: Page, which: readonly (typeof SLIDERS)[number][] = SLIDERS) {
  for (const [name, prefix, low, middle, high, start] of which) {
    const cell = await scrollToVisible(page, `your_${name} = freeze(`);
    const original = await pixels(cell);
    const seen = [original];
    for (const value of [low, middle, high]) seen.push(await setSlider(cell, name, prefix, value));
    expect(new Set(seen).size, name).toBe(4);
    expect(await setSlider(cell, name, prefix, start), name).toBe(original);
  }
}

async function scrollWindowed(page: Page, fraction: number) {
  await page.evaluate((f) => {
    const el = document.querySelector(".jp-WindowedPanel-outer");
    if (el) el.scrollTop = el.scrollHeight * f;
  }, fraction);
  await page.waitForTimeout(250);
}

async function scrollToVisible(page: Page, text: string | RegExp, selector = ".jp-CodeCell") {
  const locator = page.locator(selector, { hasText: text }).first();
  if ((await locator.count()) > 0 && (await locator.boundingBox())) {
    await locator.scrollIntoViewIfNeeded();
    return locator;
  }
  for (let f = 0; f <= 1.001; f += 0.02) {
    await scrollWindowed(page, f);
    if ((await locator.count()) > 0 && (await locator.boundingBox())) {
      await locator.scrollIntoViewIfNeeded();
      return locator;
    }
  }
  throw new Error(`cell containing "${text}" never became visible while scrolling`);
}

async function open(page: Page) {
  await page.goto(NOTEBOOK_URL, { waitUntil: "load" });
  // Attached, not visible: the toolbar folds this label away on narrow screens.
  await expect(page.locator("text=Python (Pyodide)").first()).toBeAttached({ timeout: 60_000 });
  // JupyterLab can drop a Run All that arrives before the kernel is ready,
  // which happens on a deployed site, where files load over the network.
  await expect(page.locator(".jp-Notebook-ExecutionIndicator").first()).toHaveAttribute("data-status", "idle", { timeout: 120_000 });
}

async function runAllCells(page: Page) {
  await page.click("text=Run");
  await page.waitForTimeout(200);
  await page.locator(".lm-Menu-itemLabel", { hasText: "Run All Cells" }).first().click();
  await waitUntilIdle(page);
}

async function waitUntilIdle(page: Page) {
  await page.waitForTimeout(500);
  await page.waitForFunction(
    () => document.querySelector(".jp-Notebook-ExecutionIndicator")?.getAttribute("data-status") === "idle",
    undefined,
    { timeout: 600_000, polling: 1_000 },
  );
}

async function replaceAndRun(page: Page, name: string, source: string) {
  const cell = await scrollToVisible(page, `your_${name} = freeze(`);
  await cell.locator(".cm-content").first().click();
  await page.keyboard.press(`${MOD}+A`);
  await page.keyboard.press("Backspace");
  await page.keyboard.insertText(source);
  await page.keyboard.press("Shift+Enter");
  return cell;
}

test("untouched template: Run All gives no errors, and no starter passes as repaired", async ({ page }) => {
  await open(page);
  await runAllCells(page);

  const seen = new Set<string>();
  let errors = 0;
  let text = "";
  for (let f = 0; f <= 1.001; f += 0.02) {
    await scrollWindowed(page, f);
    errors += await page.locator(".jp-mod-error, [data-mime-type='application/vnd.jupyter.stderr']").count();
    text += await page.locator(".jp-Notebook").innerText();
    for (const h of await page.locator(".jp-RenderedMarkdown :is(h1,h2,h3,h4)").allInnerTexts()) {
      seen.add(h.replace(/¶\s*$/, "").trim());
    }
  }
  expect(errors).toBe(0);
  for (const heading of [
    "Exercise 12: Common Mistakes and Pitfalls",
    "1. Leaky Pipelines",
    "1.1.1 Fitting the scaler before splitting",
    "1.1.2 Fitting PCA before splitting",
    "1.1.3 Selecting features using validation labels",
    "1.2.1 Including age in X",
    "1.2.2 Including age in PCA",
    "1.3.1 Selecting tree depth by training MSE",
    "1.3.2 Choosing Ridge alpha on the test set",
    "2. Ignoring Feature Scales",
    "Closing",
  ]) {
    expect([...seen]).toContain(heading);
  }
  expect(text).toContain("1004 participants, 360 cortical features");
  expect(text).toContain("681 training and 227 validation participants with a known FIQ");
  expect(text).toContain("Your code still repeats the mistake.");
  expect(text).not.toContain("Repair verified");
  for (const gone of ["simulated", "1.4", "Participant leakage", "reaction_time", "EEG", "voxel", "majority", "Confusion matrix", "1.3.3", "winning CV"]) {
    expect(text).not.toContain(gone);
  }

  // One graph per example, and only in the cell the student repairs.
  for (const { name } of repairs) {
    const starter = await scrollToVisible(page, `your_${name} = freeze(`);
    await expect(starter, name).toContainText("Your code still repeats the mistake.");
    await expect(starter.locator(".jp-OutputArea img"), name).toHaveCount(1);
  }
});

test("untouched template: every slider redraws its own graph after Run All", async ({ page }) => {
  await open(page);
  await runAllCells(page);
  await sweep(page);

  // Alternate two distant sliders: neither may disturb the other's graph.
  const [scaler, , , scaling] = SLIDERS;
  const first = await setSlider(await scrollToVisible(page, "your_scaler = freeze("), scaler[0], scaler[1], 200);
  const second = await setSlider(await scrollToVisible(page, "your_scaling = freeze("), scaling[0], scaling[1], 100);
  expect(await pixels(await scrollToVisible(page, "your_scaler = freeze("))).toBe(first);
  await setSlider(await scrollToVisible(page, "your_scaler = freeze("), scaler[0], scaler[1], 20);
  expect(await pixels(await scrollToVisible(page, "your_scaling = freeze("))).toBe(second);

  // A mouse drag must redraw as well as the keyboard does.
  const cell = await scrollToVisible(page, "your_scaler = freeze(");
  const before = await pixels(cell);
  const handle = (await cell.locator(".noUi-handle").first().boundingBox())!;
  const track = (await cell.locator(".noUi-target").first().boundingBox())!;
  expect(track.width).toBeGreaterThan(100);
  await page.mouse.move(handle.x + handle.width / 2, handle.y + handle.height / 2);
  await page.mouse.down();
  await page.mouse.move(track.x + track.width, handle.y + handle.height / 2, { steps: 8 });
  await page.mouse.up();
  await expect(cell.locator(".widget-html b", { hasText: "n = 1004" })).toBeVisible();
  expect(await pixels(cell)).not.toBe(before);
});

test("solved notebook: every slider still redraws after all repairs and a rerun", async ({ page }) => {
  await open(page);
  await runAllCells(page);
  for (const { name, source } of repairs) await replaceAndRun(page, name, source);
  for (const { name } of repairs) {
    const cell = await scrollToVisible(page, `your_${name} = freeze(`);
    await expect(cell, name).toContainText("Repair verified", { timeout: 240_000 });
  }
  await waitUntilIdle(page);
  await sweep(page);
  const cell = await scrollToVisible(page, "your_selection = freeze(");
  await cell.locator(".cm-content").first().click();
  await page.keyboard.press("Shift+Enter");
  await waitUntilIdle(page);
  await sweep(page, [SLIDERS[2]]);
});

test("stays usable at a 390px viewport, with readable control labels", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(2);
  await runAllCells(page);
  for (const call of ["your_scaler = freeze(", "your_scaling = freeze("]) {
    const cell = await scrollToVisible(page, call);
    const labels = cell.locator(".widget-controls-row .widget-label");
    expect(await labels.count()).toBeGreaterThan(0);
    for (const label of await labels.all()) {
      expect(await label.evaluate((el) => el.scrollWidth <= el.clientWidth + 2)).toBe(true);
    }
  }
});

test("every repair verifies in place, questions grade, and the download keeps the work until a reset", async ({ page }) => {
  await open(page);
  await runAllCells(page);

  expect(repairs).toHaveLength(8);
  for (const { name, source } of repairs) {
    const cell = await replaceAndRun(page, name, source);
    await expect(cell, name).toContainText("Repair verified", { timeout: 240_000 });
    await expect(cell.locator(".jp-mod-error"), name).toHaveCount(0);
    await expect(cell.locator(".jp-OutputArea img"), name).toHaveCount(1);
  }

  const answer = async (prompt: string, option: string) => {
    const q = await scrollToVisible(page, prompt, ".jp-OutputArea-output");
    await q.locator(".widget-radio-box label", { hasText: option }).click();
    await q.locator("button", { hasText: "Check answer" }).click();
    return q;
  };
  const prompt = "With 20 participants, the points spread";
  let q = await answer(prompt, "PCA did not leak");
  await expect(q).toContainText("Not quite");
  q = await answer(prompt, "The leaky PCA changes the score a lot");
  await expect(q).toContainText("Correct: the distance from zero");

  const mine = "My answer: I will list which rows informed each step.";
  const reflection = await scrollToVisible(page, "Which data informed each decision?", ".jp-MarkdownCell");
  await reflection.dblclick();
  await reflection.locator(".cm-content").first().click();
  await page.keyboard.press(`${MOD}+End`);
  await page.keyboard.insertText(`\n\n${mine}`);
  await page.keyboard.press("Shift+Enter");

  const [download] = await Promise.all([page.waitForEvent("download"), page.click("text=Download my notebook")]);
  const saved = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "exercise-12-")), "exercise_12.ipynb");
  await download.saveAs(saved);
  const sources = readCells(saved).map((c) => (c.source as string).trim());
  for (const { source } of repairs) expect(sources).toContain(source);
  expect(sources.some((source) => source.includes(mine))).toBe(true);

  await page.click("text=Reset from course template");
  await page.locator(".jp-Dialog-button", { hasText: "Reset" }).first().click();
  await page.waitForTimeout(2_000);
  const restored = await scrollToVisible(page, "your_scaler = freeze(");
  await expect(restored).toContainText("YOUR CODE HERE — repair the marked line(s)");
  await page.click("text=Back to course contents");
  await page.waitForURL(/contents\.html/);
});
