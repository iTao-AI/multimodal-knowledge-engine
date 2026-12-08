import json
from pathlib import Path

ROOT = Path(__file__).parents[2]
FIRST_RUN = """uv sync --locked &&
uv run mke eval retrieval-chinese \\
  --protocol tests/fixtures/retrieval-chinese-v1/protocol.json"""


def test_first_run_block_is_synchronized() -> None:
    for relative in (
        "docs/tutorials/getting-started.md",
        "docs/how-to/run-chinese-retrieval-evaluation.md",
    ):
        assert FIRST_RUN in (ROOT / relative).read_text()

    archives = {
        "README.md": "docs/reference/contracts-and-history.md",
        "README_CN.md": "docs/reference/contracts-and-history-cn.md",
    }
    for relative in ("README.md", "README_CN.md", "docs/README.md"):
        text = (ROOT / relative).read_text(encoding="utf-8")
        if relative in archives:
            assert archives[relative] in text
            text = text + "\n" + (ROOT / archives[relative]).read_text(encoding="utf-8")
        assert (
            "docs/how-to/run-chinese-retrieval-evaluation.md" in text
            or "./how-to/run-chinese-retrieval-evaluation.md" in text
        )


def test_documented_metrics_match_canonical_artifact() -> None:
    artifact = json.loads(
        (
            ROOT
            / "benchmarks/retrieval/retrieval-chinese-v1-baseline.json"
        ).read_text()
    )
    guide = (
        ROOT / "docs/how-to/run-chinese-retrieval-evaluation.md"
    ).read_text()

    for key in ("recall_at_1", "recall_at_5", "mrr_at_5", "ndcg_at_10"):
        value = artifact["metrics"][key]["value"]
        assert f"`{value:.6f}`" in guide
    assert artifact["miss_symptom_counts"] == {
        "compiled_clauses_absent_from_direct_page": 2,
        "compiled_query_empty": 25,
        "distractor_ranked_ahead": 1,
        "matching_direct_page_not_returned": 2,
    }
    assert "25 `compiled_query_empty`" in guide


def test_documented_e3b_metrics_match_canonical_artifact() -> None:
    artifact = json.loads(
        (
            ROOT
            / "benchmarks/retrieval/cjk-trigram-overlap-v1-comparison.json"
        ).read_text()
    )
    guide = (
        ROOT / "docs/how-to/run-chinese-retrieval-evaluation.md"
    ).read_text()

    comparison = artifact["comparison"]
    for key in ("recall_at_5", "ndcg_at_10"):
        current = comparison["current_metrics"][key]["value"]
        candidate = comparison["candidate_metrics"][key]["value"]
        assert f"`{current:.6f}`" in guide
        assert f"`{candidate:.6f}`" in guide

    assert artifact["candidate"]["id"] == "cjk-trigram-overlap-v1"
    assert comparison["candidate_status"] == "passed"
    assert "cjk-trigram-overlap-v1" in guide
    assert "evaluation-only SQLite FTS5 `trigram` projection" in guide


def test_public_docs_describe_e3f_without_overclaiming_cjk_support() -> None:
    text = "\n".join(
        (ROOT / relative).read_text()
        for relative in (
            "README.md",
            "README_CN.md",
            "docs/how-to/run-chinese-retrieval-evaluation.md",
            "docs/reference/cli.md",
            "docs/reference/contracts.md",
            "docs/explanation/architecture.md",
            "docs/how-to/enable-cjk-retrieval.md",
        )
    )

    assert "FTS5 lexical" in text
    assert "ASCII-oriented" in text
    assert "sqlite_fts5_default_bm25" in text
    assert "cjk-active-scan-overlap-v1" in text
    assert "compiled-empty" in text
    assert "owner-startup" in text
    assert "E3-C through E3-E comparisons are artifact-bound evaluations" in text
    assert "do not change the runtime default" in text
    assert "does not establish broad CJK support" in " ".join(text.split())


def test_cjk_runtime_how_to_documents_safe_routing_and_rollback() -> None:
    guide = (ROOT / "docs/how-to/enable-cjk-retrieval.md").read_text()

    assert "--retrieval-strategy cjk-active-scan-overlap-v1" in guide
    assert "compiled non-empty" in guide
    assert "FTS-only" in guide
    assert "--retrieval-strategy numeric-grouping-v1" in guide
    assert "retrieval doctor" in guide
    assert "retrieval rebuild" in guide
    assert "scripts/cjk_active_scan_demo.py" in guide


def test_e3b_implementation_plan_uses_current_cli_commands() -> None:
    plan = (
        ROOT
        / "docs/superpowers/plans/"
        "2026-06-26-cjk-lexical-candidate-implementation.md"
    ).read_text()

    assert "tests/fixtures/eval/retrieval/manifest.json" not in plan
    assert "--manifest tests/fixtures/retrieval-eval-v1.json" in plan
    assert "uv run mke eval retrieval-cjk-lexical \\\n" in plan
    assert "--protocol tests/fixtures/retrieval-chinese-v1/protocol.json" in plan
    assert "--candidate cjk-trigram-overlap-v1" in plan
