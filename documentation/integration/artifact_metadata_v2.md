# Artifact metadata v2

**Team review draft 0.1. Proposed migration v2.**
Anshu and Hitha agreed to the separate artifact table. Field definitions, exact constraints, version registration and migration execution remain open. The existing implementation is the bounded v1 fixture path on DuckDB 2.0.1.

| Field | Type | Null / default | Rule, purpose and example |
|---|---|---|---|
| run_id | UUID | NOT NULL via PK; none | One evidence row per successful run; mirrors meta.ingestion_runs.run_id. Example 00000000-0000-4000-8000-000000000001. |
| source_file_id | UUID | NOT NULL; none | Same source as parent run; composite FK to meta.ingestion_runs(source_file_id, run_id), which is already unique and references meta.source_files. Example 00000000-0000-4000-8000-000000000002. |
| artifact_sha256 | VARCHAR | NOT NULL; none | Lowercase hex, exactly 64 characters of verified finalized normalized Parquet SHA-256; example 64 lowercase a characters. Not original-file SHA-256, not globally unique. |
| artifact_size_bytes | BIGINT | NOT NULL; none | Positive verified exact byte count; example 4096. Maps from manifest size_bytes, not raw decompressed or compressed bytes. |
| artifact_locator | VARCHAR | NOT NULL; none | Exact manifest path, e.g. normalized/test-01.parquet, portable relative locator anchored by a verified root. SQL defends against basic malformed shape; existing validator still applies Windows reserved names, traversal/alias/link protection and path-specific rules. Store no absolute path. The v1 parser also uses a 512-character limit. SQL is a weaker shape check and does not replace manifest validation. |
| manifest_version | INTEGER | NOT NULL; none | Positive, registered wire version, e.g. 1. The proposed writer must enforce registered values. Current fixture manifests recognize only integer version 1. |
| normalized_contract_version | VARCHAR | NOT NULL; none | Canonical agreed normalization contract identifier, e.g. focus-1.0-finops-v1. Sourced from reviewed producer/invocation provenance; do not add an unrecognized field to strict v1 manifest entries. Unknown/incompatible identifiers fail closed. |

```sql
CREATE TABLE meta.ingestion_run_artifacts (
    run_id UUID PRIMARY KEY,
    source_file_id UUID NOT NULL,
    artifact_sha256 VARCHAR NOT NULL
        CHECK (regexp_full_match(artifact_sha256, '[0-9a-f]{64}')),
    artifact_size_bytes BIGINT NOT NULL CHECK (artifact_size_bytes > 0),
    artifact_locator VARCHAR NOT NULL
        CHECK (length(artifact_locator) BETWEEN 1 AND 512
           AND regexp_full_match(artifact_locator, '[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*')
           AND NOT regexp_matches(artifact_locator, '(^|/)[.]{1,2}(/|$)')
           AND NOT regexp_matches(artifact_locator, '[.](/|$)')),
    manifest_version INTEGER NOT NULL CHECK (manifest_version > 0),
    normalized_contract_version VARCHAR NOT NULL
        CHECK (length(normalized_contract_version) BETWEEN 1 AND 64
           AND regexp_full_match(normalized_contract_version, '[a-z0-9]+([._-][a-z0-9]+)*')),
    FOREIGN KEY (source_file_id, run_id)
        REFERENCES meta.ingestion_runs (source_file_id, run_id)
);
```
The design adds one table with a run PK, a same-schema pair FK and field checks. The v1 manifest additionally limits paths to 16 segments of at most 128 characters, requires an alphanumeric or underscore segment start, forbids Windows device names and requires a `.parquet` suffix (case-insensitive). For example, SQL accepts `normalized/example.csv` and `normalized/CON.parquet`, while the manifest rejects both. File and alias checks still apply during verified staging. No original checksum, timestamp, status or bytes duplication. FK checks parent identity, **not** succeeded. One writer: while publishing verified snapshot, insert charges/issues, update parent to succeeded, verify exactly one succeeded state/source match, and insert evidence and commit atomically. A failed attempt cannot create durable success evidence. Enforce append-only evidence via controlled writer interface and file ownership; DuckDB DDL here does not enforce immutability against arbitrary process access. Multiple committed evidence associations per original are treated as ambiguous, not resolved by selecting latest. Replay no-op requires exact matching hash/size/version/locator, verified incoming bytes and unique prior succeeded evidence. Legacy v1 cannot be certified by locator alone; no backfill. Corrected, recompressed, relocated and multipart inputs require separate policies.

## Migration acceptance
1. Preserve v1 table definitions, row data, identities and exact v1 ledger checksum. Baseline inventory on empty and populated disposable initialized v1; include positive and negative USD/EUR and missing-currency zero. Dispatcher validates a contiguous approved ledger v1 then v2, canonical expected names/hashes, exact column/constraint/index signatures and no incompatible overlapping catalog. Reject unknown versions, partial catalog, checksum drift and unexpected widening, orphan evidence or standalone conflicting indexes. Legacy v1 binary is expected to refuse a v2 ledger; plan compatible upgrade ordering, not mixed writers.
2. Begin one transaction for additive DDL and deterministic checksummed v2 ledger row. Inject failure after DDL and before/after ledger insert but before commit; reopen independently and compare v1 catalog/rows/totals; successful reopen and a second dispatcher run must not change the ledger or data. Verify a tested checkpoint-consistent backup and separate restore plan before any later authorized active upgrade; never improvise downgrade.
3. Exercise null/invalid SHA, size zero/negative/out-of-range, malformed path/version, duplicate run, mismatched parent pair, pending/failed parent, legitimate identical bytes under different sources and stale/ambiguous/missing evidence. For v2 application acceptance compare both money aggregates per currency before/after replay; include confirmed rollback, lost commit acknowledgment and multi-member rollback. No automatic retry where commit outcome is unknown.
4. A disposable DuckDB 2.0.1 probe using the exact v1 parent definitions confirmed the proposed key and field constraints and demonstrated that pending and failed parents pass the FK. The probe checked the relation only. Migration, rollback/reopen acceptance and replay remain future tests.
