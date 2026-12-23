# RetailIQ — Codex Implementation Runbook
**Volume 3 of 3 — Phase-by-phase coding plan — Version 1.0**

## 1. How to instruct Codex
Place the three Markdown specifications in the repository under docs/specs/ and the provided AGENTS.md at the root. The Word documents are the human-readable versions of the same specification. Start in a new repository; if building into an existing repository, inspect its instructions and code first and reconcile conflicts without overwriting unrelated work.
### Master instruction
"Build RetailIQ using docs/specs/01_PRODUCT_REQUIREMENTS.md, 02_TECHNICAL_ARCHITECTURE.md, and 03_CODEX_IMPLEMENTATION_PLAN.md as the source of truth. Implement the current phase only. Inspect existing code; extend working interfaces instead of creating duplicates. Create a short plan, then implement production-quality, typed, modular code with migrations, tests and docs. Run the phase acceptance commands and report exact results and limitations. Update docs/phases/phase-NN.md and repository status. Do not move to the next phase until I approve the checkpoint. Never fabricate metrics, dataset availability or completed tests."
### Engineering rules for every phase
- Deliver real implementation, not placeholder routes, fake dashboards, random model outputs, TODO-only functions, giant notebooks or hard-coded business results. A disabled capability is acceptable only with an explicit eligibility reason and test.
- Keep models, data access, API, UI and deployment separated. Follow repository interfaces and existing conventions; write ADRs for deviations. Use small, typed public functions and dataclasses/Pydantic contracts; document non-obvious math and edge cases.
- After downloading locked dependencies and local container images at bootstrap, no network downloads, credentials, paid cloud deployments or real customer records are needed for core smoke. Add explicit optional adapters and extras. Lock dependencies and track versions, licenses and seeds. Never silently downgrade or substitute metrics.
- For each phase: inspect → design file/interface changes → implement vertical slice → add unit/integration/negative tests → run checks → update README, ADRs and phase evidence. Keep Git diff focused; don't touch main or commit/push unless authorized by user.
- Acceptance commands are repository contracts. Create Makefile targets as defined below in Phase 0 and extend their implementation in the appropriate phase. Run commands and report exit codes; do not falsely mark unavailable tooling as a pass.
### Definition of done per checkpoint
Code opens and runs; interfaces typed; new migrations apply and rollback when safe; critical tests pass; stale manifests invalidated; no new secrets; public docs updated; actual outputs captured. Record implemented FR/NFR IDs, files changed, exact commands, exit codes, test counts, metrics with dataset/split, risks, and prerequisites for next phase. If a gate fails, fix it or stop with a clear blocker.

## 2. Phase 00 — Repository foundation and CI
**Goal:** Make a reproducible, offline CPU development environment and executable skeleton. Prerequisite: empty/new repository or approved integration plan.
### Implementation tasks
- Create layout from Volume 2 section 2. Add pyproject, lockfile, dependency extras, frontend package lock, Makefile, .env.example, .gitignore, formatting and type tooling. Pin OS/runtime base, resolve dependencies compatible with Python target and document choice.
- Add domain IDs, enums, typed errors, settings, storage/repository ports and TaskRunner protocol. Define minimal app factory, structured logging, request IDs and health/live/readiness endpoints; actual dependencies checked for readiness.
- Create Compose for API, worker, DB, Redis, tracking and UI with named volumes, health checks, internal network and dev-only bootstrap. Add initial Alembic migration (organization/users/memberships), deterministic seeded identities; test DB migration.
- Establish GitHub Actions for lint, type, unit, integration services and web build. Introduce tests/fixtures; no external data downloads. Add docs/adr/0001-architecture.md with modular monolith rationale.
### Required command contracts
| Make target | Behavior |
|---|---|
| make bootstrap | Install locked core dependencies, frontend dependencies and verify toolchain; explain prerequisites |
| make lint; make typecheck | Backend lint/format check and type check; frontend lint/type when app exists |
| make test; make test-integration | Fast offline unit tests; DB/worker integration suite with fixture setup |
| make up; make down | Start or stop dev stack without destructive volume deletion |
| make migrate; make seed | Apply migrations; idempotent demo setup |
| make smoke; make demo | Smoke check service health/seed; end-to-end demo workflow extended in later phases |
| make benchmark; make verify | Optional bounded ML benchmark; combined lint/type/test/build/release checks |
### Acceptance gate
Fresh checkout builds; health endpoints behave correctly when DB is absent; worker can execute a real minimal task; API returns typed errors with request_id; no secrets in tracked files; lint/type/tests pass. A generated OpenAPI schema exists. Record environment versions and measured start-up time.
**Codex phase instruction:** "Execute Phase 00 only. Implement and test the foundation and Makefile contracts. Do not build predictive models or decorative dashboard pages. Stop after reporting gate evidence."

## 3. Phase 01 — Dataset ingestion, canonical storage and eligibility
**Goal:** Convert multiple dataset inputs into versioned, validated, isolated snapshots. Depends on Phase 00. Covers FR-01–03, NFR-01/04/05.
### Build tasks and files
- packages/retailiq/data/: SourceAdapter, DatasetManifest, registry, canonical schemas, parquet writer, local ObjectStore. Create retail_demo generator with explicit seed and parameters for customers, products, order lines, payments, reviews, events, inventory, experiments and injected labeled anomalies. Default demo history spans approximately 36 months with configurable scale and label maturity so temporal tasks have adequate cutoffs; tiny unit fixtures may be shorter. Keep a documented truth mechanism for statistical tests.
- Implement Olist adapter that reads supplied files, checks columns and source relationships, maps canonical IDs/status/date/currency. Provide independent adapter registry for M5, Online Retail, Instacart, IEEE fraud, reviews and images; fully implement each adapter as its matching task arrives, never mark unsupported adapters complete.
- Create import service with content hash, chunked bounded parsing, staging/quarantine, referential integrity checks, atomic manifest, eligibility flags and row count report. Define omitted data vs genuine zero. Store data and artifacts outside source control.
- Add migrations for source/dataset/quality/job/job-event/outbox/audit tables; enqueue/reconcile/retry and idempotency. Add import and quality API endpoints and CLI. Validate file size/type, org access and known paths. No arbitrary network fetch.
### Acceptance tests
- Same seed produces identical logical data/checksum under documented serialization; changed seed changes data.
- Repeated same source/config returns same snapshot or explicit compatible version; invalid FK, duplicate keys, bad timestamps and malformed inputs quarantined/blocked.
- Olist tiny fixture yields expected normalized totals and joins; unprovided events/inventory/fraud flags false.
- Cross-namespace customer IDs never join; org isolation enforced in DB and service. A failed import cannot expose a partial published snapshot.
- Job idempotency under duplicate submit, crash/retry and enqueue failure; state only transitions legally.
### Deliverables
Sample schema dictionary, data source/eligibility matrix, fixture generator, CLI commands, dataset manifest, report of real vs synthetic lineage and migrations. Extend make seed and smoke to run an import and assert row counts.
**Codex phase instruction:** "Execute Phase 01. Build actual validation/import/snapshot functionality and job lifecycle. Use only deterministic fixtures in CI. Do not silently synthesize missing Olist fields as real observations."

## 4. Phase 02 — Data science, statistics and feature platform
**Goal:** Reusable descriptive analytics, inferential primitives and leakage-safe features. Depends on Phase 01. Covers FR-04–07 and foundational FR-19.
### Implementation tasks
- analytics/metrics.py and sql/: revenue, distinct order count, AOV, cohorts, RFM, optional funnel and product trends. Reconcile on fixtures against independent SQL reference. Define currency and status semantics. API/report service persists analytics output and filter metadata.
- analytics/profile.py: null, duplicates, data types, distribution/numeric stats, outliers, correlation, category counts; appropriate plots as standardized JSON or artifact. Bound sample size and report counts. Add EDA notebook importing library code.
- analytics/statistics.py: probability/distribution diagnostics, confidence intervals, bootstrap and seeded sampling, t-test/Welch, nonparametric alternatives, proportions, chi-square, ANOVA, adjustments, effect sizes and assumptions. Unit-specific analysis; handle undefined cases.
- features/: FeatureDefinition/version, point-in-time joins, lag/rolling, RFM and behavioral features, feature store-like offline Parquet materialization, input schema checks, sklearn pipelines. Add selectors/encoders/scalers/transformers and PCA/LDA fit policy. Document leakage prevention, target encoding and class imbalance fold-only handling.
- evaluation/splits.py: chronological, rolling-origin, grouped/stratified and purged split specs, fingerprint assignments; maturity windows. Create tests with intentionally future-dated features, duplicated entities and overlapping outcomes.
### Acceptance tests and outputs
Synthetic fixtures return exact aggregate metrics and cohort denominators. Empty data and single observations produce defined warnings, not invalid p-values. Known null/alternative tests behave within predeclared simulation tolerance; use independent reference checks. Every feature cutoff and fit scope verified by deliberately leaky data. Split assignments deterministic and disjoint where needed; temporal labels mature and folds purge overlap. Report snapshot version and supported/unsupported reports.
Run make lint, typecheck, test and integration; extend smoke to create a feature set and EDA report. Document math definitions, configurable assumptions and feature registry. No frontend required beyond early status/health.
**Codex phase instruction:** "Execute Phase 02 with package-based code, not notebook-only scripts. Demonstrate accurate SQL totals and point-in-time safety before training any model."

## 5. Phase 03 — Shared ML framework and supervised learning
**Goal:** Train, evaluate and serve actual regression and classification models through a consistent lifecycle. Depends on Phase 02. Covers FR-08/09/13.
### Implementation tasks
- Build RunSpec, adapter protocol, TaskRunner, registries, artifact checksums, evaluation reports, model cards and MLflow integration. Add Postgres model/run/evaluation/version/alias migrations. Implement trusted loading, atomic promotion/rollback, org scoping and audit; persist candidate state and baseline.
- Implement from_scratch linear/logistic regression, KNN, Gaussian NB, small decision tree, PCA, K-Means and MLP modules in increments across Phases 03–05; parity tests on deterministic data. Start this phase with linear/logistic, KNN, NB and tree; stable loss and gradient, fit/predict, shape checks.
- Implement sales_regression 30-day spend target and churn 60-day target, feature windows and mature labels. Build baseline + regularized linear, trees, random forest and boosting (optional extras). Add SVM, KNN and NB classification candidates. Use config-defined grids/Optuna bounded budgets and cross-validation; log hyperparameters.
- Train and compare candidates with fixed splits, baseline, metrics and guardrails. Include threshold selection and calibration on validation. Add residual, confusion matrix, PR/ROC, calibration plots, SHAP/permutation diagnostics and model card. Store prediction batch and version.
- Add /runs, /models, /predictions endpoints, job tasks, result serialization and trusted predict dispatch; avoid blocking HTTP. Return typed eligibility failures.
### Acceptance tests
- Baseline and candidate score same validation/test IDs. Labels and preprocessing not fit on future/test data. Tiny datasets and single class fail gracefully.
- From-scratch estimator learns simple known patterns; numeric gradient check logistic/linear; compare predictions or loss with references at stated tolerances.
- Training run persists config, code/data/feature/split fingerprint, evaluation and loadable artifact; loaded predictions match. Invalid checksum, incompatible schema and unauthorized promotion rejected.
- Demo requested churn and spend produce real predictions with model version; candidate may lose, and champion remains baseline. Record held-out test metrics without target-performance guarantee.
Run make test, integration, benchmark for supervised tasks, smoke. Update notebook examples, model cards and API docs.
**Codex instruction:** "Execute Phase 03. Focus on real reusable training/evaluation registry and two working supervised tasks. Do not claim unrun heavyweight candidates."

## 6. Phase 04 — Segmentation, anomaly detection and fraud
**Goal:** Add unsupervised and risk capabilities without misrepresenting anomaly scores as fraud labels. Depends on Phase 03. Covers FR-12/14.
### Implementation tasks
- models/segmentation/: fit RFM and behavioral features on snapshot; compare K-Means++, hierarchical, DBSCAN and optional GMM/HDBSCAN. Include algorithm-specific constraints and handling noise label; compute internal metrics, bootstrap stability/ARI, profile sizes and business stats. Build PCA projection; optional UMAP/t-SNE visualization with seed/sample cap. Complete NumPy PCA and K-Means parity/stability tests.
- models/anomaly/: robust Z-score/IQR, Isolation Forest, LOF with novelty mode where required, One-Class SVM; reference-window fitting, percentile/validation thresholds, score orientation normalized and reason metadata. Add synthetic injected anomalies with truth separated.
- models/fraud/: implement independent fraud benchmark adapter, time/label maturity split, prevalence, logistic and class-weighted RF/boosted candidates, PR-AUC, precision@review-budget, threshold-specific evaluation. Record label delays and unknowns. Fraud benchmark results separate from retail_demo and Olist.
- Add review status/feedback table (append-only: record ID, analyst, disposition, timestamp, comment sanitized/bounded). Feedback is not automatically a verified label. Include audit and aggregate risk report. Register segmentation and anomaly models using shared typed outputs, explicit non-probability scores.
### Acceptance tests
Segmentation test detects separated synthetic groups within permutation-invariant tolerance, rejects degenerate clusters, handles noise and reports all counts. Projection output dimensions correct, preprocessing fit training only for reusable mapping. Anomaly test detects injected unusual points at documented review budget; no claim of real fraud. Supervised fraud disabled without verified matured labels; correct PR-AUC for fixtures. Score direction and tie handling deterministic. API returns real cluster membership and anomaly output, authorized review persists.
Run make test, integration and benchmark for segmentation/risk. Document independent dataset and all metrics.
**Codex instruction:** "Execute Phase 04. Implement unsupervised segmentation, anomaly ranking and labeled fraud independently. Ensure every score has a clear interpretation and unavailable fraud accuracy is never invented."

## 7. Phase 05 — Demand forecasting and lifetime value
**Goal:** Add real temporal forecasting and probabilistic customer value. Depends on Phase 03 and uses Phase 02 temporal features. Covers FR-10/11.
### Implementation tasks
- Add M5 adapter for documented supplied schema with hierarchy/calendar; derive daily SKU series from core orders and warehouse only where supported. Explicit missing calendar and stockout flags. Define horizon, frequency, cutoff and eligible exogenous variables. Implement naive and seasonal-naive, ETS, SARIMA/SARIMAX, lag-based boosted regression. Prophet optional. Bound candidate count and training time; optional LSTM/GRU/TFT in deep profile.
- Forecast runner: chronological and rolling-origin evaluation, direct/recursive methods, no actual future lag; log ADF/trend/seasonality, ACF/PACF diagnostics. Metrics MAE/WAPE/MASE/bias and quantile or calibrated residual intervals. Include hierarchical aggregation and reconciliation diagnostics. Persist per-SKU horizon outputs and interval coverage with model version.
- CLV runner: future spend 180-day matured target, baseline and regression; BG/NBD + Gamma-Gamma candidate with applicability checks, survival/Kaplan-Meier or Cox for censored time-to-next-purchase. If contribution cost unknown, name result spend, not profit. Test censoring and positive/repeat-purchase assumptions.
- Complete scratch MLP with forward/backprop, stable activation, loss, gradient finite differences, training loss reduction on simple data. Integrate optional neural experiments with versioned training configuration and CPU tiny fixture; keep baseline as default.
### Acceptance tests
Forecast fixtures demonstrate recursive horizon logic, gaps handling, actuals never accessed after cutoff, intervals ordered and empirical coverage reported, zero-denominator metrics null. MASE reference denominator computed from training seasonal naive errors. Forecast API response includes timestamps, quantile bounds, snapshot and stockout caveat. CLV immature rows excluded; benchmark compares matured outcomes and rank, exposes censoring. Run models with fixed seeds; resource cap prevents runaway training.
Run make test, integration, benchmark for forecasts/CLV and smoke. Record rolling backtest periods and measured runtime.
**Codex instruction:** "Execute Phase 05. Build time-series benchmarks and CLV with explicit horizons and target semantics; don't optimize using the final holdout."

## 8. Phase 06 — Recommendation, association rules and retrieval
**Goal:** Generate useful product rankings and market basket associations. Depends on Phase 03. Covers FR-15/16.
### Implementation tasks
- Implement Instacart and Online Retail adapters for supplied benchmark files independently. Build sparse user-item interactions from eligible historical events; distinguish explicit vs implicit feedback. Use customer/product namespaces and timestamps.
- models/recommendation/: popularity baseline, item-item cosine, content similarity from product metadata with TF-IDF/encoding, collaborative matrix factorization ALS/SVD, normalized weighted hybrid (optional neural CF). Support unseen users/items and sparse history, ranking reason, availability filtering, exclusions and deterministic ties. Store candidate set, rank config, item/user mapping and version.
- Split by chronological per-user holdout; use only train interactions to fit popularity and matrices, validate weights and K, held-out comparison on identical candidates. Report Precision@K/Recall@K/NDCG@K/MAP@K, catalog coverage, diversity and cold-start segments. Document full-catalog vs sampled evaluation, random seed and sampler; never present ranks as probabilities.
- models/basket/: build unique product sets per eligible order, Apriori and FP-Growth, ECLAT optional, support/confidence/lift/conviction, minimum count and max length, bounded candidates. Rules persist counts and time range. Compare temporal rule stability; avoid causal interpretation.
- Add recommendation and rule result API/filters; cached repeated requests use snapshot and artifact version. Optional item similarity retrieval endpoint uses authorized data only.
### Acceptance tests
Hand-computable sparse matrix verifies similarity/ranking; cold start produces real popularity fallback; out-of-stock or excluded items never returned; dedup and stable tie behavior. Known synthetic baskets yield exact support/confidence/lift and FP-Growth agrees with Apriori for eligible itemsets. Holdout interaction not included in fitting; malformed benchmark adapter errors documented. Model registry and prediction contracts persist versions. Record actual demo ranking metrics; no fake personalization from missing data.
Run make test, integration, benchmark and smoke. Add example queries and limitations.
**Codex instruction:** "Execute Phase 06. Build working recommendation and basket modules with transparent evaluation and strict source isolation. Ensure candidate ranking scores are not displayed as calibrated probabilities."

## 9. Phase 07 — NLP and computer vision
**Goal:** Include unstructured-data methods with offline deterministic smoke and optional real benchmarks. Depends on Phase 03. Covers FR-17/18.
### Implementation tasks
- NLP adapter for authorized review files. Normalize text, tokenize, mask sensitive strings for logs, document language/empty text and label mapping. Baselines majority, bag-of-words/TF-IDF logistic or NB; optional Word2Vec/SentenceTransformer representation and BERT fine-tuning under deep extra. Review-derived ratings are weak labels; remove rating inputs. Evaluate macro-F1, confusion, calibration and duplicate/group leakage.
- Topic discovery NMF or LDA, optional BERTopic; report top words, document counts, coherence/stability and sampled inspection. Add sentiment/topic result summaries and safe, authorized text handling. Avoid assuming themes represent causal complaints.
- Image adapter verifies file type, dimension bounds, hashes, license and optional product mapping. CPU smoke uses synthetic tiny image fixtures explicitly labeled; real benchmark requires valid labeled data. Train simple baseline and optional pretrained ResNet/MobileNet/EfficientNet; optional ViT. Augmentation only train, group repeated SKU/near-duplicates, deterministic preprocessing. Save encoder, mapping and embeddings; cosine retrieval and Recall@K; macro-F1/top-K for classification.
- Deep adapters share manifest, evaluation and config; no compulsory network/CUDA. Weights must be explicitly provided or intentionally downloaded by user command; record checksum/license. Validate compatibility, handle missing optional dependency/model file with explicit status.
### Acceptance tests
TF-IDF classifier and topic model run end-to-end on a seeded tiny fixture and expose verified output; duplicate leakage test passes; logs avoid raw text. Images that violate type/size or traversal blocked; grouped split prevents same SKU leakage; retrieval ranking tested with known embedded vectors. Tiny training smoke exercises real tensor operations if dependency present, not mock predictions. Full transformer/vision evidence may be deferred only with explicit skip reason and commands, never claim real metrics from synthetic fixtures.
Run make test, integration and benchmark for enabled tasks; report optional deep/GPU test status. Include model cards with intended language/category limitations.
**Codex instruction:** "Execute Phase 07. Deliver actual lightweight NLP and image pipeline, clean optional deep profile, and clear evidence for what has or has not been trained."

## 10. Phase 08 — Experimentation and causal inference
**Goal:** Make statistical claims traceable to justified evidence. Depends on Phase 02. Covers FR-19/20.
### Implementation tasks
- experiment plan schema: experiment ID, hypothesis, unit, assignment ratio, start/end, outcome window, primary metric, alpha, minimum detectable effect, power, adjustment family, analysis method and exclusion rule. Persist plan before evaluation; stable deterministic random assignment in demo (hash/seed), exposure and outcome records.
- Implement proportion/continuous sample-size calculation using documented assumptions, SRM chi-square, balance and A/A diagnostics, intent-to-treat group summary, confidence interval/effect/p-value using appropriate test and bootstrap. Correct multiple comparisons and warn about repeated looks, missing outcome, small N and clustered data. Include notebook/report with known-effect and null scenarios.
- Causal spec: treatment, outcome, covariates chosen before treatment, time anchor, estimand, causal graph/assumptions, support limits and estimator. Implement propensity logistic plus matching/weighted outcome with overlap, trimming, SMD, robust/seeded bootstrap and sensitivity caveat. Optional difference-in-differences with pre-trend plots and event windows; optional uplift with proper evaluation.
- Eligibility requires treatment assignment/evidence and outcome timing. On Olist with no intervention evidence, disable experiment/causal analysis rather than fabricate treatments. Demo synthetic assignments visibly labeled. Register report metadata, not necessarily prediction champion.
### Acceptance tests
Known-effect randomized fixture estimates true effect within declared tolerance at adequate N; null fixture produces reproducible diagnostic. Simulate multiple runs to validate power/false-positive behavior within Monte Carlo uncertainty, not forced significance. SRM flagged on deliberately skewed assignment. Propensity benchmark shows diagnostics and recovery on generated confounding; no overlap/constant treatment/missing confounders returns invalid result. Prevent post-treatment covariate inclusion by schema/cutoff; tests for difference-in-differences eligibility. API/report distinguishes observational, randomized and synthetic evidence.
Run make test, integration and statistics benchmark. Record method assumptions, sample counts and interval interpretation.
**Codex instruction:** "Execute Phase 08. Build evidence-driven experimental design and causal estimation. Invalid assumptions must surface an explicit diagnostic, never a confident numerical conclusion."

## 11. Phase 09 — Optimization and policy simulation
**Goal:** Convert predictions into constrained and reviewable scenarios. Depends on Phase 05 and optional Phase 08. Covers FR-21–23.
### Implementation tasks
- Define InventoryScenario: SKU-site, forecast version, horizon, mean/quantiles, available inventory, inbound, lead time, holding and shortage costs, unit cost, order pack/MOQ, budget, capacity, target service. Derive safety-stock or quantile reorder baseline. Solve LP/MILP with SciPy/OR-Tools; explicit units and integer constraints, solver status, timeout, objective, slack policy. Compare naive policy and sensitivity over demand/lead-time scenarios.
- Define PricingScenario: baseline item price/volume, elasticity estimate or user-supplied assumption, costs, lower/upper price, demand bounds and capacity. Grid search or constrained optimization to maximize simulated contribution/revenue under assumptions. Show sensitivity, confidence caveats and no recommendation when required costs or identification missing. Do not change real price.
- Build seeded simulation environment: state/context, action set, demand/reward process, constraints, episode length; random/fixed baselines, epsilon-greedy and LinUCB or Q-learning advanced. Hold out simulator configurations. Evaluate cumulative reward/regret, constraint violations and variability; document synthetic status and assumptions.
- Add asynchronous scenario endpoints and persisted recommendations/results with data/model lineage, solver version and manual export flag. UI will show proposed quantities/prices only, nothing executes in external systems.
### Acceptance tests
Exact small optimization fixture checked by brute force; infeasible budget/capacity returns solver status, no hidden relaxation; quantities respect pack, nonnegative, budget and warehouse limits. Price scenario refuses invalid cost/bounds and labels correlation-derived estimates as scenario assumptions. Simulation reproducible by seed and no out-of-bounds actions; compare policies with actual measured results even when baseline wins.
Run make test, integration, decision benchmark and smoke. Include examples of feasible/infeasible output and non-actuation controls.
**Codex instruction:** "Execute Phase 09. Implement constrained optimization and offline simulation with mathematical validation and clear non-actuation boundaries; never automate live purchases or pricing."

## 12. Phase 10 — Complete API and product dashboard
**Goal:** Integrate working modules through a polished, accessible application. Depends on Phases 01–09 for enabled features. Covers all UI-facing FRs and NFR-06.
### Implementation tasks
- Finish OpenAPI endpoints and schemas from Volume 2; generate TypeScript client or verify schemas via contract tests. Centralize authorization, org resource filters, pagination/caps, error DTO, request ID, idempotency and status. Add audited exports, role restrictions, CSV injection handling and bounded queries.
- Build Next.js pages and shared layout/navigation with role-aware menus, responsive cards and filterable accessible charts/tables. Use real API data only. Core pages: Overview, Data Hub/Quality, customer risk and segments, sales and forecasts, recommendation/baskets, anomaly/fraud, product intelligence, experiments/causal, optimization, models, operations.
- Design shared status components: loading, empty, unavailable with requirement reason, error with retry/request ID, stale datasets, job progress, baseline vs candidate and model applicability. Display actual units, filters, data as-of, version, synthetic badge, uncertainty and links to methods. Limit table rows and lazy-load expensive reports.
- Implement training/import/analysis forms that submit async jobs, poll with bounded backoff and honor cancel. Admin promotion dialog confirms artifact and validation, audit, old/new pointer; no confirmation bypass. Ensure keyboard navigation, focused dialogs and chart summaries.
- Build end-to-end Playwright or equivalent tests with seed/login, import, quality, train, compare, authorized promote, prediction/forecast, filter/export. Exercise failure, no data, unavailable features, session expiry and read-only viewer.
### Acceptance
No mock numbers on live views; chart totals agree with API on fixtures. Every navigation route is functional or explicitly unavailable because dataset capability/role is absent, not a broken page. Type generation current, frontend build passes, accessibility smoke and network error handling. Cross-org read/write attempted from UI/API fails; admin only promotion. Job status survives refresh. 
Run make test, integration, web build, make smoke, and browser E2E with real seeded data. Document local URLs, user roles, sample workflow and actual screenshots if supported.
**Codex instruction:** "Execute Phase 10. Integrate the real backend, not a static mock UI. Focus on evidence, usability, accessibility and consistent model/data provenance."

## 13. Phase 11 — MLOps, reliability and security
**Goal:** Harden release architecture, monitor real workload and preserve controlled model lifecycle. Depends on Phases 00–10. Covers NFR-01–09.
### Implementation tasks
- Add scheduler task for input quality, drift and matured outcomes. Persist training reference distribution; compute PSI/KS/categorical divergence with support and baseline windows; threshold config. Record missingness, schema, performance/calibration when labels mature. Drift alert creates review/candidate request, not automatic promotion.
- Instrument API/worker logs and Prometheus metrics, optional Grafana dashboard; include request/trace/job IDs, no raw PII. Health/readiness, queue lag, retries, timeouts, resource limits. Implement safe artifact retention and cleanup of abandoned temp writes with reference checks.
- Strengthen authentication/authorization, secrets handling, upload validation, CSRF if cookie auth, CORS, session expiry, non-root images, internal services and private artifacts. Test cross-organization enumeration and object storage path attacks. Add dependency/security scan and threat model.
- Finalize CI workflows, schema compatibility, immutable artifact/data checksums, golden feature tests, scenario runbook, rollback/backup/restore. Add Docker resource settings and optional cloud deployment templates/documentation; no provisioning. Build container reproducibly and exercise recovery under induced worker crash or broker outage.
- Run measured CPU demo benchmark with configured data sizes, hardware, repetitions, p50/p95, peak memory and queue time; compare NFR targets honestly. Profile and optimize bottlenecks (indices, preaggregation, vectorization, caching) without changing definitions. Document cost and scaling trade-offs.
### Acceptance
Drift fixture triggers expected alert; low-count/absent labels do not invent performance. Retraining candidate does not silently promote. Rollback and backup restore verified in isolated environment. Worker failure recovers without duplicate outputs. Secret scan and critical isolation tests pass. CI report includes actually executed and explicitly skipped tests. Resource targets measured; if unmet, record findings and improvement plan.
Run make verify, integration with real services, E2E, security tests, benchmark. Publish ops runbook, retention and incident checklist.
**Codex instruction:** "Execute Phase 11. Harden and measure the system. Do not provision external resources, upload private data or claim production readiness without corresponding test evidence."

## 14. Phase 12 — Final release and portfolio handoff
**Goal:** Deliver a reproducible, reviewable advanced codebase with a truthful evidence package. Depends on all prior gates or explicit waiver.
### Final workflow
- Clean checkout, lockfile bootstrap, configure .env from example, compose up, migrate, seed and run demo. No manual source changes, external credentials or unrecorded data needed for core. Verify README has exact commands, compatible platform requirements and cleanup that does not delete user data without explicit request.
- Execute demo: import sample; view EDA and quality; materialize point-in-time feature set; train/compare supervisor; review segmentation/anomalies; forecast and CLV; recommend/basket rules; show NLP/CV eligibility/real smoke; run statistical experiment/causal synthetic benchmark; solve inventory and pricing simulation; compare candidate, promote and rollback; view drift. Record measured outputs from actual runs only.
- Finalize model cards, data cards and ADRs, ERD/system/dataflow diagrams and API reference, task-to-requirement coverage matrix. Include math notebooks with reproducible imports, loss curves and from-scratch/reference parity. Publish CPU/optional benchmark results and known missing real datasets/weights; mark optional tasks not executed instead of implying complete.
- Assemble final Git repository and optional release ZIP excluding secrets, venvs, node_modules, large data, logs with identifiers, local DB volumes and unlicensed models. Include config, fixture generator, tests, docs, CI, lockfiles and sample reports with lineage.
### Release gate
| Gate | Evidence required |
|---|---|
| Functional | FR-01–23 mapped to test/result or documented data-dependent limitation |
| Reproducible | Fresh offline smoke, deterministic fixture, pinned lock, manifests |
| Model quality | Baselines, proper splits, metrics and uncertainty; candidate not forced |
| Security | RBAC, isolation, upload/export tests and no secrets |
| Reliability | Idempotency, recovery, drift, promotion/rollback and health |
| Usability | Real dashboard, clear empty/error/unsupported states and accessibility |
| Review | All checks executed or explicitly waived by owner; phase changelogs complete |
### Start-to-finish command
After each checkpoint, ask Codex: "Read the existing repository, phase evidence and all three specs. Implement the next numbered phase only. Preserve completed interfaces and tests, run all applicable acceptance checks, update docs/phases, and stop for my approval." Treat the phases as dependency-ordered engineering gates, not deadlines.
