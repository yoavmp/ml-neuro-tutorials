import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

// Real-browser proof for Exercise 12 ("Common Mistakes and Pitfalls", WP74)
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
  .filter((c) => c.metadata.tags?.some((t) => t.startsWith("wp74-repair-")))
  .map((c) => ({ name: c.metadata.tags![0]!.replace("wp74-repair-", ""), source: (c.source as string).trim() }));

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
}

async function runAllCells(page: Page) {
  await page.click("text=Run");
  await page.waitForTimeout(200);
  await page.locator(".lm-Menu-itemLabel", { hasText: "Run All Cells" }).first().click();
  await page.waitForFunction(
    () => document.querySelector(".jp-Notebook-ExecutionIndicator")?.getAttribute("data-status") === "idle",
    undefined,
    { timeout: 600_000, polling: 1_000 },
  );
}

async function replaceAndRun(page: Page, name: string, source: string) {
  const cell = await scrollToVisible(page, `your_${name} = keep_copy(`);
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
    "1.1.1 Fitting a scaler on training and validation rows",
    "1.1.2 Fitting PCA on training and validation rows",
    "1.1.3 Selecting features before cross-validation",
    "1.2.1 Including y directly in X",
    "1.2.2 Including y before PCA",
    "1.3.1 Selecting tree depth by training MSE",
    "1.3.2 Test-set peeking",
    "1.3.3 Reporting the winning CV score as final performance",
    "1.4 Participant leakage and the wrong split for the question",
    "2. Ignoring Feature Scale",
    "Closing",
  ]) {
    expect([...seen]).toContain(heading);
  }
  expect(text).toContain("Your version is not verified yet");
  expect(text).not.toContain("Repair verified");
  for (const gone of ["majority", "Balanced accuracy", "Confusion matrix", "A High-Accuracy Classifier"]) {
    expect(text).not.toContain(gone);
  }

  // The first ten rows: P01 in A-H, then P02 in A and B.
  const trials = await scrollToVisible(page, "trials.head(10)");
  const rows = await trials.locator("tbody tr").evaluateAll((trs) =>
    trs.map((tr) => [...tr.querySelectorAll("td")].slice(0, 2).map((td) => td.textContent!.trim()).join("")),
  );
  expect(rows).toEqual(["P01A", "P01B", "P01C", "P01D", "P01E", "P01F", "P01G", "P01H", "P02A", "P02B"]);
});

test("activities respond at their extremes without accumulating plots", async ({ page }) => {
  await open(page);
  await runAllCells(page);

  // [activity call, text at the left end of its first slider, text at the right end]
  for (const [call, first, last] of [
    ["explore_scaler()", "spread shift=1:", "spread shift=8:"],
    ["explore_selection()", "10 voxels available, 10 selected", "10,000 voxels available, 20 selected"],
    ["explore_alpha()", "1 candidate(s)", "17 candidate(s)"],
    ["explore_scaling()", "noise multiplier=1:", "noise multiplier=1000:"],
    ["explore_splits()", "participant effect SD=0 ms", "participant effect SD=80 ms"],
  ] as const) {
    const cell = await scrollToVisible(page, call);
    const handle = cell.locator(".noUi-handle").first();
    for (const [key, expected] of [["Home", first], ["End", last]] as const) {
      await handle.focus();
      await handle.press(key);
      await expect(cell).toContainText(expected, { timeout: 30_000 });
      await expect(cell.locator("img")).toHaveCount(1);
    }
  }

  const splits = await scrollToVisible(page, "explore_splits()");
  await expect(splits).toContainText("This split answers a different question.");
  await splits.locator("select").nth(1).selectOption({ label: "Whole participants held out" });
  await expect(splits).toContainText("This split matches the question.", { timeout: 30_000 });
});

test("stays usable at a 390px viewport, with readable control labels", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await open(page);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(2);
  await runAllCells(page);
  for (const call of ["explore_tree()", "explore_splits()"]) {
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

  expect(repairs).toHaveLength(11);
  for (const { name, source } of repairs) {
    const cell = await replaceAndRun(page, name, source);
    await expect(cell, name).toContainText("Repair verified", { timeout: 60_000 });
    await expect(cell.locator(".jp-mod-error"), name).toHaveCount(0);
  }

  const answer = async (prompt: string, option: string) => {
    const q = await scrollToVisible(page, prompt, ".jp-OutputArea-output");
    await q.locator(".widget-radio-box label", { hasText: option }).click();
    await q.locator("button", { hasText: "Check answer" }).click();
    return q;
  };
  const prompt = "Which rows should be held out?";
  let q = await answer(`FAMILIAR conditions? ${prompt}`, "Random participant-condition cells");
  await expect(q).toContainText("Not quite");
  q = await answer(`FAMILIAR conditions? ${prompt}`, "All rows of some participants");
  await expect(q).toContainText("Correct: no test participant");
  const multi = await scrollToVisible(page, "Which statements about the scale experiment are true?", ".jp-OutputArea-output");
  for (const statement of ["KNN became worse", "The linear regression predictions stayed", "The decision tree was almost unaffected"]) {
    await multi.locator(".widget-checkbox label", { hasText: statement }).click();
  }
  await multi.locator("button", { hasText: "Check answers" }).click();
  await expect(multi).toContainText("Correct: distances depend on units");

  const mine = "My answer: I will write down the prediction question before I split.";
  const reflection = await scrollToVisible(page, "add to your own workflow", ".jp-MarkdownCell");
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
  const restored = await scrollToVisible(page, "your_scaler = keep_copy(");
  await expect(restored).toContainText("YOUR CODE HERE — repair the marked line(s)");
  await page.click("text=Back to course contents");
  await page.waitForURL(/contents\.html/);
});
