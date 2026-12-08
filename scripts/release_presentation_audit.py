from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

EXPECTED_VERSION = "0.1.7"
RUNTIME_STRATEGY = "cjk-active-scan-overlap-v1"
_CURRENT_RELEASE_NOTE = f"docs/releases/v{EXPECTED_VERSION}.md"
_CURRENT_WHEEL = f"multimodal_knowledge_engine-{EXPECTED_VERSION}-py3-none-any.whl"
_PLACEHOLDER_VERSION_PATTERN = re.compile(
    r"(?<![0-9A-Za-z.])v?0\.0\.0(?![0-9A-Za-z]|\.[0-9A-Za-z])"
)

RELEASE_FACING_FILES = (
    "README.md",
    "README_CN.md",
    "docs/README.md",
    "CHANGELOG.md",
    _CURRENT_RELEASE_NOTE,
    "docs/how-to/verify-release.md",
)
RELEASE_STATUS_FILES = (
    *RELEASE_FACING_FILES,
    "docs/how-to/run-mcp-context-completeness-proof.md",
)
COMPILED_LIBRARY_CLAIM_FILES = (
    *RELEASE_FACING_FILES,
    "docs/explanation/architecture.md",
    "docs/how-to/export-compiled-library.md",
    "docs/how-to/run-compiled-library-export-proof.md",
    "docs/reference/cli.md",
    "docs/reference/contracts.md",
)
DIRECT_AUDIO_CLAIM_FILES = (
    "README.md",
    "README_CN.md",
    "docs/README.md",
    "docs/decisions/0011-bounded-direct-audio-intake.md",
    "docs/explanation/architecture.md",
    "docs/how-to/use-direct-audio.md",
    "docs/how-to/run-direct-audio-proof.md",
    "docs/how-to/use-local-transcription.md",
    "docs/how-to/use-mke-mcp.md",
    "docs/how-to/export-compiled-library.md",
    "docs/reference/cli.md",
    "docs/reference/contracts.md",
    "docs/reference/mcp-contract.md",
    "docs/tutorials/getting-started.md",
    "docs/releases/v0.1.4.md",
)
ENTRY_POINT_FILES = (
    "README.md",
    "README_CN.md",
    "docs/README.md",
)
README_FILES = (
    "README.md",
    "README_CN.md",
)
STALE_TERMINAL_ASR_DENIAL_PATTERNS = (
    r"\bterminal\s+real\s+asr\s+proof\s+(?:has\s+)?not\s+been\s+performed\b",
    r"\bmke\s+has\s+not\s+verified\s+real\s+asr\b",
    r"\bterminal\s+proof\s+did\s+not\s+run\s+real\s+asr\b",
    r"尚未运行终端真实\s*asr\s*证明",
    r"mke\s*未验证真实\s*asr",
    r"终端证明未执行真实\s*asr",
    r"\bthis\s+release\s+does\s+not\s+claim\s+that\s+terminal\s+real\s+asr\s+has\s+run\b",
    r"当前\s*release\s*不声明\s*terminal\s+real\s*asr\s*已运行",
)
RELEASE_NOTE_FILES = (
    "CHANGELOG.md",
    _CURRENT_RELEASE_NOTE,
)
HISTORICAL_RELEASE_FILES = (
    "docs/releases/v0.1.2.md",
    "docs/releases/v0.1.3.md",
    "docs/releases/v0.1.4.md",
    "docs/releases/v0.1.5.md",
    "docs/releases/v0.1.6.md",
)
_V015_HISTORICAL_SHA256 = (
    "c15bf918e9358c28fea020591cb0ad179db9a0fe6d6f420d5b321d4cb258be89"
)
_V016_HISTORICAL_SHA256 = (
    "106d6b010182e6f72da137ca555fa895fd33c48543305a48862101e44a8156a3"
)
_PREPUBLICATION_PUBLICATION_CLAIM_PATTERNS = (
    re.compile(r"\b(?:the )?GitHub Release has zero (?:extra )?assets\b", re.IGNORECASE),
    re.compile(r"\bPyPI is absent\b", re.IGNORECASE),
    re.compile(r"\bthere is no PyPI\b", re.IGNORECASE),
    re.compile(r"\b(?:no|without) PyPI (?:publication|distribution)\b", re.IGNORECASE),
)
_POSTPUBLICATION_STALE_PATTERNS = (
    "release-prep record",
    "release-prep surface",
    "release-prep note",
    "publication facts remain a separate gate",
    "stage 4 publication verification is a separately authorized gate",
    "may verify the annotated tag",
    "does not assert a tag, github release, or package publication",
    "does not assert tag, github release, or package publication",
)
PUBLICATION_RECORD_FIELDS = (
    "Tag",
    "Release-prep PR number",
    "Release-prep PR URL",
    "Reviewed HEAD",
    "Reviewed tree",
    "Annotated tag object SHA",
    "Tag target commit",
    "Tag tree",
    "Merge commit",
    "Merge tree",
    "Reviewed tree == merge tree",
    "GitHub Release ID",
    "GitHub Release URL",
    "Published timestamp",
    "Release state",
    "Assets",
    "Reviewed-head hosted checks",
    "Post-merge hosted checks",
    "Exact-main proof",
    "Release body SHA-256",
    "Tagged release-note SHA-256",
    "Archive filename",
    "Archive bytes",
    "Archive SHA-256",
    "Archive manifest SHA-256",
    "Manifest/tree equality",
    "Archive wheel",
    "Candidate wheel",
    "Candidate wheel bytes",
    "Candidate wheel SHA-256",
    "Candidate receipt",
    "Candidate receipt file SHA-256",
    "Candidate receipt payload SHA-256",
    "Archive smoke",
    "Git-less allowlist",
    "Canonical evidence hashes",
    "Temporary compatibility",
    "Limitations and non-claims",
)
CONSUMER_SMOKE_COMMAND_FILES = (
    "README.md",
    "README_CN.md",
    _CURRENT_RELEASE_NOTE,
    "docs/how-to/verify-release.md",
)
CURRENT_BUILD_WHEEL_COMMAND_FILES = (
    "docs/how-to/prepare-local-embeddings.md",
    "docs/how-to/evaluate-dense-retrieval.md",
    "docs/how-to/enable-cjk-retrieval.md",
    "docs/how-to/evaluate-numeric-retrieval.md",
    "docs/how-to/run-chinese-retrieval-evaluation.md",
)


@dataclass(frozen=True)
class Violation:
    file: str
    rule: str
    message: str


def _read_text(root: Path, relative: str) -> str:
    path = root / relative
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def _tracked_release_files(root: Path) -> list[str]:
    try:
        result = subprocess.run(
            ("git", "ls-files", *RELEASE_FACING_FILES),
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return [path for path in RELEASE_FACING_FILES if (root / path).exists()]
    tracked = [line for line in result.stdout.splitlines() if line in RELEASE_FACING_FILES]
    existing_untracked = [path for path in RELEASE_FACING_FILES if (root / path).exists()]
    return sorted(set(tracked + existing_untracked), key=RELEASE_FACING_FILES.index)


def _version_from_init(text: str) -> str | None:
    match = re.search(r"__version__\s*=\s*[\"']([^\"']+)[\"']", text)
    return match.group(1) if match else None



README_CONTRACT_ARCHIVES = {
    "README.md": "docs/reference/contracts-and-history.md",
    "README_CN.md": "docs/reference/contracts-and-history-cn.md",
}


def _readme_with_archive(root: Path, file_name: str, text: str) -> str:
    archive_rel = README_CONTRACT_ARCHIVES.get(file_name)
    if not archive_rel:
        return text
    archive_path = root / archive_rel
    if archive_rel in text and archive_path.is_file():
        return text + "\n\n" + archive_path.read_text(encoding="utf-8")
    return text

def _contains_all_terms(text: str, terms: Iterable[str]) -> bool:
    normalized_text = " ".join(text.split())
    return all(" ".join(term.split()) in normalized_text for term in terms)


def _extract_h2_section(text: str, heading: str) -> str | None:
    match = re.search(rf"(?m)^## {re.escape(heading)}\s*$", text)
    if match is None:
        return None
    section = text[match.end() :]
    next_heading = re.search(r"(?m)^## ", section)
    if next_heading is not None:
        section = section[: next_heading.start()]
    return section


def _parse_publication_fields(section: str) -> dict[str, str] | None:
    bullet = re.compile(r"^- ([^:\n]+):[ \t]*(.*)$")
    nonempty_lines = [line for line in section.splitlines() if line.strip()]
    parsed = [match for line in nonempty_lines if (match := bullet.fullmatch(line))]
    values: dict[str, str] = {}
    for match in parsed:
        label, value = match.groups()
        if label in values:
            return None
        values[label] = value.strip()
    if len(parsed) != len(nonempty_lines):
        return None
    return values


def _decode_publication_value(value: str) -> str:
    decoded = value.strip()
    if len(decoded) >= 2 and decoded.startswith("`") and decoded.endswith("`"):
        decoded = decoded[1:-1]
    return decoded.strip()


def _valid_publication_identity(value: str, length: int) -> bool:
    decoded = _decode_publication_value(value)
    return (
        re.fullmatch(rf"[0-9a-f]{{{length}}}", decoded) is not None
        and set(decoded) != {"0"}
    )


def _valid_positive_publication_integer(value: str) -> bool:
    return re.fullmatch(r"[1-9][0-9]*", _decode_publication_value(value)) is not None


def _valid_publication_timestamp(value: str) -> bool:
    decoded = _decode_publication_value(value)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", decoded) is None:
        return False
    try:
        datetime.strptime(decoded, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True


def _valid_bound_publication_checks(
    value: str,
    binding: str,
    expected_sha: str,
) -> bool:
    match = re.fullmatch(
        rf"status=passed; {binding}=([0-9a-f]{{40}}); "
        r"checks=([1-9][0-9]*)/([1-9][0-9]*)",
        _decode_publication_value(value),
    )
    return (
        match is not None
        and match.group(1) == expected_sha
        and match.group(2) == match.group(3)
    )


def _valid_exact_main_publication_proof(value: str, expected_sha: str) -> bool:
    return _decode_publication_value(value) == (
        f"status=passed; merge={expected_sha}; proof=exact-main"
    )


def _valid_publication_record(values: dict[str, str] | None, section: str) -> bool:
    if values is None or set(values) != set(PUBLICATION_RECORD_FIELDS):
        return False
    reviewed_head = _decode_publication_value(values["Reviewed HEAD"])
    reviewed_tree = _decode_publication_value(values["Reviewed tree"])
    merge_commit = _decode_publication_value(values["Merge commit"])
    merge_tree = _decode_publication_value(values["Merge tree"])
    release_body_sha = _decode_publication_value(values["Release body SHA-256"])
    release_note_sha = _decode_publication_value(values["Tagged release-note SHA-256"])
    placeholders = re.compile(
        r"\b(?:tbd|todo|to be filled|to be created|placeholder)\b"
        r"|<placeholder>|(?<![0-9a-f])0{40}(?![0-9a-f])",
        re.IGNORECASE,
    )
    bounded_fields = (
        "Canonical evidence hashes",
        "Temporary compatibility",
        "Limitations and non-claims",
    )
    return (
        _decode_publication_value(values["Tag"]) == f"v{EXPECTED_VERSION}"
        and _valid_positive_publication_integer(values["Release-prep PR number"])
        and _decode_publication_value(values["Release-prep PR URL"])
        == (
            "https://github.com/iTao-AI/multimodal-knowledge-engine/pull/"
            f"{_decode_publication_value(values['Release-prep PR number'])}"
        )
        and _valid_publication_identity(values["Reviewed HEAD"], 40)
        and _valid_publication_identity(values["Reviewed tree"], 40)
        and _valid_publication_identity(values["Merge commit"], 40)
        and _valid_publication_identity(values["Merge tree"], 40)
        and _decode_publication_value(values["Reviewed tree == merge tree"]) == "true"
        and reviewed_tree == merge_tree
        and _valid_publication_identity(values["Annotated tag object SHA"], 40)
        and _valid_publication_identity(values["Tag target commit"], 40)
        and _valid_publication_identity(values["Tag tree"], 40)
        and _decode_publication_value(values["Tag target commit"]) == merge_commit
        and _decode_publication_value(values["Tag tree"]) == merge_tree
        and _valid_positive_publication_integer(values["GitHub Release ID"])
        and _decode_publication_value(values["GitHub Release URL"])
        == (
            "https://github.com/iTao-AI/multimodal-knowledge-engine/"
            f"releases/tag/v{EXPECTED_VERSION}"
        )
        and _valid_publication_timestamp(values["Published timestamp"])
        and _decode_publication_value(values["Release state"])
        == "public; draft=false; prerelease=false"
        and _decode_publication_value(values["Assets"]) == "count=0"
        and _valid_bound_publication_checks(
            values["Reviewed-head hosted checks"], "head", reviewed_head
        )
        and _valid_bound_publication_checks(
            values["Post-merge hosted checks"], "merge", merge_commit
        )
        and _valid_exact_main_publication_proof(values["Exact-main proof"], merge_commit)
        and _valid_publication_identity(values["Release body SHA-256"], 64)
        and _valid_publication_identity(values["Tagged release-note SHA-256"], 64)
        and release_body_sha == release_note_sha
        and _decode_publication_value(values["Archive filename"])
        == f"multimodal-knowledge-engine-v{EXPECTED_VERSION}.tar.gz"
        and _valid_positive_publication_integer(values["Archive bytes"])
        and _valid_publication_identity(values["Archive SHA-256"], 64)
        and _valid_publication_identity(values["Archive manifest SHA-256"], 64)
        and _decode_publication_value(values["Manifest/tree equality"])
        == f"status=equal; tree={merge_tree}"
        and _decode_publication_value(values["Archive wheel"]) == _CURRENT_WHEEL
        and _decode_publication_value(values["Candidate wheel"]) == _CURRENT_WHEEL
        and _valid_positive_publication_integer(values["Candidate wheel bytes"])
        and _valid_publication_identity(values["Candidate wheel SHA-256"], 64)
        and _decode_publication_value(values["Candidate receipt"])
        == "status=present; schema=mke.candidate_artifact_receipt.v1"
        and _valid_publication_identity(values["Candidate receipt file SHA-256"], 64)
        and _valid_publication_identity(values["Candidate receipt payload SHA-256"], 64)
        and _decode_publication_value(values["Archive smoke"])
        == "status=passed; source=public-github-archive"
        and _decode_publication_value(values["Git-less allowlist"])
        == "status=passed; scope=allowlist"
        and all(
            0 < len(_decode_publication_value(values[field])) <= 500
            for field in bounded_fields
        )
        and "seven families" in _decode_publication_value(values["Temporary compatibility"])
        and "all six delta classes zero"
        in _decode_publication_value(values["Temporary compatibility"])
        and placeholders.search(section) is None
    )


def _audit_current_publication_records(root: Path) -> list[Violation]:
    release = _read_text(root, _CURRENT_RELEASE_NOTE)
    verify_release = _read_text(root, "docs/how-to/verify-release.md")
    release_section = _extract_h2_section(release, "Publication verification")
    verify_section = _extract_h2_section(
        verify_release,
        f"Completed v{EXPECTED_VERSION} Release Record",
    )
    if release_section is None and verify_section is None:
        return []
    if release_section is None or verify_section is None:
        return [
            Violation(
                file=_CURRENT_RELEASE_NOTE,
                rule="v016_publication_verification",
                message=(
                    "current publication verification must exist in both the release note "
                    "and verify-release guide"
                ),
            )
        ]
    release_values = _parse_publication_fields(release_section)
    verify_values = _parse_publication_fields(verify_section)
    if (
        not _valid_publication_record(release_values, release_section)
        or not _valid_publication_record(verify_values, verify_section)
        or release_values != verify_values
    ):
        return [
            Violation(
                file=_CURRENT_RELEASE_NOTE,
                rule="v016_publication_verification",
                message=(
                    "both current publication records must contain the complete terminal "
                    "field inventory with identical immutable facts"
                ),
            )
        ]
    return []


def _audit_version_identity(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    pyproject_path = root / "pyproject.toml"
    init_path = root / "src/mke/__init__.py"
    pyproject_version = None
    init_version = None
    if pyproject_path.exists():
        pyproject_version = (
            tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
            .get("project", {})
            .get("version")
        )
    if init_path.exists():
        init_version = _version_from_init(init_path.read_text(encoding="utf-8"))
    versions = {
        "pyproject.toml": pyproject_version,
        "src/mke/__init__.py": init_version,
    }
    for file_name, version in versions.items():
        if version != EXPECTED_VERSION:
            violations.append(
                Violation(
                    file=file_name,
                    rule="version_identity",
                    message=f"expected version {EXPECTED_VERSION}, found {version!r}",
                )
            )
    if pyproject_version != init_version:
        violations.append(
            Violation(
                file="pyproject.toml",
                rule="version_identity",
                message="pyproject version and mke.__version__ differ",
            )
        )
    for file_name in RELEASE_NOTE_FILES:
        if (root / file_name).exists() and EXPECTED_VERSION not in _read_text(root, file_name):
            violations.append(
                Violation(
                    file=file_name,
                    rule="version_identity",
                    message=f"release notes must mention {EXPECTED_VERSION}",
                )
            )
    return violations


def _audit_runtime_default(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for file_name in ENTRY_POINT_FILES:
        text = _read_text(root, file_name)
        if not text:
            continue
        if EXPECTED_VERSION not in text and f"v{EXPECTED_VERSION}" not in text:
            violations.append(
                Violation(
                    file=file_name,
                    rule="version_identity",
                    message=f"entry point must mention v{EXPECTED_VERSION}",
                )
            )
        if RUNTIME_STRATEGY not in text:
            violations.append(
                Violation(
                    file=file_name,
                    rule="current_runtime_default",
                    message=f"entry point must mention {RUNTIME_STRATEGY}",
                )
            )
    return violations


def _audit_readme_presentation(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    language_switch = "[English](./README.md) | [中文](./README_CN.md)"
    verified_table_labels = {
        "README.md": {
            "heading": "## Verified in v0.1.4",
            "header": "| Capability | Evidence |",
            "message": "English README must include the Verified in v0.1.4 capability table",
        },
        "README_CN.md": {
            "heading": "## v0.1.4 已验证能力",
            "header": "| 能力 | 验证证据 |",
            "message": "Chinese README must include localized v0.1.4 verified capability labels",
        },
    }
    diagram_terms = (
        "flowchart TB",
        "subgraph Interfaces",
        "Agent / Tool Client",
        "CLI",
        "stdio MCP Server",
        "subgraph Application",
        "Application Boundary",
        "MKE Application Service",
        "Shared CLI / MCP Contract",
        "Owner-startup Retrieval Strategy",
        "subgraph Lifecycle",
        "Ingestion And Publication Lifecycle",
        "Source",
        "Observable Ingest Run",
        "Evidence",
        "Active Publication",
        "subgraph Authority",
        "Domain Authority",
        "SQLite Domain Store",
        "Immutable Assets",
        "Immutable Artifacts",
        "subgraph Runtime",
        "Retrieval Runtime",
        "Rebuildable Retrieval Projections",
        "Active Evidence FTS",
        RUNTIME_STRATEGY,
        "Search",
        "Evidence-only Ask",
        "subgraph Evaluation",
        "Evaluation And Release Evidence",
        "E1 / E3 baselines",
        "Dense candidate artifact",
        "RRF valid negative",
        "Relevance gate / reranker artifact",
        "proof / demo / consumer smoke",
        "Comparison-only Evidence",
        "comparison-only",
        "release gate",
    )
    engineering_depth_terms_by_file = {
        "README.md": (
            "## What this release proves",
            "Evidence lifecycle",
            "active Publication",
            "CLI/MCP application service contract",
            "retrieval evaluation artifacts",
            "Retrieval evidence",
            "Shipped runtime",
            "Comparison-only evidence",
            "Not included",
            "lexical search",
            "dense",
            "RRF",
            "relevance gate",
            "reranker",
            "does not change normal Search, Ask, MCP, or the runtime default",
            "query rewrite",
            "HyDE",
            "OCR",
            "HTTP/UI",
            "API adapters",
            "Evidence provenance",
            "mke.evidence_ref.v1",
            "external source-pack proof",
            "same-wheel Python 3.12/3.13",
            "owner lifecycle and runtime hardening",
            "OCR remains excluded",
        ),
        "README_CN.md": (
            "## v0.1.4 工程深度",
            "Evidence 生命周期",
            "active Publication",
            "CLI/MCP application service contract",
            "retrieval evaluation artifacts",
            "Retrieval evidence",
            "已发布 runtime",
            "Comparison-only evidence",
            "不包含",
            "lexical search",
            "dense",
            "RRF",
            "relevance gate",
            "reranker",
            "不改变 normal Search、Ask、MCP 或 runtime default",
            "query rewrite",
            "HyDE",
            "OCR",
            "HTTP/UI",
            "API adapters",
            "Evidence provenance",
            "mke.evidence_ref.v1",
            "external source-pack proof",
            "same-wheel Python 3.12/3.13",
            "owner lifecycle and runtime hardening",
            "OCR 仍排除",
        ),
    }
    verified_terms_by_file = {
        "README.md": (
            "Evidence lifecycle",
            "text-layer PDF",
            "short video fixture",
            "active-Publication Search",
            "evidence-only Ask",
            "insufficient_evidence",
            "CLI + stdio MCP",
            "Real stdio MCP local knowledge proof",
            RUNTIME_STRATEGY,
            "consumer smoke",
            "Evidence provenance",
            "mke.evidence_ref.v1",
            "external source-pack proof",
            "same wheel on Python 3.12/3.13",
            "owner lifecycle and runtime hardening",
        ),
        "README_CN.md": (
            "Evidence 生命周期",
            "text-layer PDF",
            "short video fixture",
            "active-Publication Search",
            "evidence-only Ask",
            "insufficient_evidence",
            "CLI + stdio MCP",
            "Real stdio MCP local knowledge proof",
            RUNTIME_STRATEGY,
            "consumer smoke",
            "Evidence provenance",
            "mke.evidence_ref.v1",
            "external source-pack proof",
            "same wheel on Python 3.12/3.13",
            "owner lifecycle and runtime hardening",
        ),
    }
    for file_name in README_FILES:
        text = _read_text(root, file_name)
        if not text:
            continue
        top_lines = "\n".join(text.splitlines()[:8])
        if language_switch not in top_lines:
            violations.append(
                Violation(
                    file=file_name,
                    rule="readme_language_switch",
                    message="README must start with the shared English/Chinese language switch",
                )
            )
        combined_text = _readme_with_archive(root, file_name, text)
        if "```mermaid" not in combined_text or not _contains_all_terms(
            combined_text, diagram_terms
        ):
            violations.append(
                Violation(
                    file=file_name,
                    rule="readme_architecture_diagram",
                    message="README must include the v0.1.4 Mermaid architecture diagram",
                )
            )
        labels = verified_table_labels[file_name]
        if (
            labels["heading"] not in combined_text
            or labels["header"] not in combined_text
            or not _contains_all_terms(combined_text, verified_terms_by_file[file_name])
        ):
            violations.append(
                Violation(
                    file=file_name,
                    rule="verified_v014_table",
                    message=labels["message"],
                )
            )
        if not _contains_all_terms(combined_text, engineering_depth_terms_by_file[file_name]):
            violations.append(
                Violation(
                    file=file_name,
                    rule="readme_engineering_depth",
                    message=(
                        "README must explain v0.1.4 engineering depth and retrieval "
                        "evidence boundaries"
                    ),
                )
            )
    return violations


def _line_overclaims_runtime(line: str) -> bool:
    lowered = line.lower()
    if not re.search(r"\b(dense|rrf|reranker|reranking)\b", lowered):
        return False
    if "runtime" not in lowered and "strategy" not in lowered and "support" not in lowered:
        return False
    safe_markers = (
        "comparison-only",
        "not runtime",
        "not a runtime",
        "does not change",
        "out of scope",
        "not included",
        "remain separate",
        "仍不在范围",
        "不改变",
        "不是 runtime",
        "非 runtime",
        "comparison evidence",
    )
    return not any(marker in lowered for marker in safe_markers)


def _audit_comparison_boundary(root: Path, files: Iterable[str]) -> list[Violation]:
    violations: list[Violation] = []
    for file_name in files:
        text = _read_text(root, file_name)
        if not text:
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            if _line_overclaims_runtime(line):
                violations.append(
                    Violation(
                        file=file_name,
                        rule="comparison_runtime_overclaim",
                        message=f"line {line_number} may present dense/RRF/reranker as runtime",
                    )
                )
        lowered = text.lower()
        mentions_candidate = all(term in lowered for term in ("e3-c", "e3-d", "e3-e"))
        mentions_retrieval_family = all(term in lowered for term in ("dense", "rrf", "reranker"))
        if (mentions_candidate or mentions_retrieval_family) and "comparison-only" not in lowered:
            violations.append(
                Violation(
                    file=file_name,
                    rule="comparison_only_boundary",
                    message="E3-C/D/E release text must say comparison-only",
                )
            )
    return violations


def _line_overclaims_compiled_library(line: str) -> bool:
    lowered = " ".join(line.lower().split())
    claims = (
        (
            r"\bpaddleocr-vl 1\.6\b.*\b(?:promoted|default) provider\b",
            (
                r"\bnot\b.*\bpaddleocr-vl 1\.6\b.*\b(?:promoted|default) provider\b",
                r"\bpaddleocr-vl 1\.6\b.*\bnot\b.*\b(?:promoted|default) provider\b",
            ),
        ),
        (
            r"\bpublic ocr runtime\b",
            (
                r"\b(?:no|not a) public ocr runtime\b",
                r"\bnot\b.*\bpublic ocr runtime\b",
                r"\bdoes not (?:claim|provide|ship|support)\b.*\bpublic ocr runtime\b",
            ),
        ),
        (
            r"\bgeneral ocr quality\b",
            (
                r"\b(?:no|not) general ocr quality\b",
                r"\bdoes not\b.*\bgeneral ocr quality\b",
                r"\bdoes not (?:claim|provide|validate|prove|support)\b.*\bgeneral ocr quality\b",
            ),
        ),
        (
            r"\bproduction ocr\b",
            (
                r"\b(?:is |are )?not\b.*\bproduction ocr\b",
                r"\bdoes not (?:claim|validate|provide|support)\b.*\bproduction ocr\b",
                r"\bproduction ocr remains excluded\b",
                r"\b不是 production ocr\b",
            ),
        ),
        (
            r"\b(?:reconstructs?|reconstructed|recovers?|recovered) (?:the )?(?:source )?layout\b",
            (
                r"\b(?:is |are )?not\b.*\b"
                r"(?:reconstruct(?:ed)?|recover(?:ed)?) (?:source )?layout\b",
                r"\bdoes not (?:claim|validate|provide|reconstruct|recover)\b.*\b"
                r"(?:reconstruct(?:ed)?|recover(?:ed)?) (?:source )?layout\b",
                r"\b不重建 layout\b",
            ),
        ),
        (
            r"\b(?:verified|proven|supports?) llm wiki compatibility\b",
            (
                r"\bnot (?:verified|proven) llm wiki compatibility\b",
                r"\bdoes not (?:verify|prove|support) llm wiki compatibility\b",
                r"\bllm wiki compatibility remains deferred\b",
            ),
        ),
        (
            r"\bhosted integration\b",
            (
                r"\bno hosted integration\b",
                r"\bdoes not (?:claim|validate|prove|provide|support)\b.*\bhosted integration\b",
            ),
        ),
        (
            r"\breal-user adoption\b",
            (
                r"\bno real-user adoption\b",
                r"\bdoes not (?:claim|validate|prove|provide|support)\b.*\breal-user adoption\b",
            ),
        ),
        (
            r"\bgithub release\b.*\b(?:includes?|contains?|ships?|uploads?)\b.*\bextra assets?\b",
            (
                r"\b(?:no|zero) extra assets?\b",
                r"\bdoes not (?:include|contain|ship|upload)\b.*\bextra assets?\b",
            ),
        ),
        (
            r"\bdeployed in production\b",
            (
                r"\bnot deployed in production\b",
                r"\bdoes not (?:claim|validate|prove)\b.*\bdeployed in production\b",
            ),
        ),
        (
            r"\bproduction adoption\b",
            (
                r"\bno production adoption\b",
                r"\bdoes not (?:claim|validate|prove|provide|support)\b.*\bproduction adoption\b",
                r"\bproduction adoption\b.*\b(?:claim|claims)? ?(?:remain )?excluded\b",
            ),
        ),
        (
            r"\bbusiness[- ]impact\b",
            (
                r"\bno business[- ]impact\b",
                r"\bdoes not (?:claim|validate|prove|provide|deliver|support)\b.*\b"
                r"business[- ]impact\b",
                r"\bbusiness[- ]impact claims remain excluded\b",
            ),
        ),
        (
            r"\b(?:pypi|package registr(?:y|ies))\b.*\b(?:published|available)\b",
            (
                r"\b(?:pypi|package registr(?:y|ies))\b.*\bnot (?:published|available)\b",
                r"\bno (?:pypi|package registry) publication\b",
                r"\b(?:pypi|package registry) publication remains (?:excluded|deferred)\b",
            ),
        ),
        (
            r"\b(?:published|available)\b.*\b(?:on|from) (?:pypi|the package registry)\b",
            (
                r"\bnot (?:published|available)\b.*\b(?:on|from) "
                r"(?:pypi|the package registry)\b",
            ),
        ),
        (
            r"\bv0\.1\.4\b.*\b(?:has been|is)\s+(?:released|published|available)\b",
            (
                r"\bdoes not (?:release|publish) v0\.1\.4\b",
                r"\bv0\.1\.4 is not (?:released|published|available)\b",
            ),
        ),
        (
            r"\b(?:bundles?|packages?)\b.*\bllm wiki\b.*\bautomatic integration\b",
            (
                r"\bdoes not (?:bundle|package)\b.*\bllm wiki\b",
                r"\bllm wiki\b.*\bnot bundled\b",
            ),
        ),
    )
    clauses = re.split(r"(?:[;!?]+|\.\s+|,\s+but\s+)", lowered)
    return any(
        re.search(pattern, clause) is not None
        and not any(re.search(marker, clause) for marker in safe_markers)
        for clause in clauses
        for pattern, safe_markers in claims
    )


def _markdown_claim_contexts(text: str) -> list[tuple[int, str]]:
    contexts: list[tuple[int, str]] = []
    paragraph: list[str] = []
    paragraph_start = 0
    fenced = False

    def flush() -> None:
        nonlocal paragraph, paragraph_start
        if paragraph:
            contexts.append((paragraph_start, " ".join(paragraph)))
            paragraph = []
            paragraph_start = 0

    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            flush()
            fenced = not fenced
            continue
        if fenced:
            if stripped:
                contexts.append((line_number, line))
            continue
        if not stripped:
            flush()
            continue
        if re.match(r"^(?:#{1,6}\s|\||>)", stripped):
            flush()
            contexts.append((line_number, line))
            continue
        if re.match(r"^(?:[-+*]|\d+[.)])\s", stripped):
            flush()
        if not paragraph:
            paragraph_start = line_number
        paragraph.append(line)
    flush()
    return contexts


def _audit_compiled_library_claim_boundary(root: Path, files: Iterable[str]) -> list[Violation]:
    violations: list[Violation] = []
    for file_name in files:
        text = _read_text(root, file_name)
        for line_number, context in _markdown_claim_contexts(text):
            if _line_overclaims_compiled_library(context):
                violations.append(
                    Violation(
                        file=file_name,
                        rule="compiled_library_overclaim",
                        message=f"line {line_number} exceeds the compiled Library claim boundary",
                    )
                )
    return violations


def _line_overclaims_direct_audio(line: str) -> bool:
    lowered = " ".join(line.casefold().split())
    english_bounded_markers = (
        "separately authorized",
        "fixed mp3, wav, and m4a fixtures",
        "darwin arm64",
        "prepared cache-only faster-whisper model",
        "bounded supervision",
        "status=passed",
        "canonical=true",
        "python, cli, stdio mcp",
        "published runs",
        "timestamp evidence",
        "search/ask",
        "export v2",
        "network denial",
        "cleanup",
        "does not prove transcript accuracy",
        "production sla",
        "hosted production",
        "cross-platform support",
        "arbitrary media support",
        "hostile-media sandboxing",
        "business adoption",
        "real-user outcomes",
    )
    chinese_bounded_markers = (
        "单独授权",
        "fixed mp3、wav 和 m4a fixtures",
        "darwin arm64",
        "prepared cache-only faster-whisper model",
        "bounded supervision",
        "status=passed",
        "canonical=true",
        "python、cli、stdio mcp",
        "published runs",
        "timestamp evidence",
        "search/ask",
        "export v2",
        "network denial",
        "cleanup",
        "不证明 transcript accuracy",
        "production sla",
        "hosted production",
        "cross-platform support",
        "arbitrary media support",
        "hostile-media sandbox",
        "business adoption",
        "real-user outcomes",
    )
    fully_bounded_terminal_observation = any(
        all(marker in lowered for marker in markers)
        for markers in (english_bounded_markers, chinese_bounded_markers)
    )
    terminal_observation_affirmatives = (
        r"\bterminal\b.*\b(?:proof|observation)\b.*"
        r"\b(?:status\s*=\s*passed|canonical\s*=\s*true|passed|real\s+asr)\b",
        r"(?:终端|terminal).*(?:证明|观察|proof|observation).*"
        r"(?:status\s*=\s*passed|canonical\s*=\s*true|通过|真实\s*asr)",
    )
    terminal_observation_negations = (
        r"\bterminal\b.*\b(?:proof|observation)\b.*\b(?:did not|has not|does not)\b",
        r"(?:终端|terminal).*(?:证明|观察|proof|observation).*(?:未|不|没有)",
    )
    if (
        any(re.search(pattern, lowered) for pattern in terminal_observation_affirmatives)
        and not any(re.search(pattern, lowered) for pattern in terminal_observation_negations)
        and not fully_bounded_terminal_observation
    ):
        return True
    clauses = re.split(
        r"(?:[;!?；！？。]+|\.\s+|,\s+but\s+|(?:，|,)\s*(?:但|但是)\s*|"
        r"\s+(?:but|while|although|但|但是)\s+|"
        r"\s+and\s+(?=(?:mke|direct[- ]audio|terminal|has|is|offers?|provides?|supports?|"
        r"process(?:es|ing)?|downloads?|produces?|deploys?|verified|redistribut(?:e|es|ed|ing))\b|"
        r"(?:终端|已验证|重新分发)))",
        lowered,
    )
    authority_affirmatives = (
        r"\bterminal\b.*\breal\s+asr\b.*\bproof\b.*\b(?:passed|verified|completed|successful)\b",
        r"\bterminal\b.*\bproof\b.*\b(?:ran|performed|executed)\b.*\breal\s+asr\b",
        r"\b(?:verified|validated|proved)\b.*\breal\s+asr\b",
        r"\bredistribut(?:e|es|ed|ing)\b.*\bexternal\b.*\b(?:wheels?|native binaries)\b",
        r"\bmke\b.*\b(?:bundl(?:e|es|ed|ing)|packag(?:e|es|ed|ing))\b.*"
        r"\bexternal\b.*\b(?:wheels?|native binaries)\b",
        r"终端.*真实\s*asr.*(?:证明|验证).*(?:已通过|通过|完成|已验证)",
        r"终端.*证明.*(?:运行|执行|完成)(?:了)?.*真实\s*asr",
        r"已验证.*真实\s*asr",
        r"重新分发.*外部.*(?:wheels?|原生二进制)",
        r"mke.*(?:打包|捆绑).*外部.*(?:wheels?|原生二进制)",
    )
    authority_negations = (
        r"\b(?:does not|do not|did not)\s+"
        r"(?:run|perform|execute|verify|redistribute|bundle|package)\b",
        r"\b(?:has|have|was|is)\s+not\s+(?:been\s+)?"
        r"(?:run|performed|executed|verified|redistributed|bundled|packaged)\b",
        r"\bnot\s+(?:run|performed|executed|verified|redistributed|bundled|packaged)\b",
        r"(?:尚未|没有|未)(?:运行|执行|完成|验证|重新分发|打包|捆绑)",
        r"不(?:重新分发|打包|捆绑)",
    )
    if any(
        re.search(pattern, clause) is not None
        and not any(re.search(marker, clause) for marker in authority_negations)
        for clause in clauses
        for pattern in authority_affirmatives
    ):
        return True
    bounded_adverb = r"(?:currently|automatically|implicitly|explicitly|yet)"
    negated_verb_prefix = rf"(?:does not|do not|not)(?:\s+{bounded_adverb})*\s+$"
    explicit_affirmatives = (
        r"\bsupports?\s+arbitrary\b.*\b(?:audio|container|codec)s?\b",
        r"\b(?:supports?|process(?:es|ing))\s+full[- ]length\b",
        r"\b(?:supports?|process(?:es|ing))\s+long[- ]audio\b",
        r"\bautomatically downloads?\b.*\b(?:model|weights?)s?\b",
        r"\bprovides?\s+(?:a\s+)?cloud\s+asr\s+fallback\b",
        r"\bproduces?\s+accurate transcripts?\b",
    )
    for pattern in explicit_affirmatives:
        for match in re.finditer(pattern, lowered):
            prefix = lowered[max(0, match.start() - 64) : match.start()]
            if not re.search(negated_verb_prefix, prefix):
                return True
    safe_marker_patterns = (
        rf"\bdoes not(?:\s+{bounded_adverb})*\s+"
        r"(?:support|provide|offer|download|fall back|claim|authorize)\b",
        rf"\bnot(?:\s+{bounded_adverb})*\s+(?:supported|production ready|included)\b",
        r"\bare excluded\b",
        r"\bremain excluded\b",
        r"\boutside\b",
        r"\bno automatic\b",
        r"\bno implicit\b",
        r"\bdoes not prove\b",
        r"\bclips (?:or|and) excerpts\b",
        r"并非",
        r"不提供",
        r"不声明",
        r"不证明",
        r"排除",
        r"之外",
    )
    patterns = (
        r"\barbitrary\b.*\b(?:audio|container|codec)s?\b",
        r"\bfull[- ]length\b.*\b(?:meeting|interview|lecture)s?\b",
        (
            r"\bmke\b.*\b(?:supports?|process(?:es|ing)|transcribes?|ingests?)\b.*"
            r"\b(?:meetings|interviews|lectures)\b"
        ),
        r"\b(?:supports?|process(?:es|ing))\b.*\blong[- ]audio\b",
        (
            r"\bmke\b.*\b(?:chunks?|resumes?|stream(?:s|ing)?|"
            r"diari[sz](?:e|ation)|microphone capture)\b"
        ),
        r"\bdownloads?\b.*\b(?:model|weights?)s?\b.*\bautomatically\b",
        r"\bautomatically downloads?\b.*\b(?:model|weights?)s?\b",
        r"\b(?:falls? back|fallback)\b.*\bcloud\b.*\basr\b",
        r"\bprovides?\b.*\bcloud\b.*\basr\b.*\bfallback\b",
        r"\bautomatically syncs?\b.*\bllm wiki\b",
        r"\b(?:across|on) all platforms\b",
        r"\bguarantees?\b.*\btranscript accuracy\b",
        r"\bproduces?\b.*\baccurate transcripts?\b",
        r"\b(?:audio|direct[- ]audio)\b.*\bsla\b",
        r"\bdeploys?\b.*\bdirect[- ]audio\b.*\bproduction\b",
        r"\bproduction adoption\b",
        r"\bbusiness[- ]impact\b",
        r"\b(?:published|available)\b.*\b(?:on|from) pypi\b",
        r"\bhosted\b.*\btranscription\b.*\bfallback\b",
        r"\b(?:offers?|provides?)\b.*\bcloud transcription\b.*\blocal asr fails\b",
        r"\b(?:direct[- ]audio|audio)\b.*\b(?:is|are) production[- ]ready\b",
        r"\bcross[- ]platform\b.*\b(?:coverage|support)\b",
        r"\bofficial\b.*\bopenai\b.*\b(?:integration|support)\b",
        r"\bofficial\b.*\bllm wiki\b.*\b(?:integration|support)\b",
        r"任意.*(?:音频|容器|编解码)",
        r"(?:完整|全长).*(?:会议|访谈|采访|讲座)",
        r"mke.*(?:支持|处理|转写|摄取).*(?:会议|访谈|采访|讲座)",
        r"(?:支持|处理).*长音频",
        r"mke.*(?:分块|断点续传|流式|说话人分离|麦克风)",
        r"自动下载.*模型",
        r"(?:云端|云).*(?:asr|转写|回退)",
        r"自动.*llm wiki",
        r"(?:所有平台|全平台|跨平台支持)",
        r"(?:保证.*转写|转写.*保证)",
        r"(?:direct[- ]audio|音频).*sla",
        r"(?:direct[- ]audio|音频).*(?:生产部署|部署到生产)",
        r"openai.*官方.*(?:集成|支持)",
    )
    return any(
        re.search(pattern, clause) is not None
        and not any(re.search(marker, clause) for marker in safe_marker_patterns)
        for clause in clauses
        for pattern in patterns
    )


def _audit_stale_terminal_asr_denial(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for file_name in README_FILES:
        text = _read_text(root, file_name)
        for line_number, context in _markdown_claim_contexts(text):
            lowered = " ".join(context.casefold().split())
            if any(re.search(pattern, lowered) for pattern in STALE_TERMINAL_ASR_DENIAL_PATTERNS):
                violations.append(
                    Violation(
                        file=file_name,
                        rule="stale_terminal_asr_denial",
                        message=(
                            f"line {line_number} denies the separately authorized terminal "
                            "ASR observation"
                        ),
                    )
                )
    return violations


def _audit_direct_audio_claim_boundary(root: Path, files: Iterable[str]) -> list[Violation]:
    violations: list[Violation] = []
    for file_name in files:
        text = _read_text(root, file_name)
        for line_number, context in _markdown_claim_contexts(text):
            if _line_overclaims_direct_audio(context):
                violations.append(
                    Violation(
                        file=file_name,
                        rule="direct_audio_overclaim",
                        message=f"line {line_number} exceeds the direct-audio claim boundary",
                    )
                )
    return violations


def _audit_release_notes_links(root: Path) -> list[Violation]:
    required_terms = (
        "proof",
        "demo",
        "CLI",
        "MCP",
        "retrieval evaluation",
        "local knowledge proof",
    )
    violations: list[Violation] = []
    file_name = _CURRENT_RELEASE_NOTE
    release_notes = _read_text(root, file_name)
    for term in required_terms:
        if term.lower() not in release_notes.lower():
            violations.append(
                Violation(
                    file=file_name,
                    rule="release_notes_links",
                    message=f"release notes must link or name {term}",
                )
            )
    return violations


def _audit_v013_contract(root: Path) -> list[Violation]:
    file_name = "docs/releases/v0.1.3.md"
    text = _read_text(root, file_name)
    required_terms = (
        "Compiled Library Export",
        "mke.compiled_library_export.v1",
        "mke.compiled_markdown.v1",
        "mke.evidence_ref.v1",
        "OCR Phase 0",
        "PP-OCRv6 medium",
        "PaddleOCR-VL 1.6",
        "not production OCR",
        "LLM Wiki compatibility is deferred",
        RUNTIME_STRATEGY,
    )
    if _contains_all_terms(text, required_terms):
        return []
    return [
        Violation(
            file=file_name,
            rule="v013_release_contract",
            message="v0.1.3 release notes must preserve the closed export and OCR boundaries",
        )
    ]


def _audit_v014_contract(root: Path) -> list[Violation]:
    file_name = "docs/releases/v0.1.4.md"
    text = _read_text(root, file_name)
    required_terms = (
        "Bounded direct audio",
        "MP3",
        "WAV/PCM",
        "M4A/AAC",
        "15 minutes",
        "100 MiB",
        "Darwin arm64",
        "cache-only",
        "Python",
        "CLI",
        "stdio MCP",
        "active Publication",
        "Search/Ask",
        "timestamp Evidence",
        "Compiled Library Export v2",
        "Export v1",
        "LLM Wiki",
        "external wheels",
        "native binaries",
        RUNTIME_STRATEGY,
        "comparison-only",
    )
    if _contains_all_terms(text, required_terms):
        return []
    return [
        Violation(
            file=file_name,
            rule="v014_release_contract",
            message=(
                "v0.1.4 release notes must preserve bounded direct-audio and release boundaries"
            ),
        )
    ]


def _audit_stale_status(root: Path, files: Iterable[str]) -> list[Violation]:
    stale_patterns = (
        "not merged",
        "pending implementation",
        "placeholder-marker",
        "placeholder for",
        "tbd",
        "todo fill",
        "to be created",
        "to be filled",
        "to be determined",
        "stage 2 installed-package consumer smoke, tag creation, and github release publication "
        "are separate gates after this presentation-readiness work merges",
        "stage 2 must run from a separate branch after stage 1 merges",
        "runtime_promotion_status=not_evaluated",
        "0.0.0",
    )
    post_release_stale_patterns = (
        "github release metadata records the final tag and target commit when stage 3 creates "
        "the release",
        "describes release scope and verification before publication",
        "does not predeclare a future tag target",
        "tag and github release publication remain a separate authorized stage 3 action",
        "tag creation, github release publication, and pypi publication remain separate stage 3 "
        "authorization actions",
        *_POSTPUBLICATION_STALE_PATTERNS,
    )
    release_note = _read_text(root, _CURRENT_RELEASE_NOTE)
    verify_release = _read_text(root, "docs/how-to/verify-release.md")
    publication_verified = (
        re.search(r"(?m)^## Publication verification\s*$", release_note) is not None
        and re.search(
            rf"(?m)^## Completed v{re.escape(EXPECTED_VERSION)} Release Record\s*$",
            verify_release,
        )
        is not None
    )

    def current_surface(text: str, file_name: str) -> str:
        if file_name == "CHANGELOG.md":
            current_heading = re.search(
                rf"(?m)^## \[{re.escape(EXPECTED_VERSION)}\](?: .*)?$",
                text,
            )
            if current_heading is not None:
                text = text[current_heading.end() :]
                historical_heading = re.search(r"(?m)^## \[0\.1\.6\](?: .*)?$", text)
                if historical_heading is not None:
                    text = text[: historical_heading.start()]
        elif file_name == "docs/how-to/verify-release.md":
            historical_heading = re.search(
                r"(?m)^## Completed v0\.1\.6 Release Record\s*$",
                text,
            )
            if historical_heading is not None:
                text = text[: historical_heading.start()]
        return text

    violations: list[Violation] = []
    for file_name in files:
        text = current_surface(_read_text(root, file_name), file_name)
        lowered = text.lower()
        patterns = stale_patterns
        if publication_verified:
            patterns = stale_patterns + post_release_stale_patterns
        for pattern in patterns:
            matches = (
                _PLACEHOLDER_VERSION_PATTERN.search(lowered) is not None
                if pattern == "0.0.0"
                else pattern in lowered
            )
            if matches:
                violations.append(
                    Violation(
                        file=file_name,
                        rule="stale_release_status",
                        message=f"release-facing file contains stale phrase {pattern!r}",
                    )
                )
    return violations


def _audit_v015_contract(root: Path) -> list[Violation]:
    file_name = "docs/releases/v0.1.5.md"
    path = root / file_name
    if path.is_symlink() or not path.is_file():
        return [
            Violation(
                file=file_name,
                rule="v015_historical_contract",
                message="v0.1.5 historical release note is missing or not a regular file",
            )
        ]
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return [
            Violation(
                file=file_name,
                rule="v015_historical_contract",
                message="v0.1.5 historical release note could not be read",
            )
        ]
    if digest != _V015_HISTORICAL_SHA256:
        return [
            Violation(
                file=file_name,
                rule="v015_historical_contract",
                message="v0.1.5 historical release note immutable digest mismatch",
            )
        ]
    return []


def _audit_v016_historical_contract(root: Path) -> list[Violation]:
    file_name = "docs/releases/v0.1.6.md"
    path = root / file_name
    if path.is_symlink() or not path.is_file():
        return [
            Violation(
                file=file_name,
                rule="v016_historical_contract",
                message="v0.1.6 historical release note is missing or not a regular file",
            )
        ]
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return [
            Violation(
                file=file_name,
                rule="v016_historical_contract",
                message="v0.1.6 historical release note could not be read",
            )
        ]
    if digest != _V016_HISTORICAL_SHA256:
        return [
            Violation(
                file=file_name,
                rule="v016_historical_contract",
                message="v0.1.6 historical release note immutable digest mismatch",
            )
        ]
    return []


def _audit_v016_contract(root: Path) -> list[Violation]:
    release = _read_text(root, _CURRENT_RELEASE_NOTE)
    required = (
        "Evidence workspace",
        "MCP consumer failure-branch/recovery proof",
        "normal no-match",
        "capped",
        "evidence_not_found",
        "search_current_active_evidence",
        "cjk_scan_budget_exceeded",
        "narrow_query_or_use_projection_strategy",
        "supported dependency lines",
        "cryptography",
        "installed-wheel",
        "locked dependency",
        "setup-uv",
        "synthetic",
        "provider-free",
        "search_library_v2",
        "complete",
        "more_available",
        "capped",
        "read_evidence_v1",
        "evidence_text_sha256",
        "active Publication",
        "ten tools",
        "deterministic",
        "Source-byte-bound",
        "revision 2",
        "legacy",
        "v1",
        "no runtime promotion",
        "source archive or checkout",
        "zero assets",
        "PyPI distribution is outside",
        "cache-warmed",
        "atomic",
        "PdfIntakeReport",
        "failed extraction",
        "FAILED",
        "active Publication",
        "unchanged",
        "no schema",
        "no dependency",
    )
    violations: list[Violation] = []
    if not _contains_all_terms(release, required):
        violations.append(
            Violation(
                file=_CURRENT_RELEASE_NOTE,
                rule="v016_release_contract",
                message=(
                    "current release note must preserve the v0.1.7 contract and repair boundary"
                ),
            )
        )
    affirmative_overclaims = (
        re.compile(
            r"\b(?<!not )(?:improves?|improved|increases?|better) "
            r"(?:relevance|recall|precision|latency|throughput)\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:faster (?:agent )?retrieval|lower latency|higher throughput)\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:search is exhaustive|exhaustive across the corpus|"
            r"(?<!not )returns? total counts?)\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:segmentation|contextual[- ]retrieval quality).{0,24}"
            r"\b(?:is |are |was |were )?improved\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:offline installation works (?:from|on) an empty machine|"
            r"offline installation works with a cold cache|"
            r"empty machine with a cold cache)\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:dense retrieval|rrf|(?:the )?reranker) "
            r"(?:is|are) promoted into the runtime\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:is deployed in production|has (?:real-)?user adoption|"
            r"shows? (?:real-)?user adoption|has production adoption|"
            r"delivers? business value)\b",
            re.IGNORECASE,
        ),
        re.compile(r"\bgraphrag ships in this release\b", re.IGNORECASE),
        re.compile(r"\bocr runtime ships in this release\b", re.IGNORECASE),
        re.compile(r"\ban agent loop ships in this release\b", re.IGNORECASE),
        re.compile(r"\bhttp/saas ships in this release\b", re.IGNORECASE),
        re.compile(r"\ba new provider ships in this release\b", re.IGNORECASE),
        re.compile(r"\b(?:is|was) published on pypi\b", re.IGNORECASE),
        re.compile(
            r"\buploaded release assets are included\b",
            re.IGNORECASE,
        ),
    )
    for file_name in RELEASE_FACING_FILES:
        text = _read_text(root, file_name)
        if file_name == "CHANGELOG.md":
            current_heading = re.search(
                rf"(?m)^## \[{re.escape(EXPECTED_VERSION)}\](?: .*)?$",
                text,
            )
            if current_heading is not None:
                text = text[current_heading.end() :]
                historical_heading = re.search(r"(?m)^## \[0\.1\.6\](?: .*)?$", text)
                if historical_heading is not None:
                    text = text[: historical_heading.start()]
        elif file_name == "docs/how-to/verify-release.md":
            historical_heading = re.search(
                r"(?m)^## Completed v0\.1\.6 Release Record\s*$",
                text,
            )
            if historical_heading is not None:
                text = text[: historical_heading.start()]
        normalized = " ".join(text.split())
        if any(pattern.search(normalized) for pattern in affirmative_overclaims):
            violations.append(
                Violation(
                    file=file_name,
                    rule="v016_release_overclaim",
                    message="current v0.1.7 surface contains an affirmative excluded claim",
                )
            )

    for file_name in ENTRY_POINT_FILES:
        text = _read_text(root, file_name)
        if len(re.findall(r"(?m)^# ", text)) != 1:
            violations.append(
                Violation(
                    file=file_name,
                    rule="single_h1",
                    message="current entry point must contain exactly one H1",
                )
            )
    return violations


def _audit_prepublication_publication_claims(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    for file_name in (_CURRENT_RELEASE_NOTE, "docs/how-to/verify-release.md"):
        text = _read_text(root, file_name)
        if file_name == _CURRENT_RELEASE_NOTE:
            if re.search(r"(?m)^## Publication verification\s*$", text) is not None:
                continue
        else:
            completed_heading = re.search(
                rf"(?m)^## Completed v{re.escape(EXPECTED_VERSION)} Release Record\s*$",
                text,
            )
            if completed_heading is not None:
                text = text[: completed_heading.start()]
            historical_heading = re.search(
                r"(?m)^## Completed v0\.1\.6 Release Record\s*$",
                text,
            )
            if historical_heading is not None:
                text = text[: historical_heading.start()]
        normalized = " ".join(text.split())
        if any(
            pattern.search(normalized)
            for pattern in _PREPUBLICATION_PUBLICATION_CLAIM_PATTERNS
        ):
            violations.append(
                Violation(
                    file=file_name,
                    rule="v016_prepublication_publication_claim",
                    message=(
                        "current release surface must use publication policy wording until "
                        "Publication verification is present"
                    ),
                )
            )
    return violations


def _audit_consumer_smoke_wheel_selection(
    root: Path,
    files: Iterable[str],
) -> list[Violation]:
    violations: list[Violation] = []
    exact_wheel = f"dist/{_CURRENT_WHEEL}"
    for file_name in files:
        text = _read_text(root, file_name)
        current_text = _readme_with_archive(root, file_name, text)
        if file_name == "docs/how-to/verify-release.md" and "## Stage 1" in text:
            current_text = text.split("## Stage 1", maxsplit=1)[1]
            if "## Completed v0.1.6 Release Record" in current_text:
                current_text = current_text.split(
                    "## Completed v0.1.6 Release Record",
                    maxsplit=1,
                )[0]
        if exact_wheel not in current_text:
            violations.append(
                Violation(
                    file=file_name,
                    rule="consumer_smoke_wheel_selection",
                    message=f"consumer smoke must name {exact_wheel}",
                )
            )
        if "dist/*.whl" in current_text or any(
            old_wheel in current_text
            for old_wheel in (
                "multimodal_knowledge_engine-0.1.1-py3-none-any.whl",
                "multimodal_knowledge_engine-0.1.2-py3-none-any.whl",
                "multimodal_knowledge_engine-0.1.3-py3-none-any.whl",
                "multimodal_knowledge_engine-0.1.6-py3-none-any.whl",
                "multimodal_knowledge_engine-0.1.5-py3-none-any.whl",
            )
        ):
            violations.append(
                Violation(
                    file=file_name,
                    rule="consumer_smoke_wheel_selection",
                    message="consumer smoke must name the single current release wheel",
                )
            )
    return violations


def _audit_current_build_wheel_selection(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    current_wheel = _CURRENT_WHEEL
    stale_wheel = "multimodal_knowledge_engine-0.1.6-py3-none-any.whl"
    for file_name in CURRENT_BUILD_WHEEL_COMMAND_FILES:
        text = _read_text(root, file_name)
        if not text:
            continue
        if current_wheel not in text or stale_wheel in text:
            violations.append(
                Violation(
                    file=file_name,
                    rule="current_build_wheel_selection",
                    message=f"current build command must name {current_wheel}",
                )
            )
    return violations


def _audit_downstream_candidate_boundary(root: Path) -> list[Violation]:
    file_name = "docs/releases/v0.1.2.md"
    text = _read_text(root, file_name)
    required_terms = (
        "https://github.com/iTao-AI/night-voyager/pull/21",
        "16fae017ced5fe67da3fae4a01f26e9e9f1084aa",
        "independent consumer",
        "pre-release candidate",
        "synthetic fixtures",
        "strict receipt",
        "did not validate the final v0.1.2 wheel",
        "does not prove production adoption",
        "hosted deployment",
        "real-user outcomes",
        "is not an MKE CI dependency",
        "does not require a downstream lock update",
    )
    if not _contains_all_terms(text, required_terms):
        return [
            Violation(
                file=file_name,
                rule="downstream_candidate_boundary",
                message=(
                    "release notes must preserve the exact downstream pre-release "
                    "candidate and non-production boundary"
                ),
            )
        ]
    normalized = " ".join(text.split())
    affirmative_overclaims = (
        re.compile(
            r"\bfinal v0\.1\.2 wheel (?:was|is|has been) validated\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:proves|proved|demonstrates|demonstrated|confirms|confirmed) "
            r"(?:production adoption|hosted deployment|real-user outcomes)\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:is|was|has been) an? MKE CI dependency\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\b(?:a )?downstream lock update (?:is|was|remains) required\b",
            re.IGNORECASE,
        ),
        re.compile(
            r"\brequires a downstream lock update\b",
            re.IGNORECASE,
        ),
    )
    if any(pattern.search(normalized) for pattern in affirmative_overclaims):
        return [
            Violation(
                file=file_name,
                rule="downstream_candidate_boundary",
                message="release notes must not add affirmative downstream overclaims",
            )
        ]
    return []


def _audit_public_boundary(root: Path, files: Iterable[str]) -> list[Violation]:
    patterns = {
        "absolute local path": re.compile(r"/Users/[^\s)`]+"),
        "raw gstack artifact": re.compile(r"(\.gstack|rollout-|raw GStack)", re.IGNORECASE),
        "model cache path": re.compile(r"(Library/Caches|\.cache/huggingface|model-cache)"),
        "credential": re.compile(r"(token|secret|password|cookie|api[_-]?key)\s*=", re.IGNORECASE),
        "stack trace": re.compile(r"Traceback \(most recent call last\):"),
        "non-neutral public positioning": re.compile(
            r"\b(Career|portfolio|resume|showcase|interview artifact)\b",
            re.IGNORECASE,
        ),
    }
    violations: list[Violation] = []
    for file_name in files:
        text = _read_text(root, file_name)
        for label, pattern in patterns.items():
            if pattern.search(text):
                violations.append(
                    Violation(
                        file=file_name,
                        rule="public_boundary",
                        message=f"release-facing file contains {label}",
                    )
                )
    return violations


def audit_release_presentation(root: Path) -> list[Violation]:
    root = root.resolve()
    release_files = _tracked_release_files(root)
    violations: list[Violation] = []
    violations.extend(_audit_version_identity(root))
    violations.extend(_audit_runtime_default(root))
    violations.extend(_audit_readme_presentation(root))
    violations.extend(_audit_comparison_boundary(root, release_files))
    violations.extend(_audit_compiled_library_claim_boundary(root, COMPILED_LIBRARY_CLAIM_FILES))
    violations.extend(_audit_direct_audio_claim_boundary(root, DIRECT_AUDIO_CLAIM_FILES))
    violations.extend(_audit_stale_terminal_asr_denial(root))
    violations.extend(_audit_release_notes_links(root))
    violations.extend(_audit_v013_contract(root))
    violations.extend(_audit_v014_contract(root))
    violations.extend(_audit_v015_contract(root))
    violations.extend(_audit_v016_historical_contract(root))
    violations.extend(_audit_v016_contract(root))
    violations.extend(_audit_current_publication_records(root))
    violations.extend(_audit_prepublication_publication_claims(root))
    violations.extend(_audit_stale_status(root, RELEASE_STATUS_FILES))
    violations.extend(_audit_consumer_smoke_wheel_selection(root, CONSUMER_SMOKE_COMMAND_FILES))
    violations.extend(_audit_current_build_wheel_selection(root))
    violations.extend(_audit_downstream_candidate_boundary(root))
    violations.extend(_audit_public_boundary(root, release_files))
    return violations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=f"Audit v{EXPECTED_VERSION} release presentation docs."
    )
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--json", action="store_true", help="emit the closed JSON result")
    args = parser.parse_args(argv)

    violations = audit_release_presentation(args.root)
    payload = {
        "status": "ok" if not violations else "failed",
        "violations": [asdict(violation) for violation in violations],
    }
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
