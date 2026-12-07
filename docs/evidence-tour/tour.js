"use strict";

(() => {
  const capture = evidenceTourCapture;
  const byId = (id) => document.getElementById(id);
  const write = (id, value) => { byId(id).textContent = value; };
  const scenarios = document.querySelectorAll("[data-scenario]");
  const sources = document.querySelectorAll("[data-source]");
  const media = byId("media");
  media.src = capture.video.audio_data_url;
  const citation = byId("citation");
  let segmentEnd = null;

  function stopMedia() {
    segmentEnd = null;
    media.pause();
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
    const { query, excerpt, citation: row } = capture[id];
    stopMedia();
    for (const button of sources) {
      button.setAttribute("aria-pressed", String(button.dataset.source === id));
    }
    byId("pdf-origin").hidden = id !== "pdf";
    byId("video-origin").hidden = id !== "video";
    write("query", query);
    write("result-heading", id === "pdf" ? "《中华人民共和国数据安全法》" : capture.video.file);
    write("location", id === "pdf"
      ? "原始 PDF · 第 " + row.locator.start + " 页"
      : "视频 · " + (row.locator.start / 1000).toFixed(3) + "–"
        + (row.locator.end / 1000).toFixed(3) + " 秒");
    write("excerpt", excerpt || row.text);
    write("excerpt-note", id === "pdf"
      ? "上面按原页左栏摘录。复制的引用保留 MKE 存储的整页文本与双栏提取顺序。"
      : "引文来自这段时间对应的样例转录。");
    write("copy-status", "");
    citation.value = JSON.stringify(row, null, 2);
    byId("citation-details").open = false;
  }

  byId("copy").addEventListener("click", async () => {
    const text = citation.value;
    try {
      await navigator.clipboard.writeText(text);
      if (text === citation.value) write("copy-status", "已复制完整证据引用。");
    } catch {
      if (text !== citation.value) return;
      byId("citation-details").open = true;
      citation.focus();
      citation.select();
      write("copy-status", "已选中文本，请使用系统复制。");
    }
  });

  const mediaNote = "视频播放测试音。文字来自随视频提供的样例转录。";
  byId("seek").addEventListener("click", async () => {
    const { start, end } = capture.video.citation.locator;
    try {
      segmentEnd = end / 1000;
      media.currentTime = start / 1000;
      await media.play();
      write("media-note", mediaNote);
    } catch {
      segmentEnd = null;
      write("media-note", "无法自动播放。可用播放器定位到 " + (start / 1000).toFixed(3) + " 秒。");
    }
  });
  media.addEventListener("timeupdate", () => {
    write("playback-position", media.currentTime.toFixed(3) + " 秒");
    if (segmentEnd === null || media.currentTime < segmentEnd) return;
    const end = segmentEnd;
    stopMedia();
    media.currentTime = end;
  });

  const { before, after, run_state, active_publication_impact, run_id } = capture.failure;
  const summary = (snapshot) =>
    snapshot.active_publication_count + " 个激活版本 · " + snapshot.active_evidence_count + " 条证据";
  write("before-count", summary(before));
  write("after-count", summary(after));
  write("before-publication", before.publication_id);
  write("after-publication", after.publication_id);
  write("retained-evidence", after.evidence_id);
  write("failed-run", run_id);
  write("failed-state", run_state);
  write("failed-impact", active_publication_impact);

  function revealFailure(revealed) {
    byId("after-comparison").hidden = !revealed;
    byId("after-placeholder").hidden = revealed;
    byId("failure-receipt").hidden = !revealed;
    byId("reset-failure").hidden = !revealed;
    write("failure-status", revealed ? "同一 Publication 与 Evidence 在失败后继续返回。" : "");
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
    byId("empty-placeholder").hidden = true;
    byId("empty-receipt").hidden = false;
    write("empty-status", "回执返回零条证据。");
  });

  for (const button of scenarios) {
    button.addEventListener("click", () => chooseScenario(button.dataset.scenario));
  }
  for (const button of sources) {
    button.addEventListener("click", () => chooseSource(button.dataset.source));
  }
  const requested = window.location.hash.slice(1);
  chooseScenario(["failure", "empty"].includes(requested) ? requested : "cite");
  chooseSource(requested === "video" ? "video" : "pdf");
  document.querySelector(".workbench").hidden = false;
})();
