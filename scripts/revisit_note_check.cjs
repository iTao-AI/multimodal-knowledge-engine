/* Optional local browser check against the new directory from revisit_note_example.py.
 * Pass its path as the first argument and the temporary loopback address on stdin.
 */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

async function verify() {
  const url = new URL(fs.readFileSync(0, "utf8").trim());
  assert.equal(url.protocol, "http:");
  assert.equal(url.hostname, "127.0.0.1");
  assert.ok(url.port && !url.username && !url.password);
  const sample = name => fs.readFileSync(path.join(process.argv[2], name+".txt"), "utf8");
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    async function fresh(width) {
      const context = await browser.newContext({
        viewport: { width, height: 900 }, serviceWorkers: "block"
      });
      await context.route("**/*", route => new URL(route.request().url()).origin === url.origin
        ? route.continue() : route.abort());
      await context.addInitScript(() => Object.defineProperty(navigator, "clipboard", {value:null}));
      const page = await context.newPage();
      page.setDefaultTimeout(8000);
      await page.goto(url.href);
      return page;
    }
    let page = await fresh(1440);
    const find = selector => page.locator(selector);
    async function paste(note) {
      await find("#note").fill(note);
      await find("#note").press("Enter");
      await page.waitForFunction(text => document.getElementById("verbatim").textContent === text &&
        !document.getElementById("overview").hidden, note);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth), true);
    }

    await paste(sample("note"));
    const late = find("#occurrences section").nth(2).locator(".candidate").nth(1);
    assert.match(await late.innerText(), /问答.pdf/);
    await paste(sample("edited"));
    assert.match(await find(".alert").innerText(), /不一致/);
    assert.match(await find("#words").innerText(), /堆放纸箱/);
    assert.doesNotMatch(await find("#occurrences").innerText(), /堆放纸箱/);
    await paste(sample("broken"));
    assert.match(await find("#noteSummary").innerText(), /2 \/ 3/);
    await late.click();
    await find("#right img").waitFor();
    for (const side of ["#left", "#right"]) {
      await find(side+" img").evaluate(img => img.decode());
      assert.match(await find(side+" .title small").textContent(), /本文件与入库时一致/);
    }
    assert.match(await find("#right .quote").innerText(), /须保留至问答结束/);
    await find("#returnNote").click();
    assert.equal(await find("#occurrences section").nth(2).evaluate(n=>n===document.activeElement),true);
    await late.click();
    await find("#right .add").click();
    await find("#draft").filter({hasText:"1"}).click();
    const judgment = "周六夜场等问答结束再关屏。周日需另核。";
    await find("#judgment").fill(judgment);
    await find("#sendNote").click();
    await find("#draftStatus").filter({hasText:"手动复制"}).waitFor();
    const next = await find("#preview").inputValue();
    assert.ok(next.startsWith(judgment));
    assert.match(next, /问答.pdf/);
    assert.doesNotMatch(next, /交接意见|遥控器.pdf|放映.pdf|入场.pdf|座位.pdf/);
    assert.equal(await find("#preview").evaluate(t=>t.selectionEnd-t.selectionStart), next.length);
    await page.context().close();
    page = await fresh(390);
    await paste(next);
    assert.equal(await find("#occurrences .origin").count(),1);
    assert.match(await find("#occurrences .origin").innerText(), /仅限周六夜场/);
    await find(".origin").click();
    await find("#left img").waitFor();
    assert.match(await find("#left h2").innerText(), /问答.pdf/);
    console.log(JSON.stringify({status:"passed", recovered:[1,3], candidate:[3,2],
      edited_flagged:true, forwarded:1, cold_open:true}));
  } finally {
    await browser.close();
  }
}
verify().catch(() => {
  console.error("Check failed. Verify the synthetic screening-room Library and local browser.");
  process.exitCode = 1;
});
