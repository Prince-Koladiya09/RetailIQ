# Local dataset catalog

Data hub → Import reads prepared local tables. Select the dataset, choose Import dataset, then open Overview, Profile or Features. The header picker switches between saved snapshots, including older synthetic runs. Use Run analysis for additional reports. Customer and SKU identifiers never join across sources.

| Source | Data used | Scope |
|---|---|---|
| [Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) | Brazilian orders, items, customers and products | BRL merchandise sales, delivered only. CC BY-NC-SA 4.0. Ambiguous local times use standard time. |
| [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) | Both workbook tabs | GBP gross purchases with customer IDs, positive quantities and prices. Keep the first copy of overlapping invoices. |
| [M5](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data) | Evaluation training matrix with calendar | Daily unit totals across 30,490 item-store series. Seven-day backtests for the first 20 series. |
| [Instacart public copy](https://www.kaggle.com/datasets/yasserh/instacart-online-grocery-basket-analysis-dataset) | Prior and training purchases | Product totals and reorder rates. Pair rules on order IDs through 50,000. No price or calendar inference. |
| [IEEE-CIS public copy](https://www.kaggle.com/datasets/lnasiri007/ieeecis-fraud-detection) | Labeled train_transaction.csv | Time-ordered benchmark using transaction amount only. One-day assumed label delay and review budget of 50. License unspecified. Check permission before further use or redistribution. |

## Recreate the local inputs

Place authorized downloads in .local/datasets under the indicated names. Archives and processed data stay outside Git. With the locked development dependencies installed, run these commands at repository root.

```sh
uv run python -m scripts.prepare_data olist brazilian-ecommerce.zip
uv run python -m scripts.prepare_data online online-retail.zip
uv run python -m scripts.prepare_data m5 m5-forecasting-accuracy.zip
uv run python -m scripts.prepare_data instacart instacart-online-grocery-basket-analysis-dataset.zip
uv run python -m scripts.prepare_data ieee ieeecis-fraud-detection.zip
docker compose up -d --build
uv run python scripts/load_catalog.py
```

The preparation step needs local memory for full workbooks and wide matrices. Compose mounts only the ready directory read-only. The last command submits imports and core reports for all five sources and requires the local Compose admin environment. Each job verifies prepared checksums. The application stores archive name and digest in the import result. Access is limited to the local demo organization. No dataset download occurs in CI.
