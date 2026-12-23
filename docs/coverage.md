# Original milestone coverage

Historical record of the initial implementation. See [current coverage](capabilities.md) for the real-data release.

The specifications describe a larger target. A phase record denotes an implementation checkpoint. Production gates remain open.

| Requirements | Implementation and evidence | Remaining scope |
| --- | --- | --- |
| FR-01–03 | data, importer, demo, test_data, test_olist | Bounded local files only, no streaming or row-level repair workflow |
| FR-04–07 | analytics, stats, features, test_metrics and browser JSON export | Purchase-only events prevent funnel inference. Limited feature registry, no CSV export |
| FR-08–09, FR-11, FR-13 | supervised, survival, artifacts, test_models, test_api | Fixed candidate budgets, no SHAP, separate calibration fit or probabilistic CLV |
| FR-10 | forecast, test_time | Single-level aggregation. Advanced seasonal option unbenchmarked |
| FR-12, FR-14 | risk, segments, fraud, test_risk and review endpoint | Synthetic anomaly truth only. Fraud file adapter unbenchmarked |
| FR-15–16 | rank, basket, transactions, test_rank | Dense bounded catalog. No large-scale sparse index or temporal rule stability report |
| FR-17–18 | language, images, vision, test_product | Lightweight fixtures only. No pretrained deep training or independent real corpus |
| FR-19–20 | design, experiment, causal, test_evidence | Synthetic evidence only. No longitudinal intervention adapter or Monte Carlo power report |
| FR-21–23 | inventory, pricing, policy, test_decisions | Single-site assumptions, no automatic forecast linkage or contextual reinforcement learning |
| NFR | test_control, test_ops, e2e, benchmark and operations guide | Local trust model. No production SSO, automated retention, load certification, independent security assessment or cloud deployment |

The application uses versioned SQL scripts, a durable database queue, local private files and a single API for task submissions. Redis and Celery are unnecessary for this profile. MLflow logging requires an operator-provided URI and was not exercised. A daily drift dispatch can be invoked with `python -m retailiq.schedule`. No recurring external automation is installed. Drift uses observed windows, without mature-label performance tracking.

The [evidence notebook](../notebooks/evidence.ipynb) covers descriptive statistics, linear parity, backpropagation and generated treatment effects. Rich task-specific visualizations, generated TypeScript contracts and comprehensive accessibility testing remain open. The system and ERD diagrams under specs are design references. The executable topology is defined in compose.yaml.
