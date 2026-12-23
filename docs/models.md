# Fixture model cards

These figures describe test fixtures only. See [current model evidence](observed.json) and [evaluation scope](capabilities.md) for real runs.

Use for exploring methods on simulated retail data. No autonomous decisions. Read held-out metrics alongside baselines. All measured examples below use the default seeded fixture. See benchmark.json for repetitions.

| Task | Protocol | Observed outcome |
| --- | --- | --- |
| Churn | Active within prior 90 days, no purchase within next 60 days. Validation average precision and validation F1 threshold | Logistic test AP 0.3771 versus prevalence 0.2987 |
| Spend | Next 30 days, MAE in USD | Median baseline selected, test MAE 36.19 |
| Customer value | Next 180 days, spend before costs | Median baseline selected, test MAE 141.26 |
| Demand | Weekly seasonal, naive, exponential smoothing and recursive boosting, validation MAE | Per-SKU holdout and coverage in Sales |
| Retrieval | Full catalog, last tenth of time-ordered rows by cutoff, up to 30 users, repeats allowed | Precision@5 0.3133, recall@5 0.2911, NDCG@5 0.3423 |
| Reviews | Group normalized duplicates, classify weak labels | Macro F1 1 on templates only |
| Vision | Group synthetic swatches, classify RGB blocks | Macro F1 1 on three simple color classes only |

The four chronological customer cutoffs are spaced by the outcome horizon. Pool the oldest two for fitting. The third selects candidates and the fourth tests the winner and baseline. Only recorded purchases contribute features. Coverage assumes the final observed date is complete. Snapshot status can embody information unavailable at purchase time in real extracts. Validate status histories before deployment. Same users can occur at different cutoffs.

Demand treats calendar gaps as zero and cannot observe unmet demand. Bounds use the 90th percentile of absolute validation residuals from two weekly backtests. Small samples make coverage uncertain. Segmentation describes groups without assigning personas. Anomaly scores rank observations for human review. No verified fraud outcomes are attached. Associations and topics have no causal interpretation.

Experiments use independent synthetic units with a fixed look. Observational examples estimate a trimmed effect under measured confounding and overlap. Simulations do not establish business impact. Inventory uses a single demand value with explicit shortage penalties and integral packs. Price responses use assumed constant elasticity. Review recommendations manually.
