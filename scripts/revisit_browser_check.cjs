/* Optional local Chrome check for the documented synthetic pair, no database writes.
 * Read the temporary reader URL from stdin. No clipboard or network permissions needed.
 */
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const { chromium } = require("playwright");

async function verify() {
  const url = new URL(fs.readFileSync(0, "utf8").trim());
  assert.equal(url.protocol, "http:");
  assert.equal(url.hostname, "127.0.0.1");
  assert.ok(url.port && !url.username && !url.password);

  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const context = await browser.newContext({ serviceWorkers: "block" });
    await context.route("**/*", route => {
      const target = new URL(route.request().url());
      return target.origin === url.origin ? route.continue() : route.abort();
    });
    // Use the reader's manual copy path, keeping the system clipboard untouched.
    await context.addInitScript(() => Object.defineProperty(navigator, "clipboard", { value: null }));
    const page = await context.newPage();
    page.setDefaultTimeout(8000);
    await page.goto(url.href);
    const find = selector => page.locator(selector);
    async function copy(selector) {
      await find(selector).click();
      await find("#fallback").waitFor();
      return find("#fallback").inputValue();
    }
    async function open(note) {
      await find("#note").fill(note);
      await find("#note").press("Enter");
      await page.waitForFunction(() => !document.getElementById("note").value &&
        !document.getElementById("desk").hidden);
    }
    await find("#query").fill("绿牌已");
    await find("#query").press("Enter");
    const initial = await copy("#left .copy");
    assert.ok(initial.startsWith("「绿牌已验，可直接入场。」"));
    await open(initial);
    const sentence = "雨天的南门不可直接入场。";
    const fragment = "可直接入场。";
    assert.equal(await find("#right .quote").textContent(), sentence);
    assert.equal(await find("#right .quote mark").textContent(), fragment);
    for (const panel of ["#left", "#right"]) {
      await find(panel + " img").evaluate(img => img.decode());
    }
    const full = await copy("#right .copy");
    assert.ok(full.startsWith("「" + sentence + "」\n南门.pdf"));
    await open(full);
    // Select the tail deliberately. Preserve its exact extent across a refresh.
    await find("#left pre mark").evaluate((node, fragment) => {
      const range = document.createRange();
      range.setStart(node.firstChild, node.textContent.indexOf(fragment));
      range.setEnd(node.firstChild, node.textContent.length);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
    }, fragment);
    const partial = await copy("#left .copy");
    assert.ok(partial.startsWith("【句中节选】…「" + fragment + "」"));
    assert.ok(!partial.includes(sentence));
    await open(partial);
    await page.reload();
    assert.equal(await find("#left .quote mark").textContent(), fragment);
    assert.ok((await find("#left .quote p").textContent()).includes(sentence));
    assert.equal(await copy("#left .copy"), partial);
    assert.equal(await copy("#left .quote button"), full);
    console.log(JSON.stringify({ status: "passed", retained_selection: true, full_sentence: true }));
  } finally {
    await browser.close();
  }
}

verify().catch(() => {
  console.error("Reader check failed. Verify the two synthetic inputs, reader and local Chrome.");
  process.exitCode = 1;
});
