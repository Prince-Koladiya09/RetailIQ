# RetailIQ — Technical Architecture & ML Specification
**Volume 2 of 3 — System design, data and model contracts — Version 1.0**

## 1. Architecture decisions and service boundaries
Use a modular monolith for analytics and serving, with separately running API and background worker processes sharing the same Python domain packages. Keep deployment simple while enforcing module interfaces. Do not split into microservices or require Kubernetes until measured load justifies it. Use Python 3.11 as an initial target, a locked dependency graph, FastAPI/Pydantic, SQLAlchemy/Alembic, PostgreSQL, Redis/Celery, MLflow, Parquet/DuckDB, and Next.js/TypeScript/Plotly. Actual compatible dependency versions must be resolved and tested in Phase 0; do not claim current version numbers without verification.
| Layer / component | Responsibility and flow |
|---|---|
| Browser | Next.js frontend requests JSON/OpenAPI contracts; never connects directly to database, artifact store or MLflow. |
| API | FastAPI validates RBAC, queries reports/results, accepts commands, creates jobs transactionally, returns status and model metadata. |
| Orchestration | Celery worker executes ingestion, profiling, features, training, evaluation, forecasting, exports and monitoring; Redis broker; scheduler for recurring drift checks. |
| Analytics domain | Pure typed functions, pandas/Polars and DuckDB over immutable Parquet; feature and algorithm adapters, no HTTP dependency. |
| Metadata and results | PostgreSQL: organizations, sources, datasets, jobs, metrics, published outputs, decisions and audit events. |
| Artifact storage | Local filesystem volume in dev through object-store interface; S3-compatible private store in deployment, checksum-addressed raw and model artifacts. |
| Experiment registry | MLflow tracking backend and artifact storage; application ModelVersion table controls approval and serving aliases. |
| Observability | Structured logs, Prometheus metrics, drift reports, health/readiness endpoints; optional Grafana dashboard. |
### Execution flow
Source files → raw object hash → schema validation/quarantine → canonical snapshot → as-of features → train/validation/test split → experiment tracking → candidate model artifact → evaluation and governance → champion pointer → stored predictions/API → UI. Job status, lineage, failure reason and audit metadata travel alongside. Dashboard requests read precomputed aggregates where practical; training and report computation are asynchronous.
### Runtime profiles
Use compose core (web, api, worker, db, redis, tracking), optional ops (monitoring/scheduler) and deep (GPU/optional packages). Local tests use isolated temp storage and deterministic small fixtures with PostgreSQL integration where transactions matter. Avoid requiring cloud credentials. Use Docker Compose health checks, mounted private data, migrations and readiness gates. Cloud architecture can map web/API/worker onto managed containers, PostgreSQL to RDS, objects to S3 and broker to managed Redis; deploy only after explicit configuration and budget review.

## 2. Repository layout and dependency rules
```
retailiq/
  AGENTS.md                 # build rules and phase pointer
  README.md                 # startup, demo, architecture, limitations
  pyproject.toml, uv.lock    # Python root; lock tested by CI
  apps/api/retailiq_api/    # routes, auth, DTOs, service wiring
  apps/worker/              # Celery tasks, scheduler, idempotent execution
  apps/web/                 # Next.js frontend and typed API client
  packages/retailiq/
    domain/                 # entities, protocols, errors, eligibility
    config/                 # settings, schema and run configs
    data/                   # adapters, validation, snapshots, repositories
    features/               # fit/transform, time-aware definitions
    analytics/              # EDA, SQL metrics, stats, experimentation
    models/                 # adapters by task and from_scratch/
    evaluation/             # splitters, metrics, comparison, explainability
    decision/               # causal, optimization, simulation
    registry/               # MLflow integration, artifact manifests
    monitoring/             # drift, quality and feedback
    infrastructure/         # DB, storage, security, logging
  migrations/               # Alembic and schema migration tests
  configs/                  # sample/demo/full task YAML
  datasets/                 # schemas, tiny fixtures; no big/raw datasets
  notebooks/                # thin exploratory clients of packages
  scripts/                  # CLI/demo/bootstrap/data adapters
  tests/{unit,integration,contracts,e2e,ml,security}/
  docs/{adr,model_cards,api,phases}/
  infra/{compose,monitoring,cloud}/
  .github/workflows/
  Makefile, compose.yaml, .env.example, .gitignore
```
### Dependency direction
Domain/config are dependency-light and must not import frameworks. Data/features/analytics/models/evaluation/decision depend on domain contracts. Registry, infrastructure and monitoring implement ports. API and worker wire application services to adapters. UI consumes generated or validated OpenAPI types. Avoid circular imports, duplicated feature calculations, notebook-only business logic, global mutable model objects and runtime pickle loading from user uploads.
- Core Python environment uses lockfile (uv or an explicitly equivalent solution). Separate extras for deep/CV, boosted models, scientific optimization and experiments; CPU demo needs no CUDA.
- Typed configuration uses pydantic-settings; task configs reject unknown fields and invalid horizon/split values. Secrets come from environment or secret store, never in committed YAML.
- Public services use structured exceptions, domain IDs, UTC timestamps and explicit units. Pure calculations accept data/config and return values; repositories and storage interfaces own I/O.

## 3. Logical data model and integrity
All core dataset rows are scoped by org_id and dataset_version_id. Keep source natural IDs as strings; canonical keys are namespace-qualified strings or deterministic opaque IDs. Cross-source entities cannot be joined unless an explicit, validated mapping exists. Monetary fields use decimal precision (or integer minor units with currency); timestamps timezone-aware UTC with source timezone recorded. Use NULL for unknown values, not magic zeros.
| Canonical table / grain | Required fields and constraints |
|---|---|
| customers / customer | customer_id PK, signup_at nullable, region nullable, segment_attributes optional; no name or street address by default |
| products / SKU | product_id PK, category_id nullable, name nullable, unit_cost nullable, currency nullable, active flag |
| orders / order | order_id PK, customer_id FK, placed_at, paid_at nullable, status, currency, completed_at nullable |
| order_items / line | line_id PK, order_id FK, product_id FK, quantity > 0, unit_price ≥ 0, discount ≥ 0, refund_amount nullable |
| payments / payment | payment_id PK, order_id FK, time, amount, method_category, payment_status; no card/credential values |
| reviews / review | review_id PK, product_id FK nullable if order-level, order_id nullable, created_at, rating nullable 1–5, body nullable, language nullable |
| events / event | event_id PK, event_at, customer_id or session pseudonym, type, product_id nullable, consent/state as applicable |
| inventory / SKU-site-time | product_id, warehouse_id, observed_at composite key; on_hand, reserved, lead_time_days, stockout flag |
| campaigns / assignment | experiment_id, unit_id, treatment, assigned_at, eligible flag; unique unit/experiment; separate attributed outcome observations |
| fraud_labels / label | transaction_id, observed_at, label, label_at, source, certainty; label_at not before observed_at |
| product_images / image | image_id, product_id nullable, storage_uri, checksum, category_label, license, source namespace |
### Storage and data constraints
Parquet canonical data partitioned by namespace, version and event date where useful; primary keys and FKs validated by deterministic checks before publishing immutable manifests. PostgreSQL transactional tables store metadata and result summaries, not every analytical fact. Staging imports are validated before atomic snapshot publish. Partitioning must not fragment small data. Standardize status mapping in adapters; preserve original values in approved audit metadata.
Do not export raw text or private identifiers by default. Hash/pseudonymize identifiers using organization-specific keyed tokenization where needed; maintain no reversal mapping unless necessary and authorized. Every query filters org_id and relevant snapshot.

## 4. Dataset adapters, eligibility and feature contracts
| Dataset namespace | Module eligibility and caveats |
|---|---|
| retail_demo | Deterministic generated customers, orders, events, inventory, treatments, fraud labels and synthetic reviews; supports CPU pipeline tests and demo. Document generator mechanisms and injected signal. |
| olist | Primary real-retail adapter: orders, order-item, customer, product, payment, review data when provided. Verify actual schema/version. No assumed inventory, browsing, randomized treatments or true fraud labels. |
| online_retail | Optional independent RFM/basket benchmark; handle returns and anonymous buyers explicitly. |
| m5 | Independent demand forecasting benchmark, hierarchical items/store series; preserve published time ordering. No fabricated customers. |
| instacart | Independent recommendation/basket benchmark; use provided ordered interactions and task-appropriate split. |
| ieee_fraud | Independent supervised fraud benchmark with reliable labels where provided; time splits, leakage and identifier privacy. |
| reviews, images | Independent licensed NLP/CV benchmarks. Group dedupe; no artificial linkage to Olist. |
Explicitly check download/license permissions. Do not commit large datasets or redistribute them. CLI accepts user-provided paths; smoke tests work offline. Dataset manifest: dataset_id, org_id, namespace, schema_version, source_name, license_note, is_synthetic, ingest_time, source_files[{sha256, size, object_key}], row_counts, range, quality_report_id, snapshot_hash, eligibility_flags.
### Feature record and split contract
Feature row grain: (entity_key, as_of, feature_set_version, snapshot_id). FeatureDefinition contains name, dtype, grain, source_columns, lookback, transform, null_policy, available_at rule and version. Feature build only uses event_at ≤ as_of and known_at ≤ as_of where available; late-record corrections never silently rewrite published snapshots. Labels use (as_of, horizon_end] and require matured outcome windows. Training pipeline may fit encoders, imputers, scaling and selectors on training only; time-aware target encodings fitted in-fold. SMOTE/class-balancing operations training-fold only. Keep entity/group split to prevent duplicates across folds.
### Preprocessing and analysis
Use Pandera or equivalent schema validation; quarantine malformed rows with reason and bounded redacted sample. Deduplicate by explicit key and stable policy. Imputation, one-hot/ordinal/target/frequency encoding, log/Box-Cox/Yeo-Johnson, Standard/MinMax/Robust scaling, IQR/Z-score as appropriate per model. Candidate feature selectors include variance, ANOVA/chi-square when domain valid, mutual information, RFE, L1 and tree importance. PCA, LDA, t-SNE, UMAP and autoencoder projections are benchmark or visualization modules; evaluate projection effect and fit on training only where predictive.

## 5. Shared model interface, split policy and registry
Define a task protocol, not a hard-coded all-in-one pipeline. Each adapter exposes supported task, required capabilities, validate(config, data), fit(train, validation, config), predict(fitted, inputs), evaluate(predictions, targets, split), explain(fitted, inputs), save(artifact_store), load(verified_manifest). Unsupported explain/interval methods return explicitly typed "not available." Use scikit-learn-compatible pipelines/wrappers or adapters for specialized algorithms. All execution goes through a shared TaskRunner.
| Contract | Mandatory fields |
|---|---|
| RunSpec | run_id, org_id, task, dataset_snapshot_id, feature_version, label_version, config_hash, seed, split_spec, resource_budget, candidate_specs |
| SplitSpec | strategy, time boundaries, horizon, purge gap if needed, group key, fold IDs, immutable assignment/fingerprint |
| PredictionRecord | organization, entity, as_of, horizon, task, model_version_id, prediction payload, uncertainty if supported, input_snapshot, created_at |
| EvaluationReport | run_id, cohort and sample counts, baseline, candidate metrics, fold variability, test results, limitations, subgroup diagnostics, decision |
| ArtifactManifest | format_version, model_type, trusted artifact URI, sha256, code commit, lock hash, feature schema, fitted transform, model card, created_at |
### Evaluation and promotion
Model selection on validation or cross-validation only. Hold out test set until final selected candidate is frozen; evaluate once per experiment design, and do not tune from test. For temporal tasks, use chronological splits, rolling-origin folds and purge/embargo where label windows overlap. Use blocked group or stratified folds only when valid; document rationale. Compare baseline and candidate on identical eligible rows, splits, and metrics. Use seeded randomness and confidence/bootstrapped intervals when dependencies permit.
Default promotion: predeclare primary metric and direction, minimum practical improvement against baseline (configurable; default 1% relative for positive error/loss or 0.01 absolute for bounded ranking score), no material guardrail regression (default ≤ 5% relative on defined error metric), sufficient support, leakage/integrity checks and signed-off model card. Undefined/zero-denominator metrics are null with reasons. In demo, choose baseline when evidence is inconclusive; selection thresholds are design targets, not guaranteed quality.
MLflow logs metrics, params, artifacts and tags; Postgres holds application version IDs and atomic champion pointer scoped by org/task/dataset family/schema. Artifacts immutable, checksums verified; restrict loading to trusted registry-origin artifacts, never untrusted serialized model files. Promote/rollback under transaction, audit user and previous version, refresh cache by version ID.

## 6. Model task specification: supervised and forecasting
| Task / target | Candidate suite | Split, score and safeguards |
|---|---|---|
| sales_regression: net future 30-day customer spend (eligible active customers, matured labels) | mean/median, linear, polynomial, Ridge/Lasso/ElasticNet, SVR, trees/RF, XGB/LGBM/CatBoost | chronological cutoff; MAE primary, RMSE/R², cohort residuals; no future order totals |
| churn: no eligible purchase in next 60 days given prior 90-day activity | prevalence/logistic, KNN, NB, SVM, trees, RF, AdaBoost, GB, XGB, MLP | chronological windows, purge overlapping outcomes; PR-AUC, F1, Brier; tune threshold on validation and cost |
| demand: daily/weekly observed unit sales or verified demand by SKU-site | naive/seasonal naive, ETS, ARIMA/SARIMA/SARIMAX, Prophet, lag XGB; optional LSTM/GRU/TFT | rolling origins (e.g. 28-day horizon); WAPE/MASE, bias, interval coverage; no future actual lag features |
| clv: realized next-180-day spend or true contribution if costs exist | historical average, regression, BG/NBD + Gamma-Gamma where assumptions fit, survival model | mature outcomes; MAE + rank metric; distinguish spend from profit, right-censoring |
| supervised fraud: verified transaction label at label maturity | prevalence, logistic, class-weighted RF/boosted | time split; PR-AUC, precision@budget, recall, calibration; no post-event label-time inputs |
| anomaly: risk or demand abnormality score | robust Z/IQR, Isolation Forest, LOF, One-Class SVM, autoencoder optional | fit reference period; threshold on validation; injected anomaly benchmark only when clearly labeled |
### Temporal details and operational outputs
Compute shifted rolling features per SKU or customer; fill only from prior observations. Missing calendar dates are not automatically zero sales unless data coverage establishes that distinction. Backtest recursively or direct-horizon according to candidate and log method; exogenous forecasts only if genuinely available at prediction time. Check trend/seasonality, ADF/ACF/PACF as diagnostics, choose parameters on training folds. Provide quantile or calibrated residual intervals with empirical held-out coverage. If stockout data unavailable, describe as observed sales forecasting. CLV uses acquisition/recency/frequency and monetary history; Gamma-Gamma assumptions checked, survival may use Kaplan-Meier/Cox with proportional hazards diagnostics. Report censoring and label maturity.

## 7. Model task specification: unsupervised, NLP and CV
| Task | Required methods and alternatives | Evaluation and constraints |
|---|---|---|
| segment_customers | K-Means++, hierarchical, DBSCAN; GMM/HDBSCAN optional | silhouette, Davies-Bouldin, stability via resample/ARI, profile counts; reject collapse, noise handled separately |
| recommend | popularity, item-item or content, matrix factorization (SVD/ALS), weighted hybrid; optional neural CF | per-user temporal holdout, NDCG@K, Recall@K, coverage/diversity; candidate pool and negative sample documented, cold-start fallback |
| basket_rules | Apriori + FP-Growth; ECLAT optional | fixed support/count thresholds, confidence/lift/conviction, chronological stability; rule length cap and memory cap |
| sentiment | majority, TF-IDF logistic/NB, optional fine-tuned BERT | macro-F1, confusion, calibration; grouped temporal split; weak-label caveat, remove rating as input |
| review_topics | TF-IDF NMF or LDA, optional BERTopic | coherence/stability plus human sample review, topic counts; avoid PII leakage and arbitrary truth labels |
| image_category and retrieval | simple image baseline, pretrained MobileNet/ResNet or EfficientNet, embedding similarity; optional ViT | group near duplicates by SKU/checksum; macro-F1/top-K, retrieval Recall@K; licensed data, no network dependency in smoke |
### From-scratch algorithms
Implement NumPy linear regression using gradient descent (and test closed-form reference), logistic regression with stable sigmoid/log-loss, KNN with ties policy, K-Means with seeding and empty-cluster handling, Gaussian Naive Bayes with epsilon variance, decision-tree classifier with Gini/entropy and stopping, PCA via SVD, small MLP with backpropagation and stable activations. Provide fit/predict (transform where applicable), reproducible seeds, shape/type errors, synthetic numeric tests and comparisons against library implementations within chosen tolerances. Educational estimators are not automatically active champions.
### Mathematics and interpretability
Compare metric and optimization behavior: loss curves, learning rate, convergence, regularization, bias/variance and calibration. Provide algorithm-specific explanation: linear coefficients with preprocessing context, tree SHAP/permutation importance, model-agnostic sampled permutation/PDP; explain local explanations as attribution not causality. Compute distance metrics and SVD/latent embeddings for clustering/recommendation. Explain outputs only when the method supports them; background explanations may be computed asynchronously, capped in demo and cached by artifact/input hash.

## 8. Statistical, causal and decision engine contracts
| Service | Input and output |
|---|---|
| statistics.profile | snapshot, columns, filters → descriptive stats, missingness, distribution samples, correlation method, counts, warnings |
| statistics.test | hypothesis spec, groups, metric, alpha, plan → statistic, p-value, effect size, interval, assumptions, multiple-test adjustment |
| experiments.analyze | experiment assignment/events, plan, pre-specified metric → balance/SRM, group counts, effect, CI, power context, warnings |
| causal.estimate | treatment, outcome, pre-treatment covariates, causal spec → estimand (ATE/ATT), overlap, balance/SMD, estimate/CI, diagnostics and validity flag |
| decision.inventory | forecast distribution, lead time, stock, capacity, unit/holding/shortage cost, budget → feasible SKU quantities, costs, service/shortage risk, solver status |
| decision.price | elasticity scenario, baseline demand, costs, price bounds, scenario horizon → bounded candidate prices, sensitivity, predicted margin/revenue under assumptions |
| simulation.evaluate | seeded environment, action constraints, policy, episodes → reward/regret, baseline comparisons and uncertainty |
### Required methods and validation
Statistics adds t-test, Welch, Mann-Whitney, ANOVA, chi-square, proportion test, bootstrap confidence intervals, correction such as Holm or Benjamini-Hochberg with named family. Handle paired/repeated observations and distribution assumptions explicitly; sampling unit determines analysis. A/B assignment is stable and exposure analysis intention-to-treat by default. Test on seeded null and known-effect experiments; evaluate Type I error as a simulated property, not a real claim.
Causal first benchmark: generated confounding with known effect, propensity logistic, stabilized weights or matching, overlap/trimming policy, standardized differences and robust or clustered bootstrap interval. Difference-in-differences only if pre-trends/context supported; uplift advanced. If evidence inadequate, return invalid estimate with diagnostic explanation instead of result. No post-treatment covariates.
Implement inventory with greedy baseline and SciPy/OR-Tools LP/MILP where integer constraints needed; test exact small fixture by enumeration, feasibility and infeasibility paths. Document objective and units, rounding, slack variables and timeout. Price scenarios use sensitivity and bounds; no closed-loop live optimization. Simulated epsilon-greedy and LinUCB or simple Q-learning compare to random/fixed policies under resource/safety constraints.

## 9. Application metadata, APIs and job lifecycle
Postgres tables (UUID IDs, org_id scopes, created_at/updated_at, FK/unique constraints): organizations, users, memberships, sources, dataset_versions, quality_reports, feature_versions, jobs, job_events, runs, model_versions, model_aliases, evaluations, prediction_batches, prediction_records, exports, audit_events, experiment_specs, anomaly_reviews, drift_reports. Use indexes on org/task/status, snapshot and job created time; unique idempotency keys per org/operation.
| Endpoint under /api/v1 | Purpose |
|---|---|
| POST /datasets/import; GET /datasets; GET /datasets/{id}/quality | multipart or approved object ref; async import; list, eligibility and quality |
| POST /reports; GET /reports/{id} | async profiling/EDA/statistics report or cached view |
| POST /runs; GET /runs/{id}; GET /runs/{id}/evaluation | task RunSpec submission, provenance, metrics |
| GET /jobs/{id}; POST /jobs/{id}/cancel | status, progress, result links; cooperative cancel |
| GET /models; POST /models/{id}/promote; POST /models/{id}/rollback | compare, audit, champion governance; admin-only mutation |
| POST /predictions; GET /predictions/{id} | validated task request, persisted batch, async where needed |
| GET /recommendations/{customer_id}; GET /forecasts | authorized published ranking / forecasts with as-of and filters |
| POST /experiments; POST /causal/estimate | validated analysis jobs with eligibility and plan |
| POST /optimization/inventory; POST /optimization/price; POST /simulation | decision-support jobs, scenarios only |
| GET /drift; POST /anomalies/{id}/review; POST /exports | monitoring, append-only status feedback, controlled files |
All collection reads paginate with stable sorting, documented filters and caps. GET is read-only. OpenAPI versioned and generated types checked in CI. Error format: {code, message, details, request_id}; 400/422 invalid inputs, 401 unauthenticated, 403 forbidden, 404 inaccessible resource, 409 conflict, 429 rate limit, 503 readiness. Never expose stack traces. Job submissions return 202 with job_id/status_url; use Idempotency-Key, compare request hashes, reject conflicts with 409. Persist job/outbox state inside one transaction; dispatcher/reconciler handles enqueue failure. States queued → running → succeeded/failed/canceled (cancel_requested intermediate); claim atomically, retry transient failures with bounded backoff; terminal results immutable. Worker checks cancellation at safe boundaries, writes temp artifacts then atomic manifest, includes attempt and checkpoint. UI polls with backoff; optional SSE only if authorized and reliable. Use server-generated request IDs and bounded progress.

## 10. Security, monitoring, testing and deployment
### Security and privacy design
Use framework-standard auth integration or seeded local demo accounts with hashed passwords, short-lived session/JWT verified with configured issuer/audience in deployment, secure cookies/CSRF where cookies used, CORS allowlist, TLS and RBAC plus object-level organization checks. Do not hard-code demo secrets outside dev. Validate file extension/content/size and archive traversal, reject arbitrary filesystem paths and remote URLs; allow only approved connectors. Private artifact keys resolve under dedicated storage root. Protect CSV formula injection in exports, HTML text escaping and rate/resource limits. Redact identifiers and raw reviews from logs; retain and delete data according to configurable policy subject to artifact references. Append audit events for imports, approvals, rollback, exports, feedback and access changes. No public MLflow or database ports in deployment.
### Observability and retraining
Track API latency/errors, queue time, retries, job duration, memory, prediction coverage, model version, output distributions and artifact failures. Liveness checks process; readiness checks required dependencies without heavy queries. Define drift reference during model registration, compare recent feature distributions via PSI/KS or categorical divergence with sample-size thresholds, missingness and schema; target drift/performance only when matured ground truth exists. Alerts include reference/current windows, method, effect, counts, thresholds and explanation. Monitor data quality, calibration and bias when labels mature. Retraining creates candidate only; rollback safe pointer.
### Test and release evidence
- Unit: algorithms, feature time cutoffs, SQL metrics, malformed inputs, deterministic optimization, metric undefined cases, serialization round-trip.
- Integration: migrations on PostgreSQL, artifact checksum and path isolation, broker/worker, idempotency, cancellation, model registry transaction and version lookup.
- Contract: OpenAPI DTO snapshots and generated client compile; task interface and prediction payload validation; schema and data adapter contract tests.
- ML: leakage fixtures, chronological split and immature label exclusion; baseline and candidate identical rows; no test-set tuning; tolerance and seeded reproducibility.
- E2E: sign-in, seeded import, train baseline, result, candidate promotion with authorized role, forecast and export; missing-data and failure states.
- Security: cross-org access, unauthorized promotions, path traversal, oversized upload, formula injection, secret scan, dependency audit; fix critical issues before release.
CI runs lint/format check, type checking, tests and builds; optional heavy benchmark jobs separate. Use Docker non-root containers, environment configuration, readiness checks, backups and restore drill. Document cloud rollout/rollback without provisioning paid resources automatically. Publish actual test/benchmark logs, model cards, known limitations and data/license notes; do not claim unexecuted external/GPU tests.

## 11. Execution examples and configuration contract
These examples are normative field shapes, not observed outputs. IDs are illustrative, and actual timestamps/IDs come from the API. Use JSON Schema/Pydantic and generated OpenAPI types to enforce the contract. The API may add backward-compatible optional fields; breaking changes require a versioned migration and ADR.
### Example task configuration (configs/tasks/churn.demo.yaml)
```
task: churn
profile: demo
seed: 42
features: customer_behavior_v1
label: no_purchase_60d_v1
lookback_days: 90
horizon_days: 60
split:
  strategy: chronological_purged
  train_fraction: 0.60
  validation_fraction: 0.20
  purge_days: 60
candidates: [prior, logistic, random_forest]
selection:
  primary_metric: pr_auc
  direction: maximize
  min_improvement_absolute: 0.01
budget:
  max_trials: 8
  max_train_seconds: 120
  max_rows: 100000
```
Fractions apply to sorted eligible cutoffs before purge; actual split boundaries and sample counts are written to immutable SplitSpec. Reject too-short history rather than silently removing the purge. Full profiles may expand bounded grids and model candidates after CPU smoke is working.
### Example API job request and response
```
POST /api/v1/runs
Idempotency-Key: <client-generated UUID>
{"task":"churn","dataset_snapshot_id":"<UUID>",
 "feature_version":"customer_behavior_v1",
 "config_ref":"churn.demo","seed":42}
202 Accepted
{"job_id":"<UUID>","state":"queued",
 "status_url":"/api/v1/jobs/<UUID>"}
```
Job result metadata: {run_id, model_version_id, evaluation_id, artifact_manifest_id, status, warnings[]}. Status details include progress stage, attempt, queued_at, started_at, completed_at, retryable status and error code. Predictions expose entity/as-of/horizon, value/score, units, probability semantics, optional intervals, model version and snapshot. Approval payload includes expected current alias version for optimistic concurrency and reason. These examples must be covered by request/response contract tests.

## 12. System and entity relationship diagrams
![System architecture](diagrams/system.png)
Figure 1. Runtime architecture. The browser reaches only the API. Transactional metadata is authoritative for jobs, published results and champion pointers; workers perform heavy compute through domain modules. Private artifact storage and experiment tracking are not browser-facing.

### Canonical retail entity relationships
![Canonical retail entity relationships](diagrams/entities.png)
Figure 2. Simplified logical ERD. Every entity includes organization and dataset version scope. Optional FK relationships exist only when supported by the source; fact tables such as events, campaigns and fraud labels have task-specific relationships detailed in Section 3.
### Metadata relationships and execution boundaries
| Parent | Child relationship |
|---|---|
| organizations | 1 to many memberships, sources, datasets, jobs and audit events; enforce organization predicate on all reads and writes |
| sources | 1 to many dataset_versions; each version references manifest and quality report |
| dataset_versions | 1 to many feature_versions and runs; each run has immutable data/split hashes |
| jobs | 1 to many job_events/attempts; a job points to one typed operation result |
| runs | 1 to many evaluations and model_versions; manifest references persisted artifacts |
| model_versions | 1 to many prediction_batches; aliases reference a single compatible champion version |
| prediction_batches | 1 to many prediction_records; immutable output and lineage |
Transactional foreign keys and uniqueness constraints are required for metadata. Canonical Parquet constraints are verified by ingestion validation. Do not use a visualization as a substitute for database constraints or task eligibility.
