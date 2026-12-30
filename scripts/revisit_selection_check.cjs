/* Check the five synthetic PDFs in the selection exercise. URL via stdin. */
"use strict";
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

async function verify() {
  const url = new URL(fs.readFileSync(0,"utf8").trim());
  assert.equal(url.origin, "http://127.0.0.1:"+url.port);
  assert.ok(url.port && !url.username && !url.password);
  const browser = await chromium.launch({channel:"chrome",headless:true});
  try {
    async function fresh(width) {
      const context = await browser.newContext({viewport:{width,height:960},serviceWorkers:"block"});
      await context.route("**/*",route=>new URL(route.request().url()).origin===url.origin
        ? route.continue() : route.abort());
      await context.addInitScript(()=>Object.defineProperty(navigator,"clipboard",{value:null}));
      const page=await context.newPage();
      page.setDefaultTimeout(6000);
      await page.goto(url.href);
      return page;
    }
    let page=await fresh(1440);
    const find=selector=>page.locator(selector);
    async function search(q) {
      await find("#query").fill(q);
      await find("#query").press("Enter");
      await find("#heading").filter({hasText:q}).waitFor();
    }
    async function paste(text) {
      await find("#note").fill(text);
      await find("#note").press("Enter");
      await find("#overview").waitFor();
    }
    async function outgoing(count) {
      await find("#draft").filter({hasText:String(count)}).click();
      const text=await find("#preview").inputValue();
      await find("#sendNote").click();
      await find("#draftStatus").filter({hasText:"手动复制"}).waitFor();
      await find("#resume").click();
      return text;
    }
    const fragment="可直接入场。", full="雨天的南门不可直接入场。";
    await search("南门不可");
    await find("#left pre mark").evaluate((mark,text)=>{
      const range=new Range();
      range.selectNodeContents(mark);
      range.setStart(mark.firstChild,mark.textContent.indexOf(text));
      getSelection().removeAllRanges();
      getSelection().addRange(range);
    },fragment);
    await find("#left .add").click();
    await find("#draft").filter({hasText:"1"}).waitFor();
    await search("取餐");
    await find("#left .add").click();
    const note=await outgoing(2);
    assert.ok(note.includes("【句中节选】…「"+fragment+"」") && !note.includes(full));
    await page.context().close();
    page=await fresh(1440);
    await paste(note);
    const source=find("#occurrences .origin").first();
    assert.ok((await source.textContent()).includes(full));
    assert.equal(await source.locator("mark").textContent(),fragment);
    assert.match(await find("#occurrences .candidate").first().textContent(),/绿牌已验/);
    await page.context().close();
    page=await fresh(390);
    await paste(note.replace("【句中节选】…",""));
    assert.ok((await sourceText(page)).includes(full));
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    await search("东区散场");
    await find("#results button").filter({hasText:"场务.pdf"}).click();
    await find("#left h2").filter({hasText:"场务.pdf"}).waitFor();
    await find("#related").click();
    await find("#tabRight").click();
    await find("#right .quote").filter({hasText:"东区散场交接"}).waitFor();
    await find("#right .pick").click();
    const line="仅限周六，座号卡暂交服务台。";
    await find("#sentences button").filter({hasText:line}).click();
    await find("#draft").filter({hasText:"1"}).waitFor();
    await find("#tabLeft").click();
    await find("#left .pick").click();
    await find("#sentences button").filter({hasText:"末场结束"}).click();
    await find("#draft").filter({hasText:"2"}).click();
    const chosen=await find("#chosen").textContent();
    assert.ok(chosen.includes(line) && chosen.includes("末场结束") && !chosen.includes("mke1."));
    const preview=await find("#preview").inputValue();
    assert.ok(preview.includes("「"+line+"」") && !preview.includes("东区散场交接"));
    await page.context().close();
    page=await fresh(1440);
    await paste(preview);
    assert.ok((await sourceText(page)).includes(line));
    console.log(JSON.stringify({status:"passed",visible_negation:true,legacy_mobile:true,
      exact_excerpt:true,selected_body:true,clean_preview:true}));
  } finally {
    await browser.close();
  }
}
function sourceText(page) {
  return page.locator("#occurrences .origin").first().textContent();
}
verify().catch(error=>{console.error(error.name,"selection exercise failed");process.exitCode=1;});
