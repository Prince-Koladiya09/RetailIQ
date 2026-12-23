# Local operations

Keep both ports on loopback. Use a trusted machine and a private data directory. Anyone with filesystem or Docker access can issue an admin token. Tokens expire after eight hours. Sign out on shared browsers and rotate the signing secret after suspected disclosure. Never accept external joblib files. Checksums assume trusted database metadata. Use synthetic data until deployment authentication, isolation review and deletion policy are complete.

## Triage

Check /health/ready and docker compose ps. Inspect Operations for failed jobs and the admin-only /api/v1/metrics for attempts. Keep the request ID. Avoid sending records or tokens to support. Restart a stalled worker with docker compose restart worker. A crashed claim expires in 900 seconds. Only the latest attempt can publish a result. Canceled work can consume CPU until the current function returns. Disk artifacts can outlive canceled tasks.

Compare drift in Operations against the first 80 percent of observed times. Review PSI above 0.2. This is a heuristic. Inspect label maturity before retraining and compare the validation winner and baseline before any manual promotion. Use Models to roll back the current alias after two successful promotions.

## Recovery

Stop writers before backups. Preserve the private volume and a consistent PostgreSQL dump together, encrypted outside the repository. Restore to a separate instance and check manifests and aliases before changing traffic. For SQLite run `uv run python -m scripts.restore_check` after demo to rehearse a database copy and verify imported Parquet checksums. This test excludes model files. Keep snapshots and versions referenced by jobs or aliases. Review unreferenced files manually. No background deletion is enabled.
