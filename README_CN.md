# Multimodal Knowledge Engine

[English](./README.md) | [中文](./README_CN.md)

检索文档与媒体等本地原始资料，再沿每条结果回到对应页码或时间戳。MKE 通过 CLI 和 stdio MCP
为读者与 Agent 提供同一套可追溯证据。

[体验引用溯源与失败回放](https://itao-ai.github.io/multimodal-knowledge-engine/) ·
[浏览证据工作台](./docs/evidence-workspace/index.html) ·
[运行离线 Viewer 样例](./docs/how-to/view-compiled-library.md) ·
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

## Detailed contracts and history / 详细契约与历史

下面保留详细 release record、proof 命令、contracts、边界和 implementation history；它们是
evidence reference，不是额外 runtime surface。

`v0.1.7` 保持 completeness-aware local stdio MCP Agent path 为当前入口，延续成功 PDF
intake-report publication 原子化，并记录有界 MCP consumer recovery 与 CJK scan-budget mapping：
`search_library_v2` 报告有界 selection completeness，`read_evidence_v1` 重建 exact active
Evidence 并校验最终 digest。正常无匹配、capped 非穷尽选择和 `evidence_not_found` recovery
保持区分；`cjk_scan_budget_exceeded` 指向 `narrow_query_or_use_projection_strategy`。Equal-score
order 是确定性的；这不构成 relevance improvement 或 runtime promotion 声明。参见
[v0.1.7](./docs/releases/v0.1.7.md)。

`v0.1.4` 增加有界 direct-audio intake：本地 MP3、WAV/PCM 和 M4A/AAC clips 可进入同一 Evidence
生命周期。它保留 Compiled Library Export、strict Evidence provenance 和 external same-wheel
Python 3.12/3.13 source-pack proof，同时保持同一条收窄的 runtime 边界：可观察 ingest Runs、active
Publication Search、evidence-only Ask、retrieval evaluation artifacts，以及 Python、CLI 和 stdio
MCP server 共享的一套 application service contract。它不是托管 RAG 平台。

## v0.1.4 已验证能力

| 能力 | 验证证据 |
|---|---|
| Evidence 生命周期 | 成功 Run 可以发布 Evidence；失败或部分处理不会进入可检索状态。 |
| text-layer PDF + short video fixture ingest | proof/demo fixtures 覆盖 text-layer PDF ingest 和文档化的短本地视频 fixture。 |
| active-Publication Search | Search 读取 active Publications，并返回稳定页码或时间戳 Evidence。 |
| evidence-only Ask / insufficient_evidence | Ask 返回带引用的 Evidence 或 `insufficient_evidence`；当前 slice 不做 LLM answer generation。 |
| CLI + stdio MCP same application contract | CLI commands 和 MCP tools 使用同一 application service layer。 |
| Real stdio MCP local knowledge proof | 两份 synthetic PDF 通过 MCP ingest、published Runs、active Publication Search、带引用 Ask 和 `insufficient_evidence` 完成闭环。 |
| cjk-active-scan-overlap-v1 default owner-startup strategy | `cjk-active-scan-overlap-v1` 是已发布的 owner-startup CJK retrieval default。 |
| proof/demo/installed-wheel consumer smoke | `mke proof run`、`mke demo --verify` 和 installed-wheel consumer smoke 都是 release gates。 |
| Evidence provenance | `list_libraries_v1`、`search_library_v1` 和 `ask_library_v1` 返回 strict portable `mke.evidence_ref.v1`。 |
| external source-pack proof | same wheel on Python 3.12/3.13，通过 official MCP SDK 在 fresh environments 中完成证明。 |
| owner lifecycle and runtime hardening | deadlines、bounded output、cancellation、subprocess cleanup、stable redacted failures 和 atomic transitions 已加固。 |
| Compiled Library Export | Active Publications 通过 `mke.compiled_library_export.v1`、readable `mke.compiled_markdown.v1` 和 authoritative `mke.evidence_ref.v1` JSONL 导出。 |
| Bounded direct audio | Cache-only MP3、WAV/PCM 和 M4A/AAC clips 在 15 minutes、100 MiB 上限内，通过显式 supervised Darwin arm64 owner 发布 timestamp Evidence。 |
| PDF OCR Phase 0 evidence | PP-OCRv6 medium 是 selected production-planning baseline；PaddleOCR-VL 1.6 是 validated comparison candidate。This is not production OCR。 |

```mermaid
flowchart TB
    subgraph Inputs["Local Knowledge Inputs"]
        LocalFiles["Local Files"]
    end

    subgraph Interfaces["Interfaces"]
        Agent["Agent / Tool Client"]
        CLI["CLI"]
        MCP["stdio MCP Server"]
    end

    subgraph Application["Application Boundary"]
        App["MKE Application Service"]
        Contract["Shared CLI / MCP Contract"]
        Strategy["Owner-startup Retrieval Strategy"]
    end

    subgraph Lifecycle["Ingestion And Publication Lifecycle"]
        Source["Source"]
        Run["Observable Ingest Run"]
        Evidence["Evidence"]
        Publication["Active Publication"]
    end

    subgraph Authority["Domain Authority"]
        Store[("SQLite Domain Store")]
        Assets[("Immutable Assets")]
        Artifacts[("Immutable Artifacts")]
    end

    subgraph Runtime["Retrieval Runtime"]
        Projection["Rebuildable Retrieval Projections"]
        FTS["Active Evidence FTS"]
        CJK["cjk-active-scan-overlap-v1"]
        Search["Search"]
        Ask["Evidence-only Ask"]
    end

    subgraph Evaluation["Evaluation And Release Evidence"]
        Baselines["E1 / E3 baselines"]
        Dense["Dense candidate artifact"]
        RRF["RRF valid negative"]
        Reranker["Relevance gate / reranker artifact"]
        Proof["proof / demo / consumer smoke"]
        Comparison["Comparison-only Evidence"]
    end

    LocalFiles --> Source
    Agent --> MCP
    CLI --> Contract
    MCP --> Contract
    Contract --> App
    App --> Strategy
    App --> Run
    Source --> Run
    Run --> Evidence
    Evidence --> Publication
    Publication --> Projection
    Projection --> FTS
    Projection --> CJK
    Strategy --> FTS
    Strategy --> CJK
    FTS --> Search
    CJK --> Search
    Search --> Ask
    Store --> App
    Assets --> Run
    Artifacts --> Evidence
    Baselines -. recorded evidence .-> Comparison
    Dense -. comparison-only .-> Comparison
    RRF -. comparison-only .-> Comparison
    Reranker -. comparison-only .-> Comparison
    Proof -. release gate .-> Contract
```

SQLite 是 first Pilot 的 domain truth。Retrieval indexes 是可重建 projections，Assets 和
Artifacts 不可变，Search/Ask 只读取 active Publications。

## v0.1.4 工程深度

`v0.1.4` 的产品面很小，但它验证了系统可审计性的关键部分：Evidence 生命周期、active Publication
切换、CLI/MCP application service contract、Evidence provenance、external source-pack proof、
same-wheel Python 3.12/3.13 verification、owner lifecycle and runtime hardening，以及记录已接受和已拒绝
retrieval candidates 的 retrieval evaluation artifacts；还包括 bounded direct-audio timestamp
Evidence 与 Compiled Library Export v2。PDF OCR Phase 0 是 bounded planning evidence；this is not
production OCR、public OCR runtime 或 provider promotion。OCR 仍排除。

| Retrieval evidence | v0.1.4 状态 | 边界 |
|---|---|---|
| 已发布 runtime | lexical search 加 `cjk-active-scan-overlap-v1` owner-startup CJK active scan。 | Search/Ask/MCP 通过同一 application service 读取 active Publication Evidence。 |
| Comparison-only evidence | dense exact-cosine、RRF fusion、relevance gate / reranker artifacts 已记录。 | 它们不改变 normal Search、Ask、MCP 或 runtime default。 |
| 不包含 | query rewrite、HyDE、HTTP/UI 和 API adapters。 | Production OCR remains excluded；它们不是 `v0.1.4` runtime behavior 或 release claims。 |

### 完整 release verification

完整 release verification 命令集：

```bash
uv run pytest -q
uv run ruff check .
uv run pyright
uv build
uv run mke proof run
uv run mke demo --verify
uv run python scripts/release_presentation_audit.py --root .
uv run python scripts/release_consumer_smoke.py \
  --wheel dist/multimodal_knowledge_engine-0.1.7-py3-none-any.whl --json
```

## Local Knowledge Proof

仓库包含一条公开安全的 synthetic Agent-callable local knowledge proof。它启动真实 stdio MCP
server，通过 MCP tools 导入两份本地 PDF、检查 Runs，并验证 active Publication Search、带引用的
evidence-only Ask 和 `insufficient_evidence`。

```bash
UV_OFFLINE=1 uv run python scripts/local_knowledge_proof.py
```

这条 proof 离线运行且不使用模型。报告只包含聚合结果，不输出本地路径、临时标识符或 Evidence
原文。详见 [Run The Local Knowledge Proof](./docs/how-to/run-local-knowledge-proof.md)。

## CLI 与 MCP

通用 Agent consumer 可以显式选择 `list_libraries_v1`、`search_library_v1` 和
`ask_library_v1` strict read-only provenance contract。Search 与 Ask 共享
`mke.evidence_ref.v1`，把 Evidence 连接到 Source、source-byte `content_fingerprint`、active
Publication revision、producing Run、locator 和 text，同时保持五个 legacy tools 不变。

```bash
UV_OFFLINE=1 uv run python scripts/evidence_provenance_proof.py
```

核心 CLI 路径使用本地 SQLite database：

```bash
uv run mke --db .tmp/mke.sqlite ingest tests/fixtures/pdf/text-layer.pdf
uv run mke --db .tmp/mke.sqlite search trustworthy
uv run mke --db .tmp/mke.sqlite ask "publication active"
uv run mke --db .tmp/mke.sqlite run get <run_id>
```

Agent-facing MCP server 通过 stdio 运行，并复用同一 application service layer：

```bash
uv run mke --db .tmp/mke.sqlite mcp --allowed-root .
```

MCP tools 可以导入 allowed local files、检查 Runs、Search active Evidence，以及执行
evidence-only Ask。MCP request 不能覆盖 provider、model、download policy 或 request-time
retrieval strategy。

## 当前 CJK Runtime

`cjk-active-scan-overlap-v1` 是已发布 runtime default。它会用 numeric policy 编译每个 query：

- compiled non-empty query 始终走 active FTS5，包括 zero-hit；
- eligible compiled-empty CJK query 使用 active Publication Evidence 上的有界扫描；
- ineligible compiled-empty query 返回稳定 validation result。

Active scan 不创建 persistent CJK projection，也不需要 migration。主要 rollback strategy 是
`numeric-grouping-v1`；`current` 保留为更底层 rollback。

```bash
uv run mke --db .tmp/mke.sqlite \
  --retrieval-strategy cjk-active-scan-overlap-v1 \
  search "蓝湖缓存服务 不完整索引"
```

## E3 Release Decision Table

| Stage | Result | Runtime impact |
|---|---|---|
| E3-A Chinese baseline | Baseline recorded; current lexical miss modes identified. | None |
| E3-B CJK lexical candidate | `cjk-trigram-overlap-v1` comparison passed. | None |
| E3-F CJK active-scan runtime | `cjk-active-scan-overlap-v1` promoted as default owner-startup strategy. | Shipped runtime |
| E3-C dense candidate | Qwen3 exact-cosine dense comparison completed; E3-D eligible. | None |
| E3-D RRF fusion | Valid negative; recall improved but refusal collapsed. | None |
| E3-E relevance gate/reranker | Development passed, holdout observed, holdout gate failed. | None |

E3-C dense、E3-D RRF、E3-E relevance-gate/reranker 在 `v0.1.3` 中都是 comparison-only
evidence，不是 runtime behavior。它们不改变 Search、Ask、MCP、owner startup、Publication、
ingestion 或 runtime defaults。

## 边界

`v0.1.3` 不包含 dense retrieval execution、hybrid/RRF execution、reranker execution、query
rewrite、HyDE、segmentation rewrite、scanned-PDF OCR、任意视频处理、HTTP、UI、public API
adapter、LangChain、LlamaIndex、LangGraph、Milvus、Redis、pgvector、bundled model weights 或托管
多租户协调。

可选 local transcription 和 embedding 路径仍是显式 operator action。它们不是 core proof、demo、
CLI ingest、MCP execution 或 consumer smoke 的要求。

## Compiled Library Export

本次 release 新增确定性的只读 `mke library export` 命令。它把每个 active Publication
写为可移植 Markdown，并写出对应的 `mke.evidence_ref.v1` JSONL sidecar。Markdown 是便于阅读的
derivative；JSONL record 仍是精确 page 或 timestamp provenance 的 machine authority。导出包含
active Publication text 和 provenance，不包含原始 Source bytes，也不重建 layout。

> MKE can deterministically export active Publications as portable Markdown with exact page or
> timestamp Evidence provenance, validated through an installed-wheel external consumer proof.

v0.1.3 的 generic proof 未验证 LLM Wiki compatibility；下方记录了单独的 post-release
acceptance evidence。

### Post-Release LLM Wiki Compatibility Evidence

> 导出的 Markdown 已在隔离的 LLM Wiki 工作流中完成摄取与编译，并保留了回到 MKE 权威
> content fingerprint 和 Evidence sidecar 的路径，供本地 Agent 使用。

这项证据不会使 LLM Wiki 成为 MKE dependency 或 Evidence authority，也不提供 bundled
adapter、automatic sync、hosted service 或 production deployment，也不证明真实用户采用或通用多模态理解。LLM
Wiki compatibility 并非由 v0.1.3 交付。

固定 synthetic acceptance 通过只读 isolated local query route 各运行一次 page query 和
timestamp query。两个精确响应都经由不可变的 exported Markdown 回到 canonical manifest 和
`mke.evidence_ref.v1` sidecar。OCR Phase 0 仍只记录有界本地 viability evidence，不是
production OCR。

参见 [Export A Compiled Library](./docs/how-to/export-compiled-library.md) 和
[View A Compiled Library Export Offline](./docs/how-to/view-compiled-library.md) 了解直接打开的
离线阅读器，再参见
[Run The Compiled Library Export Proof](./docs/how-to/run-compiled-library-export-proof.md)。

## Bounded Direct Audio

Direct audio 是有界的 v0.1.4 capability。它在 Darwin arm64 上通过显式准备的 cache-only
owner，增加 MP3、WAV/PCM、M4A/AAC voice note 与 clip/excerpt 摄取。owner 必须提供正整数
supervision value；MKE 不提供 runtime budget 默认值、推荐值或 SLA。

先运行 offline model-free proof，再按 [Use bounded direct audio](docs/how-to/use-direct-audio.md)
完成 Python、CLI、stdio MCP 与 explicit Export v2 golden paths。独立的
[installed-wheel proof guide](docs/how-to/run-direct-audio-proof.md) 记录了一次单独授权的 terminal
observation：它在 Darwin arm64 上使用 fixed MP3、WAV 和 M4A fixtures、prepared cache-only
faster-whisper model 与 bounded supervision，返回 `status=passed` / `canonical=true`，覆盖 Python、
CLI、stdio MCP、published Runs、timestamp Evidence、Search/Ask、Export v2、network denial 与 cleanup。
这不证明 transcript accuracy、production SLA、hosted production、cross-platform support、arbitrary
media support、hostile-media sandbox、business adoption 或 real-user outcomes。

## 文档

- [Release notes](./docs/releases/v0.1.7.md)
- [Verify The Release](./docs/how-to/verify-release.md)
- [Documentation index](./docs/README.md)
- [Run The Local Product Proof](./docs/how-to/run-local-product-proof.md)
- [Run The Local Knowledge Proof](./docs/how-to/run-local-knowledge-proof.md)
- [Use MKE As A Local MCP Server](./docs/how-to/use-mke-mcp.md)
- [MCP Contract Reference](./docs/reference/mcp-contract.md)
- [Run The Evidence Provenance Proof](./docs/how-to/run-evidence-provenance-proof.md)
- [Enable Bounded CJK Retrieval](./docs/how-to/enable-cjk-retrieval.md)
- [Run Retrieval Evaluation](./docs/how-to/run-retrieval-evaluation.md)
- [Run The Chinese Retrieval Evaluation](./docs/how-to/run-chinese-retrieval-evaluation.md)
- [Prepare Local Embeddings](./docs/how-to/prepare-local-embeddings.md)
- [Evaluate The Dense Retrieval Candidate](./docs/how-to/evaluate-dense-retrieval.md)
- [Evaluate The Hybrid RRF Retrieval Candidate](./docs/how-to/evaluate-hybrid-rrf-retrieval.md)
- [Evaluate The Relevance Gate Reranker Candidate](./docs/how-to/evaluate-relevance-gate-reranker.md)
- [Export A Compiled Library](./docs/how-to/export-compiled-library.md)
- [View A Compiled Library Export Offline](./docs/how-to/view-compiled-library.md)
- [Run The Compiled Library Export Proof](./docs/how-to/run-compiled-library-export-proof.md)

长期架构决策在 [docs/decisions/](./docs/decisions/)。已批准的实施历史在
[docs/superpowers/](./docs/superpowers/)。

## 开发

```bash
uv run pytest -q
uv run ruff check .
uv run pyright
uv build
```

开发流程见 [CONTRIBUTING.md](./CONTRIBUTING.md)，安全漏洞报告方式见 [SECURITY.md](./SECURITY.md)。

## License

MIT，详见 [LICENSE](./LICENSE)。
## MCP 上下文完整性

十二工具清单、完整性语义、精确 Evidence 读取契约与稳定恢复操作统一维护在
[MCP 契约参考](./docs/reference/mcp-contract.md)。安装 wheel 后的验证方式见
[MCP 上下文完整性证明](./docs/how-to/run-mcp-context-completeness-proof.md)。

## 发现并读取 Active Sources

当前 source checkout 新增 `list_sources_v1`、`browse_source_evidence_v1`，组成十二工具 stdio MCP
清单，并提供 `mke sources list`、`mke source browse`、`mke evidence read`。选择明确的
Source/Publication 后，按 page 或 timestamp 浏览已存储 Evidence，再使用原有 `read_evidence_v1`
验证完整 UTF-8 字节、digest 与 citation provenance。

[独立混合 PDF / sidecar 示例](./docs/how-to/discover-and-read-sources.md)披露实际 text-layer coverage、
数组省略和 `not_observed` transcript provenance。新增能力属于当前 checkout；不改写稳定 v0.1.7
发布记录，也不宣称新的 installed-wheel / dual-Python proof。
