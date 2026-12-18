# Engineering decisions and limitations

This is a production-inspired portfolio project built on synthetic data. It is not an
enterprise-grade or production-ready system.

## Key decisions

| Decision | Why |
|---|---|
| Timestamp watermark in a Snowflake control table | Progress survives restarts and is visible in one place |
| 5-minute lookback and a fixed upper bound per run | Re-reads recent rows to catch late commits; the upper bound stops rows slipping between runs |
| Load, MERGE and watermark update in one transaction | A failed run rolls back completely, so the bookmark never moves without the data |
| MERGE updates a row only if `updated_at` is newer | Reprocessing the same rows changes nothing (idempotent) |
| `QUALIFY ROW_NUMBER()` before the MERGE | Snowflake fails when two source rows match one target row, so only the latest version is kept |
| Hard deletes recorded by a trigger, applied as a marker | The deleted ID is captured at delete time; rows are marked, not removed, so order history stays intact |
| Only customers without orders are hard-deleted | The foreign key would block the delete otherwise |
| Deleted customers stay in `dim_customers` with `is_active` and `deletion_type` | Orders from deleted customers still join to a customer row |
| dbt staging as views, marts as tables | Cheap, always-current cleanup layer; stored star schema for reporting |
| Airflow tasks call each virtualenv's own executables | Airflow, dbt and the pipeline keep separate dependencies |
| Key-pair authentication for the pipeline user | A service user has no password; the private key stays outside the repository |
| Separate read-only `reporting_role` | BI tools never get write access or raw data |

## What was verified

- Full load, then replaying all history from 1970: no duplicates, MERGE reports zero changes.
- A forced failure before commit: tables and watermarks unchanged, status recorded as FAILED, retry succeeds.
- dbt tests (12) pass, and an orphan order in RAW makes the relationships test fail.
- The reconciliation script fails when Postgres changes without a load and passes after one.
- The reporting role can read `analytics` and is denied `raw` when secondary roles are off.

## Limitations

- **Simulated CDC.** Deletes come from a trigger, not the transaction log. `TRUNCATE` is not
  captured, the trigger adds work to every delete, and only DELETE events are recorded.
- **Lookback is a heuristic.** A transaction open for longer than five minutes could still
  commit a row older than the lookback window. Delete events use an increasing ID with no
  lookback, so an event committed out of order could be missed. Real CDC avoids both.
- **Personal data is not erased.** A hard-deleted customer keeps name and email in RAW.
  A real erasure process would null out personal fields.
- **Row-by-row batches into landing tables** (not a staged `COPY`). Fine for thousands of
  rows, not for millions.
- **Local orchestration.** Airflow runs on one machine with SQLite. There is no high
  availability, alerting, CI/CD or separate environments.
- **Dependency risk.** The pinned dbt-core version is a beta release; move to a stable
  release when it is available.
- **Reporting role.** Snowflake secondary roles can widen a session's access. A dedicated
  reporting user holding only `reporting_role` would close that gap.
- **Private key.** It is stored unencrypted with owner-only file permissions; a secrets
  manager or passphrase would be the next step.
- **Synthetic data only.** Volumes and update patterns are small and simplified.

## Possible next steps

Real log-based CDC (for example Debezium), staged bulk loading, CI that runs dbt and the
reconciliation checks, alerting on failed Airflow runs, and an incremental dbt model for the
fact table.
