# RetailIQ implementation audit

See [observed results](observed.json) for metrics, baselines and snapshot identifiers, [input contracts](catalog.md) for data provenance and [the API schema](../openapi.json) for available routes. The deployed Compose stack starts in real-data mode. Development tests retain small deterministic fixtures.

## Workspaces and methods

| Workspace | Delivered functionality | Scope |
| --- | --- | --- |
| Executive overview | Revenue, orders, average order value, customer counts, SKU rankings and interactive sales trends | BRL for Olist, GBP for Online Retail II. Period controls apply to the trend, order and revenue totals. Customer count and top products use all dates. |
| Data explorer | Local ingestion, validation, SQL metadata, Parquet, EDA, missingness, empirical probability histograms, outliers, correlations, filterable tables, RFM features | Histogram values above P99 share the final bin. Source-specific schemas prevent invented order or customer fields. |
| Customer intelligence | K-means, agglomerative clustering, DBSCAN, PCA, inactivity classification, spend regression and right-censored repeat purchase analysis | Cluster profiles use at most 2,000 accounts. CLV is 180-day spend before costs. The validation baseline won for this sample. |
| Forecasting center | Seasonal and last-value baselines, exponential smoothing, recursive gradient boosting, rolling validation, interval coverage, inventory MILP and price optimization | Detailed M5 reports cover 20 series. Inventory uses the selected series forecast with supplied costs and constraints. Price elasticity is a scenario assumption. No live orders or price writes. |
| Recommendations | Sparse customer-product cosine similarity, popularity prior, 30-day chronological benchmark, repeat purchases | Serves the 500 most recently active accounts. Ranking scores are relative. The history contains no current stock feed. |
| Fraud monitoring | Robust, isolation forest, LOF and one-class SVM alerts, analyst review, class-weighted forest and logistic fraud ranking | The labeled IEEE-CIS benchmark uses amount only. Outcome labels are disclosed for retrospective review. An anomaly is not a fraud finding. |
| Product intelligence | Portuguese Olist TF-IDF and logistic sentiment, NMF topics, Instacart product pair counts, support, confidence and lift | Labels come from review stars. The review model uses 20,000 nonempty rows, grouped by text. Pair rules use a bounded order sample. Apriori and FP-growth are available for smaller inputs. |
| Experimentation | [Randomized retail campaign](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html?m=0), control comparisons, allocation test, proportions, confidence intervals, Holm adjustment, intent-to-treat effects | The two tabs share the same randomized estimates. Binary outcomes use Newcombe intervals and two-sided proportion tests. Spend uses large-sample independent-group inference. Holm applies to the two treatment contrasts within one outcome. Observational weighting remains a separate library method. |
| Model comparison | Chronological training, variance and univariate feature scoring, bounded regularization search, trees, forests, boosting, SVM, neighbors, naive Bayes, regression, classification, validation permutation importance, holdout metrics and baseline | Fixed grid and a separate final holdout. Importance describes predictive sensitivity. It cannot establish causality. |
| MLOps | Content-addressed data, job history, versioned artifacts, optional MLflow, admin promotion and rollback, approved batch predictions and online customer scoring, PSI and KS drift, retraining jobs, API, automated tests, CI and image delivery | Degradation compares validation with held-out performance. Continuous scoring against incoming labels requires a live feed. No automatic promotion or public deployment. |

## Neural and policy methods

Model comparison → Neural reads the output of `scripts/neural.py`. This is an offline training pipeline. Run analysis refreshes the score report from the selected snapshot. It does not retrain the networks. Checkpoints and tokenizer vocabulary remain in .local/checkpoints.

- RNN, LSTM and GRU consume the preceding 28 M5 daily totals. Each evaluation uses the actual observations available before the predicted day, over the last 180 days. These one-day aggregate results have different targets from the SKU forecasts.
- A convolutional autoencoder learns a representation on 8,000 Fashion-MNIST training images. A frozen encoder feeds a multi-layer classifier on the next 10,000 examples. Evaluation uses the first 5,000 official test images. The model has no mapping to Olist products.
- A Transformer encoder with a train-only vocabulary uses 18,000 Olist reviews with grouped text splits. It uses rating-derived sentiment labels. Its split differs from the TF-IDF model's split.
- `retailiq/policy.py` implements random, fixed, epsilon-greedy and UCB1 policies with reward and regret evaluation. This is a multi-armed bandit simulation. Real-world policy learning requires logged actions, rewards and selection probabilities. The dashboard does not represent simulations as observed customer outcomes.

## Release boundary

Only authorize a model after reviewing its data and evaluation. POST /api/v1/predictions/{task}/{snapshot} accepts recency, frequency, monetary and units for the prior 90 days. It resolves the approved alias, verifies the artifact, and records a scoring audit event. GET at the same path returns the saved batch. The service does not receive raw personal identifiers for online scoring.

The main-branch workflow builds image archives after test jobs. Delivery is separate from rollout. Verify checksums before loading those archives. Remote execution of this workflow, production identity integration, operational load limits, mature outcome monitoring and automatic retention have not been certified.
