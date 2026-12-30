"""Bounded Evidence materialization under the store's validated read transaction."""

import sqlite3

from mke.adapters.sqlite import EvidenceNotFoundError, EvidenceResponseTooLargeError
from mke.domain import ActivePublicationObservation
from mke.revisit import MAX_BYTES, MAX_RECORDS, MAX_TEXT

_JOIN = """
    FROM sources s
    JOIN assets a ON a.asset_id=s.asset_id
    JOIN publications p ON p.source_id=s.source_id
    JOIN runs r ON r.run_id=p.run_id AND r.source_id=s.source_id AND r.state='published'
    JOIN run_manifests m ON m.run_id=r.run_id AND m.asset_sha256=a.sha256
    JOIN evidence e ON e.run_id=r.run_id AND e.source_id=s.source_id
    WHERE s.active_publication_id IS NOT NULL
"""
_FIELDS = """
    SELECT s.display_name, s.source_id, a.sha256, p.publication_id, p.revision,
           p.run_id,e.evidence_id,e.locator_kind,e.locator_start,e.locator_end,e.text
"""
_BUDGET = """
    SELECT count(*),max(length(cast(e.text as blob))),
           sum(length(cast(e.text as blob))),max(length(cast(s.display_name as blob)))
"""


def select_rows(
    conn: sqlite3.Connection,
    observation: ActivePublicationObservation,
    source_ids: tuple[str, ...] | None,
    anchors: tuple[str, ...],
) -> tuple[str, list[sqlite3.Row], dict[str, sqlite3.Row]]:
    library = conn.execute("SELECT library_id FROM libraries WHERE name='default'").fetchone()
    if not library:
        raise EvidenceNotFoundError
    join = _JOIN
    if source_ids is not None:
        join += " AND s.source_id IN (" + ",".join("?" for _ in source_ids) + ")"
    current = join + " AND p.publication_id=s.active_publication_id"
    params = source_ids or ()
    count, largest, size, label = conn.execute(_BUDGET + current, params).fetchone()
    if count != observation.active_evidence_count:
        raise EvidenceNotFoundError
    if count and (count > MAX_RECORDS or largest > MAX_TEXT or size > MAX_BYTES or label > 1024):
        raise EvidenceResponseTooLargeError
    rows = conn.execute(
        _FIELDS
        + current
        + """
        ORDER BY a.sha256,e.locator_kind,e.locator_start,e.locator_end,e.evidence_id
        """,
        params,
    ).fetchall()
    historic: dict[str, sqlite3.Row] = {}
    if anchors:
        marks = ",".join("?" for _ in anchors)
        where = (
            join
            + f"""
            AND e.evidence_id IN ({marks}) AND p.revision BETWEEN 1 AND s.active_revision
            AND (p.revision<s.active_revision OR p.publication_id=s.active_publication_id)
            AND length(cast(e.text as blob))<=?
            AND m.evidence_count=(SELECT count(*) FROM evidence x WHERE x.run_id=p.run_id)
            AND NOT EXISTS(SELECT 1 FROM evidence x
                WHERE x.run_id=p.run_id AND x.source_id<>s.source_id)
        """
        )
        for row in conn.execute(_FIELDS + where, (*params, *anchors, MAX_TEXT)):
            historic[row["evidence_id"]] = row
    return library[0], rows, historic
