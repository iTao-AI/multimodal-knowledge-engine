"use strict";

(() => {
  const capture = evidenceTourCapture;
  const byId = (id) => document.getElementById(id);
  const write = (id, value) => { byId(id).textContent = value; };
  const scenarios = document.querySelectorAll("[data-scenario]");
  const sources = document.querySelectorAll("[data-source]");
  const langButtons = document.querySelectorAll("[data-lang]");
  const media = byId("media");
  media.src = capture.video.audio_data_url;
  const citation = byId("citation");

  let segmentEnd = null;
  let currentSource = "pdf";
  let failureRevealed = false;
  let emptyRevealed = false;
  let currentLang = "zh";

  const copy = {
    zh: {
      htmlLang: "zh-Hans",
      title: "MKE · 可核对的证据",
      skip: "跳到体验",
      nav_viewer: "离线 Viewer",
      kicker: "MKE / 交互示例",
      h1Html: '沿着引用，<br class="mobile-break">回到原始资料。',
      intro_lead: "从 PDF 原页和视频时间戳核对证据，再看导入失败或查无依据时，资料库会返回什么。",
      origin_note: "公开 PDF、仓库短视频和实际本地运行回执 · 静态回放，可离线使用",
      tab_cite: "找到并核对证据",
      tab_failure: "重处理失败",
      tab_empty: "查询无匹配",
      src_pdf: "公开 PDF",
      src_video: "视频片段",
      btn_copy: "复制完整证据引用",
      summary_citation: "查看引用字段",
      pdf_caption: "PDF 第 4 页 · 上半页预览",
      open_pdf: "打开原页",
      video_caption: "仓库视频样例",
      btn_seek: "播放引用片段",
      timeline_label: "视频时间轴",
      open_video: "打开样例视频",
      failure_eyebrow: "失败回放",
      failure_heading: "重处理失败，已发布证据仍可查。",
      failure_body: "对同一份 PDF 启动第二个 Run，并在校验前注入失败。前后各执行一次相同检索，核对实际返回的已激活版本和证据身份。",
      btn_show_failure: "回放失败 Run",
      btn_reset_failure: "重置对照",
      before_title: "重处理前",
      after_title: "重处理后",
      pub_label: "检索返回的 Publication",
      after_placeholder: "回放后查看同一查询的实际结果。",
      empty_eyebrow: "无匹配",
      empty_heading: "资料中没有命中的证据。",
      empty_body: "在本示例的两份已发布资料中查找一个刻意缺席的词。查看同一次 Ask 有哪些可供引用的材料。",
      btn_show_empty: "查看 Ask 回执",
      ask_receipt_heading: "Ask 回执",
      empty_placeholder: "回执将在这里展开。",
      nav_portfolio: "返回作品集",
      pdfHeading: "《中华人民共和国数据安全法》",
      pdfLocation: (page) => "原始 PDF · 第 " + page + " 页",
      videoLocation: (start, end) => "视频 · " + (start / 1000).toFixed(3) + "–" + (end / 1000).toFixed(3) + " 秒",
      pdfExcerptNote: "上面按原页左栏摘录。复制的引用保留 MKE 存储的整页文本与双栏提取顺序。",
      videoExcerptNote: "引文来自这段时间对应的样例转录。",
      copied: "已复制完整证据引用。",
      copyFallback: "已选中文本，请使用系统复制。",
      mediaNote: "视频播放测试音。文字来自随视频提供的样例转录。",
      mediaAutoplayFail: (sec) => "无法自动播放。可用播放器定位到 " + sec + " 秒。",
      secSuffix: " 秒",
      summary: (snapshot) =>
        snapshot.active_publication_count + " 个激活版本 · " + snapshot.active_evidence_count + " 条证据",
      failureStatus: "同一 Publication 与 Evidence 在失败后继续返回。",
      emptyStatus: "回执返回零条证据。",
      footNoteHtml:
        'PDF 来自<a href="https://www.nra.gov.cn/xxgk/gkml/ztjg/gfzd/fl/202209/P020220905354467975796.pdf">国家铁路局公开文件</a>。Viewer 与回执来自当前源码，稳定发布为 <a href="https://github.com/iTao-AI/multimodal-knowledge-engine/releases/tag/v0.1.7">v0.1.7</a>。',
    },
    en: {
      htmlLang: "en",
      title: "MKE · Traceable Evidence Tour",
      skip: "Skip to interactive tour",
      nav_viewer: "Offline Viewer",
      kicker: "MKE / INTERACTIVE TOUR",
      h1Html: 'Follow every citation<br class="mobile-break"> back to the source.',
      intro_lead: "Verify citations against the original PDF page and video timestamps, then inspect what the library returns on failed re-ingestion or empty matches.",
      origin_note: "Public PDF, repo video fixture, and real local run receipts · Static offline-ready replay",
      tab_cite: "Find & Verify Evidence",
      tab_failure: "Failed Re-ingestion",
      tab_empty: "No-Match Refusal",
      src_pdf: "Public PDF",
      src_video: "Video Clip",
      btn_copy: "Copy full evidence ref",
      summary_citation: "Inspect citation fields",
      pdf_caption: "PDF Page 4 · Upper-half preview (Chinese original)",
      open_pdf: "Open source page",
      video_caption: "Repository video fixture",
      btn_seek: "Play cited clip",
      timeline_label: "Video timeline",
      open_video: "Open sample video",
      failure_eyebrow: "FAILURE REPLAY",
      failure_heading: "Re-ingestion fails; active evidence stays queryable.",
      failure_body: "A second Run starts on the same PDF and fails before activation. Run the identical search before and after to verify the active Publication and Evidence ID remain intact.",
      btn_show_failure: "Replay failed run",
      btn_reset_failure: "Reset comparison",
      before_title: "Before re-ingestion",
      after_title: "After failed run",
      pub_label: "Returned active Publication",
      after_placeholder: "Replay the failed run to inspect the post-failure search result.",
      empty_eyebrow: "NO MATCH",
      empty_heading: "No matching evidence in the active library.",
      empty_body: "Query an intentionally absent term across both published sources and inspect the explicit zero-evidence Ask receipt.",
      btn_show_empty: "Inspect Ask receipt",
      ask_receipt_heading: "Ask Receipt",
      empty_placeholder: "The receipt will appear here.",
      nav_portfolio: "Back to Portfolio",
      pdfHeading: "PRC Data Security Law (《中华人民共和国数据安全法》)",
      pdfLocation: (page) => "Source PDF · Page " + page,
      videoLocation: (start, end) => "Video · " + (start / 1000).toFixed(3) + "–" + (end / 1000).toFixed(3) + " s",
      pdfExcerptNote: "Shown from the left column of page 4. Copied ref preserves MKE's stored full-page text and two-column extraction order.",
      videoExcerptNote: "Excerpt comes from the sample transcript aligned to this timestamp span.",
      copied: "Copied full evidence reference.",
      copyFallback: "Text selected — use your system copy shortcut.",
      mediaNote: "Sample audio track plays a test tone; transcript text comes from the bundled fixture.",
      mediaAutoplayFail: (sec) => "Autoplay blocked. Seek the player manually to " + sec + " s.",
      secSuffix: " s",
      summary: (snapshot) =>
        snapshot.active_publication_count + " active publications · " + snapshot.active_evidence_count + " evidence rows",
      failureStatus: "The same Publication and Evidence ID continue to be returned after failure.",
      emptyStatus: "Receipt explicitly returns zero evidence rows.",
      footNoteHtml:
        'Source PDF from <a href="https://www.nra.gov.cn/xxgk/gkml/ztjg/gfzd/fl/202209/P020220905354467975796.pdf">National Railway Administration public document</a>. Viewer and receipts come from current source; stable release is <a href="https://github.com/iTao-AI/multimodal-knowledge-engine/releases/tag/v0.1.7">v0.1.7</a>.',
    },
  };

  const t = () => copy[currentLang];

  function stopMedia() {
    segmentEnd = null;
    media.pause();
  }

  function updateCrossLinks() {
    const suffix = currentLang === "en" ? "?lang=en" : "";
    byId("link-portfolio").href = "https://itao-ai.github.io/my-website/" + suffix + "#experience";
    byId("link-dra").href = "https://itao-ai.github.io/decision-research-agent/" + suffix;
    byId("link-nv").href = "https://itao-ai.github.io/night-voyager/" + suffix;
  }

  function renderSource(id) {
    currentSource = id;
    const { query, excerpt, citation: row } = capture[id];
    const dict = t();
    for (const button of sources) {
      button.setAttribute("aria-pressed", String(button.dataset.source === id));
    }
    byId("pdf-origin").hidden = id !== "pdf";
    byId("video-origin").hidden = id !== "video";
    write("query", query);
    write("result-heading", id === "pdf" ? dict.pdfHeading : capture.video.file);
    write("location", id === "pdf"
      ? dict.pdfLocation(row.locator.start)
      : dict.videoLocation(row.locator.start, row.locator.end));
    write("excerpt", excerpt || row.text);
    write("excerpt-note", id === "pdf" ? dict.pdfExcerptNote : dict.videoExcerptNote);
    write("copy-status", "");
    citation.value = JSON.stringify(row, null, 2);
    byId("citation-details").open = false;
  }

  function renderFailureCounts() {
    const dict = t();
    const { before, after } = capture.failure;
    write("before-count", dict.summary(before));
    write("after-count", dict.summary(after));
    write("failure-status", failureRevealed ? dict.failureStatus : "");
  }

  function applyLang(lang, updateUrl) {
    currentLang = lang === "en" ? "en" : "zh";
    const dict = t();
    document.documentElement.lang = dict.htmlLang;
    document.title = dict.title;
    for (const btn of langButtons) {
      btn.setAttribute("aria-pressed", String(btn.dataset.lang === currentLang));
    }
    for (const el of document.querySelectorAll("[data-i18n]")) {
      const key = el.dataset.i18n;
      if (dict[key]) el.textContent = dict[key];
    }
    byId("title").innerHTML = dict.h1Html;
    byId("foot-note").innerHTML = dict.footNoteHtml;
    write("playback-position", media.currentTime.toFixed(3) + dict.secSuffix);
    write("timeline-end", "2.200" + dict.secSuffix);
    write("media-note", dict.mediaNote);
    renderSource(currentSource);
    renderFailureCounts();
    write("empty-status", emptyRevealed ? dict.emptyStatus : "");
    updateCrossLinks();

    if (updateUrl && window.history && window.history.replaceState) {
      const url = new URL(window.location.href);
      if (currentLang === "en") url.searchParams.set("lang", "en");
      else url.searchParams.delete("lang");
      window.history.replaceState(null, "", url.pathname + url.search + url.hash);
    }
  }

  function chooseScenario(id) {
    stopMedia();
    for (const button of scenarios) {
      const selected = button.dataset.scenario === id;
      button.setAttribute("aria-pressed", String(selected));
      byId(button.dataset.scenario).hidden = !selected;
    }
  }

  function chooseSource(id) {
    stopMedia();
    renderSource(id);
  }

  byId("copy").addEventListener("click", async () => {
    const text = citation.value;
    try {
      await navigator.clipboard.writeText(text);
      if (text === citation.value) write("copy-status", t().copied);
    } catch {
      if (text !== citation.value) return;
      byId("citation-details").open = true;
      citation.focus();
      citation.select();
      write("copy-status", t().copyFallback);
    }
  });

  byId("seek").addEventListener("click", async () => {
    const { start, end } = capture.video.citation.locator;
    try {
      segmentEnd = end / 1000;
      media.currentTime = start / 1000;
      await media.play();
      write("media-note", t().mediaNote);
    } catch {
      segmentEnd = null;
      write("media-note", t().mediaAutoplayFail((start / 1000).toFixed(3)));
    }
  });

  media.addEventListener("timeupdate", () => {
    write("playback-position", media.currentTime.toFixed(3) + t().secSuffix);
    if (segmentEnd === null || media.currentTime < segmentEnd) return;
    const end = segmentEnd;
    stopMedia();
    media.currentTime = end;
  });

  const { before, after, run_state, active_publication_impact, run_id } = capture.failure;
  write("before-publication", before.publication_id);
  write("after-publication", after.publication_id);
  write("retained-evidence", after.evidence_id);
  write("failed-run", run_id);
  write("failed-state", run_state);
  write("failed-impact", active_publication_impact);

  function revealFailure(revealed) {
    failureRevealed = revealed;
    byId("after-comparison").hidden = !revealed;
    byId("after-placeholder").hidden = revealed;
    byId("failure-receipt").hidden = !revealed;
    byId("reset-failure").hidden = !revealed;
    write("failure-status", revealed ? t().failureStatus : "");
  }

  byId("show-failure").addEventListener("click", () => revealFailure(true));
  byId("reset-failure").addEventListener("click", () => {
    revealFailure(false);
    byId("show-failure").focus();
  });

  write("empty-query", capture.empty.query);
  write("answer-status", capture.empty.answer_status);
  write("evidence-count", capture.empty.evidence_count);
  byId("show-empty").addEventListener("click", () => {
    emptyRevealed = true;
    byId("empty-placeholder").hidden = true;
    byId("empty-receipt").hidden = false;
    write("empty-status", t().emptyStatus);
  });

  for (const button of scenarios) {
    button.addEventListener("click", () => chooseScenario(button.dataset.scenario));
  }
  for (const button of sources) {
    button.addEventListener("click", () => chooseSource(button.dataset.source));
  }
  for (const button of langButtons) {
    button.addEventListener("click", () => applyLang(button.dataset.lang, true));
  }

  const params = new URLSearchParams(window.location.search);
  const initialLang = params.get("lang") === "en" ? "en" : "zh";
  const requested = window.location.hash.slice(1);
  chooseScenario(["failure", "empty"].includes(requested) ? requested : "cite");
  currentSource = requested === "video" ? "video" : "pdf";
  applyLang(initialLang, false);
  document.querySelector(".workbench").hidden = false;
})();
