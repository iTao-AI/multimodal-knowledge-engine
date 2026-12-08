import re
from collections.abc import Callable
from pathlib import Path

import pytest

HOW_TO = Path("docs/how-to/run-consumer-source-pack-proof.md")
DETERMINISTIC_ORDER_HOW_TO = Path(
    "docs/how-to/run-deterministic-retrieval-order-proof.md"
)
README = Path("README.md")
README_ARCHIVE = Path("docs/reference/contracts-and-history.md")


def _readme_with_archive() -> str:
    root_text = README.read_text(encoding="utf-8")
    assert "docs/reference/contracts-and-history.md" in root_text
    return root_text + "\n" + README_ARCHIVE.read_text(encoding="utf-8")
DOCS_INDEX = Path("docs/README.md")
SPEC = Path("docs/superpowers/specs/2026-07-12-consumer-ready-source-pack-proof-design.md")
PLAN = Path("docs/superpowers/plans/2026-07-12-consumer-ready-source-pack-proof-implementation.md")
PLAN_REVIEW = Path(
    "docs/superpowers/reviews/2026-07-12-consumer-ready-source-pack-proof-plan-review.md"
)
HOW_TO_LINK = "docs/how-to/run-consumer-source-pack-proof.md"
SUCCESS_FIELDS = frozenset(
    {
        "proof",
        "status",
        "manifest_schema",
        "evidence_schema",
        "pack_id",
        "source_count",
        "published_run_count",
        "active_publication_count",
        "active_evidence_count",
        "observed_states",
        "installed_identity",
        "external_isolation",
        "strict_schema_validation",
        "search_ask_projection_equal",
        "exact_manifest_mapping",
        "fresh_store_mapping",
        "redaction",
        "cleanup",
    }
)
FAILURE_CODES = frozenset(
    {
        "source_pack_manifest_invalid",
        "source_pack_identity_mismatch",
        "wheel_build_failed",
        "environment_create_failed",
        "install_failed",
        "installed_identity_failed",
        "external_isolation_failed",
        "consumer_schema_invalid",
        "consumer_payload_invalid",
        "manifest_mapping_missing",
        "manifest_mapping_ambiguous",
        "manifest_locator_mismatch",
        "observation_state_mismatch",
        "mcp_startup_timeout",
        "mcp_tool_timeout",
        "mcp_transport_failed",
        "server_exit_nonzero",
        "command_output_exceeded",
        "candidate_artifact_invalid",
        "cleanup_failed",
        "proof_failed",
    }
)


def normalized(text: str) -> str:
    return " ".join(text.split())


def _backtick_tokens_between(text: str, start: str, end: str) -> frozenset[str] | None:
    match = re.search(
        re.escape(start) + r"(?P<body>.*?)" + re.escape(end),
        normalized(text),
        re.DOTALL,
    )
    if match is None:
        return None
    return frozenset(re.findall(r"`([a-z][a-z0-9_]*)`", match.group("body")))


def _consumer_navigation_paragraphs(text: str) -> list[str]:
    matches = re.findall(
        r"(?:^|\n)(?:The |- )\[Run The Consumer Source-Pack Proof\]\([^)]+\)"
        r".*?(?=\n\n|\Z)",
        text,
        flags=re.DOTALL,
    )
    return matches


def documentation_violations(how_to: str, readme: str, docs_index: str) -> list[str]:
    violations: list[str] = []
    success_fields = _backtick_tokens_between(
        how_to,
        "A successful command emits one JSON object with exactly these fields:",
        "The consumer validates",
    )
    if success_fields != SUCCESS_FIELDS:
        violations.append("success_fields")

    failure_codes = _backtick_tokens_between(
        how_to,
        "The stable codes are",
        "These are stable redacted failures",
    )
    if failure_codes != FAILURE_CODES:
        violations.append("failure_codes")

    readme_navigation = _consumer_navigation_paragraphs(readme)
    docs_navigation = _consumer_navigation_paragraphs(docs_index)
    if len(readme_navigation) != 1:
        violations.append("readme_navigation")
    if len(docs_navigation) != 1:
        violations.append("docs_navigation")

    gate = "historical `v0.1.4` release-candidate verification gate"
    if gate not in normalized(how_to).lower():
        violations.append("how_to_release_candidate_gate")
    if any(gate not in normalized(paragraph).lower() for paragraph in readme_navigation):
        violations.append("readme_release_candidate_gate")
    if any(gate not in normalized(paragraph).lower() for paragraph in docs_navigation):
        violations.append("docs_release_candidate_gate")

    scoped_text = normalized(
        "\n".join(
            (
                how_to,
                *readme_navigation,
                *docs_navigation,
            )
        )
    ).lower()
    for label, required in (
        ("release_candidate_gate", "historical `v0.1.4` release-candidate verification gate"),
        ("final_wheel_boundary", "not the final tagged `v0.1.4` release wheel"),
        ("release_asset_boundary", "not a github release asset"),
        ("pypi_boundary", "not a pypi artifact"),
        ("deployment_boundary", "not a deployment"),
        ("production_boundary", "not proof of production adoption"),
    ):
        if required not in scoped_text:
            violations.append(label)
    for allowed_boundary in (
        "historical `v0.1.4` release-candidate verification gate",
        "not the final tagged `v0.1.4` release wheel",
        "not a github release asset",
        "not a release or pypi artifact",
        "not a pypi artifact",
        "not a deployment",
        "not proof of production adoption",
    ):
        scoped_text = scoped_text.replace(allowed_boundary, "")
    for label, pattern in (
        ("final_wheel_claim", r"\bfinal tagged `?v0\.1\.2`? release wheel\b"),
        ("release_asset_claim", r"\bgithub release asset\b"),
        ("pypi_claim", r"\bpypi (?:artifact|proof)\b"),
        ("deployment_claim", r"\bdeploy(?:ment|s|ed|ing)?\b"),
        ("production_claim", r"\bproduction adoption\b"),
    ):
        if re.search(pattern, scoped_text, re.IGNORECASE):
            violations.append(label)
    return violations


def _add_success_field(text: str) -> str:
    return text.replace("and\n  `cleanup`.", "`cleanup`, and `unexpected_field`.")


def _add_failure_code(text: str) -> str:
    return text.replace(
        "`cleanup_failed`,\nand `proof_failed`.",
        "`cleanup_failed`, `unexpected_code`,\nand `proof_failed`.",
    )


def _claim_final_release_wheel(text: str) -> str:
    return text.replace(
        "not the final tagged `v0.1.4` Release wheel",
        "the final tagged `v0.1.4` Release wheel",
    )


def _remove_release_candidate_gate(text: str) -> str:
    return re.sub(
        r"a historical\s+`v0\.1\.4`\s+release-candidate\s+verification\s+gate",
        "an optional local check",
        text,
    )


def _add_pypi_claim(text: str) -> str:
    return text + "\nThis is a PyPI proof.\n"


def _add_deployment_claim(text: str) -> str:
    return text + "\nThis proof deploys MKE.\n"


def test_consumer_source_pack_how_to_documents_exact_command_and_contract() -> None:
    text = HOW_TO.read_text(encoding="utf-8")
    prose = normalized(text)

    for required in (
        "scripts/consumer_source_pack_proof.py",
        "mke.consumer_source_pack_manifest.v1",
        "mke.evidence_ref.v1",
        "content_fingerprint",
        "Python 3.12",
        "Python 3.13",
        "source-built",
        "current source checkout",
        "What This Proves",
        "What This Does Not Prove",
        "official MCP SDK",
        "fresh environments",
        "lock-derived",
        "external working directory",
        "external consumer assets",
        "stable redacted failures",
        "shared OS principal",
        "OS sandbox",
    ):
        assert required in prose

    assert "UV_OFFLINE=1 uv run python scripts/consumer_source_pack_proof.py" in text
    assert '--python "$(command -v python3.12)"' in text
    assert '--python "$(command -v python3.13)"' in text
    assert "--json" in text
    assert "builds the current source checkout once" in prose
    assert "same wheel" in prose
    assert "prepared uv cache" in prose
    assert "online provisioning/prewarm step" in prose
    assert "empty machine" in prose
    assert "air-gapped" in prose


def test_consumer_source_pack_how_to_documents_candidate_artifact_handoff() -> None:
    text = HOW_TO.read_text(encoding="utf-8")
    prose = normalized(text)

    assert (
        'UV_OFFLINE=1 uv run python scripts/consumer_source_pack_proof.py \\\n'
        '  --python "$(command -v python3.12)" \\\n'
        '  --python "$(command -v python3.13)" \\\n'
        '  --candidate-output artifacts/m4b-candidate \\\n'
        "  --json"
    ) in text
    for field in (
        "schema_version",
        "repository",
        "source_commit",
        "package_name",
        "package_version",
        "wheel_filename",
        "wheel_bytes",
        "wheel_sha256",
        "requires_python",
        "consumer_proof_schema",
        "consumer_proof_status",
        "proof_input_wheel_sha256",
        "receipt_sha256",
    ):
        assert f"`{field}`" in text
    for required in (
        "operator-supplied local output",
        "not uploaded by the workflow",
        "not a Release or PyPI artifact",
        "exact merged clean commit",
        "mke.candidate_artifact_receipt.v1",
        "canonical SHA-256",
        "40 lowercase hexadecimal",
        "64 lowercase hexadecimal",
        "immutable tracked snapshot",
        "same clean HEAD",
        "atomic no-replace",
    ):
        assert required in prose


def test_consumer_source_pack_how_to_links_durable_claim_authority() -> None:
    text = HOW_TO.read_text(encoding="utf-8")
    prose = normalized(text)

    assert (
        "run-deterministic-retrieval-order-proof.md"
        in text
    )
    assert (
        "normal source-pack flow does not create the durable "
        "Task 8R attempt claim"
        in prose
    )
    assert (
        "deterministic retrieval-order guide owns the preclaim "
        "rejection and terminal durable-attempt rules"
        in prose
    )


def test_deterministic_order_how_to_distinguishes_started_and_invalid_claims() -> None:
    prose = normalized(
        DETERMINISTIC_ORDER_HOW_TO.read_text(encoding="utf-8")
    ).lower()

    assert (
        "any preexisting regular entry at the lexical claim slot means "
        "the durable attempt already started"
    ) in prose
    assert "do not read it to authorize a retry" in prose
    assert "retain the claim and stop" in prose
    assert (
        "a no-replace race winner that leaves a complete regular claim "
        "is also already-started"
    ) in prose
    assert (
        "symlink, nonregular, malformed, or preclaim path-authority "
        "failure remains claim-invalid"
    ) in prose


def test_consumer_source_pack_how_to_documents_closed_public_output() -> None:
    text = HOW_TO.read_text(encoding="utf-8")

    for success_field in (
        "proof",
        "status",
        "manifest_schema",
        "evidence_schema",
        "pack_id",
        "source_count",
        "published_run_count",
        "active_publication_count",
        "active_evidence_count",
        "observed_states",
        "installed_identity",
        "external_isolation",
        "strict_schema_validation",
        "search_ask_projection_equal",
        "exact_manifest_mapping",
        "fresh_store_mapping",
        "redaction",
        "cleanup",
    ):
        assert f"`{success_field}`" in text

    assert '{"status":"failed","code":"<stable_code>"}' in text
    assert "paths, identifiers, Evidence text, filenames, stderr, tracebacks" in text


def test_consumer_source_pack_docs_state_exact_output_ownership_boundary() -> None:
    how_to = normalized(HOW_TO.read_text(encoding="utf-8"))
    assert "Controller subprocess stdout and stderr are hard bounded" in how_to
    assert "MCP server stderr is hard bounded" in how_to
    assert "Raw MCP stdout framing is owned by the official MCP SDK" in how_to
    assert "is not claimed to be hard-capped before SDK parsing" in how_to
    assert "Structured Search and Ask payloads are bounded after parsing" in how_to

    for path in (SPEC, PLAN, PLAN_REVIEW, HOW_TO):
        text = path.read_text(encoding="utf-8")
        assert "max_transport_bytes" not in text
        assert "--max-transport-bytes" not in text


def test_consumer_source_pack_navigation_is_minimal_and_discoverable() -> None:
    readme = _readme_with_archive()
    docs_index = DOCS_INDEX.read_text(encoding="utf-8")

    assert f"[Run The Consumer Source-Pack Proof](./{HOW_TO_LINK})" in readme
    assert "source-built regression and consumer proof for the current source checkout" in readme
    assert (
        "[Run The Consumer Source-Pack Proof](./how-to/run-consumer-source-pack-proof.md)"
        in docs_index
    )
    assert (
        "source-built regression and consumer proof for the current source checkout"
        in docs_index
    )


def test_consumer_source_pack_docs_preserve_release_candidate_boundary() -> None:
    text = normalized(
        "\n".join(
            (
                HOW_TO.read_text(encoding="utf-8"),
                _readme_with_archive(),
                DOCS_INDEX.read_text(encoding="utf-8"),
            )
        )
    )

    for required_boundary in (
        "a historical `v0.1.4` release-candidate verification gate",
        "not the final tagged `v0.1.4` Release wheel",
        "not a GitHub Release asset",
        "not a PyPI artifact",
        "not a deployment",
        "not proof of production adoption",
    ):
        assert required_boundary in text


@pytest.mark.parametrize(
    "mutation",
    (
        _add_success_field,
        _add_failure_code,
        _claim_final_release_wheel,
        _remove_release_candidate_gate,
        _add_pypi_claim,
        _add_deployment_claim,
    ),
    ids=(
        "extra-success-field",
        "extra-failure-code",
        "final-release-wheel-claim",
        "missing-release-candidate-gate",
        "affirmative-pypi",
        "affirmative-deploy",
    ),
)
def test_documentation_contract_rejects_mutations(mutation: Callable[[str], str]) -> None:
    how_to = HOW_TO.read_text(encoding="utf-8")
    mutated = mutation(how_to)

    assert mutated != how_to
    assert documentation_violations(
        mutated,
        _readme_with_archive(),
        DOCS_INDEX.read_text(encoding="utf-8"),
    )


def test_current_documentation_contract_has_no_violations() -> None:
    assert documentation_violations(
        HOW_TO.read_text(encoding="utf-8"),
        _readme_with_archive(),
        DOCS_INDEX.read_text(encoding="utf-8"),
    ) == []


@pytest.mark.parametrize(
    ("surface", "claim"),
    (
        (README_ARCHIVE, "This is the final tagged `v0.1.4` Release wheel."),
        (DOCS_INDEX, "This is a PyPI artifact."),
    ),
    ids=("readme-final-wheel", "docs-index-pypi"),
)
def test_navigation_contract_rejects_affirmative_claims(surface: Path, claim: str) -> None:
    original = surface.read_text(encoding="utf-8")
    mutated = re.sub(
        r"historical\s+`v0\.1\.4`\s+release-candidate\s+verification\s+gate\.",
        claim,
        original,
    )
    assert mutated != original

    assert documentation_violations(
        HOW_TO.read_text(encoding="utf-8"),
        mutated if surface == README_ARCHIVE else _readme_with_archive(),
        mutated if surface == DOCS_INDEX else DOCS_INDEX.read_text(encoding="utf-8"),
    )
