# RetailIQ — Product Requirements Document
**Volume 1 of 3 — Product specification — Version 1.0**
Prepared for Prince Koladiya and the Codex implementation workflow

## 1. Product mandate and release strategy
RetailIQ is a portfolio-grade, end-to-end retail intelligence platform. It turns retail transactions, customer activity, inventory and product data into reproducible analysis, predictions and decision support. Build a coherent platform, not a collection of unrelated notebooks. Every enabled model has a defensible target, a baseline, repeatable evaluation, persisted artifacts, and an accessible result.
### Product goals
- Demonstrate core data science: collection, SQL, cleaning, exploration, features, probability, inference, experiments, visualization and responsible interpretation.
- Demonstrate classical ML: regression, classification, clustering, anomaly detection, recommendation, associations, forecasting, model selection and explanations.
- Extend into NLP, computer vision, probabilistic lifetime value, causal inference, inventory optimization and simulated policy learning.
- Demonstrate production engineering: versioned data and models, reliable APIs, background jobs, monitoring, reproducibility, security and tests.
### What is not in scope
RetailIQ is not a payment processor, shopping storefront, inventory execution system, autonomous pricing tool or a real fraud adjudication service. It must not send real marketing campaigns or affect live prices. It is not a substitute for validated business decisions. Recommendations are advisory; an operator must approve any export. Do not misrepresent generated data as real customer evidence.
### Releases and priorities
| Release | Scope | Definition of value |
|---|---|---|
| R1, essential | Foundation, data, EDA, classical ML, time series, recommendations, fraud/anomaly, baskets, CLV | Complete demo using reproducible datasets and explainable outputs |
| R2, advanced | NLP, CV, experiments, causal inference, optimization and simulation | Additional validated decisions and benchmark reports |
| R3, engineering | Full API/UI, background execution, monitoring, deployment, test evidence | Repeatable install, safe model lifecycle and auditable user experience |
A phase may deliver a vertical slice early. Do not defer leakage checks, tests, security or reproducibility until R3. The phase plan in Volume 3 is normative.
### Product success definition
A reviewer can start the demo on a laptop using licensed sample or synthetic input, inspect data quality, train eligible modules, compare baselines, view predictions with uncertainty and limitations, reproduce results from version metadata, and run automated checks without external API credentials.

## 2. Users, journeys and product roles
### Personas and authorization
| Role | Responsibilities and allowed actions |
|---|---|
| Viewer | Browse published KPIs, aggregate reports, approved predictions and explanations; no training, raw PII or approval rights |
| Analyst | Import authorized data, inspect data quality, create report filters, run eligible model jobs and exports; cannot promote or alter access |
| ML engineer | Manage experiment configs, compare models, register candidates, inspect drift and retrain on authorized data |
| Administrator | Manage access, source configuration, model promotion/rollback and retention; all privileged actions audited |
The demonstration may start with seeded local identities. Production profile requires authenticated sessions and least privilege. Use one demo organization, with organization-scoped data and authorization boundaries from the start. Multi-tenant commercial SaaS is out of scope.
### Key user journeys and expected outcomes
- **First run.** Analyst opens the Data Hub, selects a bundled deterministic synthetic scenario, validates it, and sees quality summary, lineage and available modules. Unsupported tasks show a specific unmet requirement rather than a fake chart.
- **Customer retention.** Analyst filters a cohort, views churn probabilities, checks threshold trade-offs, opens an explanation, and exports an aggregate or authorized list. Display observation time, horizon, model version, actual validation metrics and uncertainty caveat.
- **Inventory planning.** Planner views SKU-level forecasts with intervals, compares lead-time scenarios, then runs a constrained replenishment optimizer. It shows constraints, recommendations and infeasibility reasons; no purchase order is submitted.
- **Model governance.** Engineer launches a model run, reviews data snapshot and split, checks baseline comparison, metrics and fairness diagnostics, registers candidate, requests promotion, then verifies the active version. Admin may roll back.
- **Review and campaign insight.** Analyst sees sentiment themes, randomized experiment results or observational causal estimates. The UI distinguishes association, prediction and causal evidence, with assumptions and coverage.
### Navigation and information architecture
Start with persistent navigation: Overview, Data Hub, Customer Intelligence, Sales & Forecasting, Recommendations & Baskets, Risk & Anomalies, Product Intelligence, Experiments, Optimization, Models, System. Show a permissions-appropriate navigation menu. Each module has consistent Dataset / Filters / Results / Method / Run history panels, a data-freshness label and status messages. Use visible units, readable axes, keyboard access and tables for detailed evidence.

## 3. Data hub and descriptive analytics requirements
| ID | Required behavior | User acceptance |
|---|---|---|
| FR-01 | Register sources, data dictionaries, checksums, license and provenance, timestamp and namespace. | Source list shows versions and explicit real/synthetic status. |
| FR-02 | Import CSV/Parquet, normalize records, preserve immutable raw objects and write standardized tables. | Reimport same checksum is idempotent; bad records produce quarantine report. |
| FR-03 | Validate required fields, key uniqueness, joins, ranges, timestamp order and null rates. | Failed critical rule blocks training; noncritical warnings visible. |
| FR-04 | Profile missingness, duplicates, skew, quantiles, distributions, correlation and category frequencies. | Report generated from selected snapshot and saved with manifest. |
| FR-05 | Perform RFM, cohort retention, conversion funnels when events exist, revenue and order trends. | Filters update charts and totals; metric definitions are accessible. |
| FR-06 | Feature registry tracks transformations, source columns, entity grain, as-of cutoff and version. | Features can be reproduced without future data. |
| FR-07 | Export authorized aggregate reports as CSV/JSON. | Download contains filter, snapshot and generation timestamp metadata or sidecar; raw addresses excluded. |
### Analytical content
Provide descriptive summaries (mean, median, dispersion, quantiles, skew, kurtosis); visualizations (histogram, box, scatter, correlation heatmap, time series, grouped bars, retention heatmap); Pearson/Spearman, categorical association, and missingness patterns. Compute distributions and use appropriate probability models, e.g., purchase conversion as binomial or count arrivals as a candidate Poisson model; test fit and show limitations. Implement bootstrap intervals and illustrative sampling distributions with fixed seeds.
### Metric definitions and data availability
Revenue is net item sales after discounts, before tax/shipping unless configured; refunds are represented separately and subtracted only when supported and defined. AOV = eligible net revenue / distinct eligible completed orders. Define currency, order statuses, time zone and date grain; prevent mixed-currency aggregation without documented conversion. Count retention via customers active in period k after their first observed eligible order, explicitly acknowledge left-censoring. Funnel requires ordered event logs; if only orders exist, suppress funnel. RFM uses a specified cutoff; recency in days, frequency distinct completed orders in lookback, monetary net item sales.
All dashboard totals must reconcile to an independently computed SQL reference on fixtures. For an empty segment, display "No eligible records," never a zero percentage with an undefined denominator.

## 4. Predictive capabilities — supervised and temporal
| ID | Feature and user outcome | Minimum acceptance |
|---|---|---|
| FR-08 | Regression estimates future net sales or next-window customer spend. | At least two baselines/candidates, held-out error, residual analysis and model version. |
| FR-09 | Churn forecasts probability of no eligible purchase in a future horizon among eligible active customers. | Show precision, recall, PR-AUC, calibrated probability, confusion matrix and threshold configuration. |
| FR-10 | Demand forecasts units per SKU, optionally by warehouse if source supports it. | Rolling backtest vs seasonal naive, forecast intervals and horizon labels. |
| FR-11 | CLV predicts future realized contribution or spend over a declared horizon. | Baseline and error on matured outcomes, value definition and uncertainty. |
| FR-12 | Transaction/behavior anomaly alerts surface suspicious patterns. | Outlier score, threshold, top contributing signals and investigation status. |
| FR-13 | Model comparison and explanation for every applicable predictive task. | Run provenance, metrics, baseline, promotion status and artifact version visible. |
### Forecasting and risk experience
Demand views: filters by time, SKU and supported region/warehouse, historical observations, actual-vs-forecast, central estimate plus intervals, horizon and stockout flags; include backtest errors, forecast bias and aggregation warnings. If observed sales are censored by stockout, label forecast as observed sales proxy until unmet demand can be estimated defensibly.
The churn dashboard includes prevalence, probability calibration, operating threshold, top features, segment-level results with sample sizes, and customer risk list only for authorized users. The operational anomaly dashboard presents anomalies for review, not proof of fraud. Where labels are unavailable it must not report supervised fraud accuracy; allow feedback in a separate append-only review table.
### Business-oriented evaluation
Regression: MAE, RMSE, R², signed error, group metrics. Churn: PR-AUC, ROC-AUC, precision/recall/F1 at chosen threshold, Brier score or calibration curve. Demand: MAE, WAPE, MASE where denominators allow, bias, empirical interval coverage. CLV: MAE, RMSE, rank/lift, observed vs expected. Risk: precision@review-budget and recall with reliable labels; injected anomalies are clearly synthetic.
A candidate is not automatically better because it is more complex. If a candidate fails the predeclared selection gate, retain the baseline as champion, record failure, and permit the phase to pass only when evaluation and baseline serving work.

## 5. Unsupervised, recommendation and product intelligence
| ID | Feature | Required evidence and UI |
|---|---|---|
| FR-14 | Segmentation using as-of RFM and behavior features | Cluster profiles, stability, silhouette where valid, size, dimensionality reduction visualization; no invented customer personas |
| FR-15 | Personalized/hybrid recommendation with cold start | Ranked item IDs, reason codes, top-K alternatives, candidate filters, offline ranking evaluation and fallback |
| FR-16 | Basket associations | Support, confidence, lift, minimum counts, sortable rules; no causal claims |
| FR-17 | Review NLP | Sentiment estimates, topics, review volume, confidence/unknown state and model comparison |
| FR-18 | Product CV | Category prediction, image embedding similarity; confidence and top-K; no image-generation requirement |
### Functional boundaries
Segmentation uses feature scaling and seeded clustering; filter or reject degenerate solutions. Define number of segments via metrics and stability, not arbitrary labels. Name clusters from measured characteristics and retain segment model version. t-SNE/UMAP are optional visual embeddings, not production transformations unless explicitly designed for out-of-sample inference.
Recommendation combines a popularity baseline, content-based candidate generation and collaborative filtering (ALS/SVD or item-item). Hybrid ranking requires a versioned weighting strategy and evaluation against temporal holdout. Exclude unavailable or already-purchased items according to documented policy. Cold-start users receive contextual or popularity picks. Scores are rankings, not calibrated purchase probabilities. Evaluate Recall@K, NDCG@K, coverage and diversity with specified candidate sampling.
Market basket analysis groups eligible products within the same order; include minimum support/count, confidence and lift plus constraint on rule length. Report duplicates collapsed and no data if transaction granularity is unsuitable.
Review NLP must support a TF-IDF baseline, a lightweight classifier, a topic model, and optionally a pretrained transformer with local or explicitly fetched weights. Sentiment labels are documented (rating-derived labels are weak supervision); group split duplicate reviews and prevent rating leakage when predicting sentiment from text. Mask sensitive text in logs and default screens.
CV benchmark is separate from core orders where no image mapping exists. Use a legitimately licensed labeled image dataset or explicitly synthetic geometric fixtures for pipeline tests; transfer learning and embedding retrieval are advanced evidence, not claimed through fixtures. No product image dataset means CV is unavailable, not simulated as fact.

## 6. Experimentation, causal analysis and optimization
| ID | Required workflow | Acceptance |
|---|---|---|
| FR-19 | A/B experiments: assignment, metric, hypothesis, analysis plan and result | A/A sanity check, sample-size/power plan, effect, confidence interval, p-value, sample ratio check and caveats |
| FR-20 | Observational causal analysis: intervention, outcome, covariates, estimand | Document identification assumptions, overlap, balance and sensitivity; suppress estimate if diagnostics fail |
| FR-21 | Inventory optimization with configurable service levels, holding and shortage costs, budget and capacity | Feasible plan, constraints, objective, scenario sensitivity and solver status; explain infeasibility |
| FR-22 | Price scenario analysis from elasticity estimates | Bounds, uncertainty, cost/margin constraints, counterfactual limitations, manual approval only |
| FR-23 | Simulated contextual-bandit or RL policy evaluation | Seeded environment, offline/simulated comparison to fixed policies, reward definition and safety constraints; no live actuation |
### Statistics and causal requirements
Define the experiment unit (customer, store, order only when independence is defensible), assignment ratio, duration, primary metric, minimum detectable effect, Type I error and power before analysis. Use an appropriate t-test, proportion test, nonparametric alternative or bootstrap; use ANOVA/post-hoc correction for multiple groups and chi-square for categorical association when assumptions hold. Include effect sizes, confidence intervals and multiple-testing correction when relevant. Avoid optional stopping and report missing data, interference and attrition.
Observational estimates are not randomized proof. Implement a synthetic known-effect benchmark, propensity estimation with pre-treatment covariates, overlap and standardized mean differences; use matching or weighting and a suitable outcome model. Difference-in-differences is only eligible with credible comparison groups and pre-trend checks. Uplift or causal forest is optional advanced extension requiring treatment evidence and evaluation.
### Decision controls
Optimization consumes forecasts with uncertainty and lead times instead of treating predicted demand as certainty. Offer scenarios, service targets, warehouse capacity, minimum order units and budget. Include robust or safety-stock calculation versus naive baseline. If solver cannot find a solution, show infeasible or timeout state without silently relaxing constraints. Pricing is scenario-only; do not infer causal elasticity from simple correlation or optimize on unknown margins.
The bandit/RL sandbox is expressly non-production. Use simulated state, action space, reward, constraints, seeded episodes and a held-out simulator configuration; log regret or reward versus fixed/random policies. No automatic price changes, message sends or inventory purchases.

## 7. Governance, quality and nonfunctional requirements
| ID | Target / required control | Verification |
|---|---|---|
| NFR-01 | Reproducibility: data fingerprint, Git commit, config hash, dependency lock, seed, split and run ID for every artifact. | Re-run deterministic fixture within documented tolerance. |
| NFR-02 | API read endpoints target p95 ≤ 500 ms on warm local demo with 1 user and 100k order items; asynchronous jobs return 202 promptly. | Measure benchmark; report hardware, sample count and unmet targets, not claims. |
| NFR-03 | Laptop CPU demo: ≤ 4 GB app/worker memory target; optional GPU/deep extras separate. | Smoke and resource report; degrade with capped data and explicit limits. |
| NFR-04 | Security: authenticated RBAC, organization scope, input validation, private storage, secret management, audit trail. | Deny unauthorized object access; secret scan; upload tests. |
| NFR-05 | Data integrity: immutable raw inputs, transactional metadata, idempotent jobs, reproducible snapshots. | Repeated import, rollback and recovery tests. |
| NFR-06 | Accessibility: keyboard controls, focus indicators, meaningful chart descriptions, no color-only states. | Manual and automated accessibility smoke checks. |
| NFR-07 | Explainability: clear intended use, training and evaluation provenance, caveats and confidence where meaningful. | Model cards required before promotion. |
| NFR-08 | Observability: request/job IDs, structured logs, status, error categorization, metrics and drift summaries. | Health probes and induced-failure demonstration. |
| NFR-09 | Maintainability: typed boundaries, migrations, locked builds, lint, tests, explicit extension interfaces. | CI passes from clean checkout. |
### Lifecycle controls
Candidate, validated, champion, superseded and archived states; only an admin may promote after evidence gates; rollback selects an earlier compatible artifact and records reason. Drift triggers a review or candidate run, never unconditional promotion. Avoid protected or highly identifying attributes in models by default; if legitimately present and authorized, use only for fairness audits and aggregate reports, with small-sample suppression and group error checks.
### Release acceptance and risks
The final demo must run with deterministic data, survive missing datasets, distinguish measured results from illustrative data, show at least one successful end-to-end module per release, and pass critical CI gates. Risks include dataset fragmentation, temporal leakage, weak labels, long training time, licensing and incomplete causal evidence. Mitigate with namespaces, explicit eligibility, task-specific splits, bounded model grids, optional extras, and candid limitations. This is an ambitious build specification, not a claim of deployed capability.

## 8. Curriculum coverage and implementation depth
The advanced portfolio should show breadth and depth, not blindly use every algorithm on every dataset. Implement the essential methods and justify additional candidates. Methods whose assumptions fail may be compared or disabled with evidence. Optional heavy methods are not blockers to the CPU core, but their code and evidence status must be explicit in the release matrix.
| Topic family | Required implementation evidence |
|---|---|
| Mathematics | Vector/matrix operations, SVD/eigendecomposition, derivatives/chain rule, gradient checks, Euclidean/Manhattan/cosine distance, entropy/Gini, log-loss, MSE/MAE, regularization |
| Probability and inference | Distributions, Bayes rule example, sampling/CLT/bootstrapping, confidence intervals, hypothesis tests, experiment power and effect size |
| Data engineering | SQL joins/window functions, ETL, immutable snapshots, schema checks, reproducible preprocessing, missingness/outliers, feature definitions, data lineage |
| Classical supervised ML | Linear/logistic, regularized and polynomial regression, KNN, NB, SVM, tree, bagging/random forest, boosting, voting/stacking benchmark |
| Classical unsupervised ML | Clustering, mixture/noise models, anomaly methods, PCA/LDA; optional UMAP/t-SNE and advanced feature learning |
| Temporal/probabilistic ML | Forecasting naive/ETS/ARIMA/lag model, backtesting and intervals, customer value and censoring |
| Recommendation and patterns | Sparse interactions, collaborative/content/hybrid ranking, association rules and retrieval evaluation |
| Deep learning | Small MLP from scratch, backprop, SGD/Adam, dropout/early stopping; optional CNN, sequence network and transformer benchmarks |
| NLP and vision | TF-IDF/sentiment/topic baseline, optional pretrained embeddings and fine-tuning, image classification/retrieval with eligible data |
| Decisions | A/B tests, causal diagnostics, uplift when eligible, constrained optimization and offline policy/bandit simulation |
| MLOps | Pipeline, tuning, metrics, calibration, explainability, model cards, API, versioning, CI, monitoring and rollback |
Core evidence includes at least one baseline and appropriate method for each enabled task, rather than arbitrary leaderboard targets. Implement ensembles with validation-only stacking predictions; do not allow leakage through out-of-fold meta-features. Use model selection, tuning and performance diagnostics from the architecture contract. A final requirement-to-test matrix must distinguish implemented, tested, optional/not run, and unavailable due to input limitations.
