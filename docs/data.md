# Data card

The default retail_demo uses seed 42, 200 customers, 16 SKUs and 1,095 daily opportunities starting January 2022. Each customer has a fixed simulated purchase rate. A purchase creates two lines with a correlated pair of products. About one percent of lines have inflated quantity. Only the separate truth table exposes the injected label. Reviews are simple English templates and ratings. Events contain purchases only. Inventory is one terminal observation. No real people, addresses, returns or costs are supplied.

## Authorized local sources

In native mode with the worker running, use one of these commands. Supply a real provenance and license reference as the last argument.

```sh
uv run python -m retailiq.importer olist ./private-input LICENSE_REFERENCE
uv run python -m retailiq.importer parquet ./private-input LICENSE_REFERENCE
```

Keep the input outside Git. Olist expects olist_customers_dataset.csv, olist_orders_dataset.csv, olist_products_dataset.csv and olist_order_items_dataset.csv. The adapter joins unique customers and converts São Paulo purchase times to UTC. Use small subsets with complete relationships. No implicit event, intervention or image labels. The adapter counts delivered line prices in BRL without freight.

Canonical inputs require four trusted Parquet files.

| File | Columns |
| --- | --- |
| customers | user, unique |
| products | sku, unique and category for similarity |
| orders | order, user, time, status, currency |
| items | line, order, sku, qty, price |

Orders and lines use unique keys. Use consistent identifiers and one currency. Times should be UTC. Only completed and delivered orders enter metrics. Imports stage raw bytes by digest and limit each file to 100 MB. Invalid jobs retain raw evidence and never publish a partial manifest. A failed import can be corrected by supplying changed bytes. Source status in the UI comes from the import record.

The browser displays recent history, capped at 200 jobs. Use API pagination for older records. Generic forecasting caps the number of SKUs at 100. Basket and ranking calculations target small catalogs. The [local dataset catalog](catalog.md) explains the dedicated real-data workflows and reporting limits.
