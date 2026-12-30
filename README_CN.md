# Multimodal Knowledge Engine

[English](./README.md) | [中文](./README_CN.md)

检索文档与媒体等本地原始资料，再沿每条结果回到对应页码或时间戳。MKE 通过 CLI 和 stdio MCP
为读者与 Agent 提供同一套可追溯证据。

[从「扫码」回到原页，核对后来才到的例外](./docs/how-to/revisit-evidence.md) ·
当前源码的 `mke revisit` 支持整张粘贴留条，逐处对读原页，再带上选中的依据写给下一班。

[体验引用溯源与失败回放](https://itao-ai.github.io/multimodal-knowledge-engine/) ·
[浏览证据工作台](./docs/evidence-workspace/index.html) ·
[运行离线 Viewer 样例](./docs/how-to/view-compiled-library.md) ·
[文档地图](./docs/README.md) ·
[稳定版 v0.1.7](https://github.com/iTao-AI/multimodal-knowledge-engine/releases/tag/v0.1.7)

[![证据体验展示公开 PDF 第 4 页的引用与原页预览](./docs/how-to/assets/evidence-tour-pdf.png)](https://itao-ai.github.io/multimodal-knowledge-engine/)

*演示使用公开 PDF、仓库视频样例与当前源码的实际检索、重处理失败和 Ask 无匹配回执。[演示源码](./docs/evidence-tour/)
也可离线运行、核对原文与复制引用。*

## 阅读本地资料并复制可追溯引用

先发现本地 Library 中的 active Source，选择文档或转录资料，再按页码或时间戳浏览 Evidence，
完整读取已存文本，最后回到原始资料核对引用。`CLI` 和 `stdio MCP` 使用同一套已验证的
active Publication。[Source 发现与阅读指南](./docs/how-to/discover-and-read-sources.md) 展示了这条路径，
包括预览不完整时的完整读取和引用校验。

对所选 Source 询问匹配 Evidence，可以使用
[单 Source CLI Ask](./docs/how-to/ask-within-one-source.md)，显式传入 Source/Publication。
它返回一页有界引用并说明 selection 完整性；找到 Evidence 不代表答案或命题已被证明。
指南中的普通 SDK 示例会校验所选引用的完整存储文本和 excerpt 字节窗口。

PDF 可以显式选择 Source v2 和 Export v3，查看文本／光栅图像的页范围，以及未观察或未返回的
观察结果。混合页会提醒涉及图像的问题需要核对原页；矢量图与图像含义不在观察范围内。
参见[无需 provider 的原生消费证明](./docs/how-to/observe-pdf-extraction-scope.md)。

离线阅读时，可以从已验证的导出快照生成单文件 HTML Viewer：选择 Source、沿页码或时间戳阅读，
再复制绑定 Source、Publication 和 Run 的引用。

[用仓库样例体验资料查看与引用](./docs/how-to/view-compiled-library.md)。

![Compiled Library Viewer 展示仓库测试资料](./docs/how-to/assets/compiled-library-viewer-repository-samples.png)

这是使用仓库测试资料实际生成的查看器页面。

## Evidence workspace / 证据工作台

导入 `Run` 完成来源处理并验证 `Evidence` 后激活 `Publication`，`Search` 和 `Ask` 读取已激活的集合。
导入失败或尚未完成时，原有 `Publication` 继续可用。

### 当前默认分支状态

稳定版 `v0.1.7` 已包含这个 Evidence workspace 和 MCP consumer failure-branch/recovery proof。
Source catalog/browsing 和 Compiled Library Viewer 可从当前源码仓库使用，尚未包含在 `v0.1.7` 中。
这个不可变 Release 保留其已记录的 Search、exact-read 和 recovery 契约。
参见 [v0.1.7 release notes](./docs/releases/v0.1.7.md)。
Source v2 / Export v3 的 PDF 观察也属于当前源码功能；默认 Source v1 和 Export v1 保持不变。
Scoped Search 和单 Source CLI Ask 属于当前源码功能；MCP 仍为十五个 tools。

### 五层关系

| 层 | 当前产品切片中的含义 |
|---|---|
| `Source` | 不可变的输入身份，包括源字节的 `content_fingerprint`。 |
| `Run` | 可观察的处理尝试，可以成功、失败或保持不可消费。 |
| `active Publication` | `Search` 和 `Ask` 唯一可以读取的已验证 `Evidence` 集合。 |
| `Evidence` | 带引用的 page 或 `timestamp_ms` 结果，并连接回 `Source`、`Publication` revision 和 `Run`。 |
| Consumer | `CLI`、`stdio MCP` 或 `Compiled Library Export`，读取同一套契约。 |

### 正常与恢复帧

这些页面仅用于展示仓库维护的 synthetic/demo proof/export 状态；其中的标识符是示意值，契约字段和
生命周期边界来自当前实现。

- [总览](./docs/evidence-workspace/evidence-workspace-overview.html) 展示 PDF 如何进入 active Publication。
- [检索与溯源](./docs/evidence-workspace/evidence-publication-search.html) 从时间戳引用追溯到 Source 和 Run。
- [恢复](./docs/evidence-workspace/evidence-insufficient-recovery.html) 展示失败的 Run 如何保留原有 active Publication。

<details>
<summary>查看检索和恢复截图</summary>

![证据工作台总览](./docs/evidence-workspace/evidence-workspace-overview.png)

![Evidence publication search](./docs/evidence-workspace/evidence-publication-search.png)

![Evidence insufficient recovery](./docs/evidence-workspace/evidence-insufficient-recovery.png)

</details>

![证据生命周期、发布条件和下游消费边界](./docs/how-to/assets/evidence-lifecycle.svg)

### 四条工程判断

1. 原始资料不是答案：`Run` 必须先验证候选输出，`Publication` 才能被消费。
2. `Provenance` 是结果的一部分：`mke.evidence_ref.v1` 携带 `Source`、content fingerprint、
   `active Publication` revision、`Run` 和 page 或 `timestamp_ms` locator。
3. 不完整工作必须安全收口：失败或部分处理保持 `active_publication_impact=unchanged`，无匹配
   `Ask` 返回 `insufficient_evidence`。
4. Agent consumer 的结果不能压成同一种失败：active 且穷尽的空结果以
   `selection.status=complete` 和 `matches=[]` 表示正常无匹配，应停止当前 Search 分支；
   `selection.status=capped` 表示已终止但并非穷尽，不能声称覆盖整个语料；过期 Evidence 返回
   `problem=evidence_not_found`，下一步是 `next_step=search_current_active_evidence`，应重新搜索
   当前 active Evidence，而不是重试旧身份。这些是现有契约边界上的 consumer 决策，不是
   aggregate-v1 字段。参见 [MCP 上下文完整性证明](./docs/how-to/run-mcp-context-completeness-proof.md)。

## 快速验证

```bash
uv sync --locked
uv run mke proof run
uv run mke demo --verify
```

重新生成并验证不依赖 provider 的文档投影：

```bash
UV_OFFLINE=1 uv run python scripts/generate_evidence_workspace.py --render
UV_OFFLINE=1 uv run python scripts/generate_evidence_workspace.py --verify
```

## MCP、Export、provenance 与 release 验证

- [Local Knowledge Proof](./docs/how-to/run-local-knowledge-proof.md) 在仓库 fixture PDFs 上验证
  stdio MCP ingest、active Publication Search、带引用 Ask 和 `insufficient_evidence`。
- [Evidence Provenance Proof](./docs/how-to/run-evidence-provenance-proof.md) 验证
  `mke.evidence_ref.v1` 的 Source/Publication/Run/locator graph。
- [Compiled Library Export](./docs/how-to/export-compiled-library.md) 将 active Publications
  写为 portable Markdown 和 authoritative Evidence JSONL。
- [Release verification](./docs/how-to/verify-release.md) 与当前 release notes 保留更完整的
  release 和 consumer 验证门槛。

## 系统架构

SQLite 是本地知识库的领域事实源，检索索引为可重建投影，原始 Assets 与导出 Artifacts 保持不可变；Python SDK、CLI 与本地 `stdio` MCP（`v0.1.7` 稳定版为 `10` 个工具，当前 `main` 源码为 `15` 个工具）共享同一应用服务契约（包含完整性感知的 `search_library_v2` 与精确回读的 `read_evidence_v1`），Search 与 Ask 只读取已发布的 `active Publications`：

```mermaid
flowchart TB
    LocalFiles["Local Files (PDF / Audio / Video)"] --> Source["Source"]
    Source --> Run["Observable Ingest Run"]
    Run --> Evidence["Evidence (Page / Timestamp)"]
    Evidence --> Publication["Active Publication (Atomic)"]
    Publication --> Projection["Rebuildable Projections (FTS5 + CJK Active Scan)"]

    Agent["Agent / IDE"] --> MCP["stdio MCP Server (v0.1.7: 10 / main: 15)"]
    CLI["CLI / Python SDK"] --> Contract["Shared Application Contract"]
    MCP --> Contract
    Contract --> App["MKE Application Service"]
    App --> Store[("SQLite Domain Store")]
    Projection --> Search["Search & Evidence-only Ask"]
    App --> Search
```

核心 CLI 与本地 `stdio` MCP 启动命令：

```bash
uv run mke --db .tmp/mke.sqlite ingest tests/fixtures/pdf/text-layer.pdf
uv run mke --db .tmp/mke.sqlite search trustworthy
uv run mke --db .tmp/mke.sqlite ask "publication active"
uv run mke --db .tmp/mke.sqlite mcp --allowed-root .
```

## 检索评测与科学取舍（E1 / E3 决策表）

MKE 用版本化评测集指导检索演进，不因方法更复杂就强行推入运行时：

- **E1 固定检索基线（24 题）**：16 道可回答题中 15 道在 Top 3 命中目标定位（`Recall@3 = 0.9375`，`MRR@5 = 0.9375`），8 道不可回答题 100% 正确拒答（`insufficient_evidence`）。
- **E3 中文与混合检索对照决策**：

| 阶段 | 实验结果 | 对运行时的影响 |
| :--- | :--- | :--- |
| **E3-F CJK active-scan** | `cjk-active-scan-overlap-v1` 通过全部门禁 | **已上线**（默认 owner-startup 检索策略） |
| **E3-C Dense 候选** | 完成 Qwen3 exact-cosine 对照评测 | comparison-only 评估证据，未推入运行时 |
| **E3-D RRF 融合** | **有效负例**：召回提升，但无答案拒答崩溃 | 明确拒绝上线（`candidate_failed`） |
| **E3-E Reranker / 相关性门控** | 开发集通过，但留出集门禁未通过 | 明确拒绝上线（`candidate_failed`） |

## 能力边界与历史契约

- **范围与版本区分**：本地优先（Local-first）的 Python SDK / CLI / `stdio` MCP 服务（`v0.1.7` 稳定版 `10` 工具，当前 `main` 源码 `15` 工具，早期 Source Discovery 历史记录曾为 `12` 工具），覆盖 PDF/媒体溯源、原子发布、单文件离线 HTML Viewer 导出及有界本地音频直入；不包含多租户云端托管、托管向量库或生产级扫描件 OCR。
- **完整契约与版本历史**：`v0.1.3`–`v0.1.7` 历史验证明细、`cjk_scan_budget_exceeded` 引导、Compiled Library Export v2/v3、LLM Wiki 兼容性证据及完整 release 验证命令，统一归档于 [契约与版本历史参考（中文）](./docs/reference/contracts-and-history-cn.md) / [English Reference](./docs/reference/contracts-and-history.md) 与 [MCP 契约参考](./docs/reference/mcp-contract.md)。

## 文档导航与开源许可

- [Release notes](./docs/releases/v0.1.7.md)
- [文档地图](./docs/README.md) · [系统架构](./docs/explanation/architecture.md) · [本地 MCP 使用指南](./docs/how-to/use-mke-mcp.md) · [离线资料库查看器](./docs/how-to/view-compiled-library.md) · [检索评测指南](./docs/how-to/run-retrieval-evaluation.md) · [研发规范 (AGENTS.md)](./AGENTS.md) · [安全说明](./SECURITY.md)
- License: [MIT](./LICENSE)
