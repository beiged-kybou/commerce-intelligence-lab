# The lab today

This page describes the project as it is now. When something changes, change it here and add a line
to [the history](../history/2026-12.md). Results are in [findings](findings.md), the reasons behind
the design in [design](design.md).

## How it works

```mermaid
flowchart LR
  source[Source file] --> check[Checksum] --> adapter[Adapter]
  adapter --> staging[(Staging: every line, with a reason if excluded)]
  staging --> star[(Star schema)] --> views[reporting views]
  views --> runs[Analyses, forecasts, scenarios] --> results[(Runs)]
  results --> files[JSON and Excel files] --> dashboard[Dashboard on Vercel]
  results --> api[API]
```

1. A small YAML file names each dataset, its licence and its checksum. A changed download is refused.
2. An adapter turns the source into one common shape. Lines that do not count stay in staging with
   their reason.
3. Each analysis is one function. A run stores its settings, its result and the checksum of its data.
4. `export` writes the latest results into `web/public/results`. The live site reads only these
   files. They contain totals, never single customers.

## Where things are

| Folder | Contents |
| --- | --- |
| `configs` | Datasets, scenarios and the source of the national figures |
| `intel_lab/ingestion` | Download, adapters, quality report |
| `intel_lab/warehouse` | Star schema and reading from it |
| `intel_lab/analysis` | One file per question |
| `intel_lab/forecasting` | Models, replays, accuracy |
| `intel_lab/jobs`, `worker.py` | The queue of runs and the process that works through it |
| `intel_lab/exports` | Results as JSON and Excel, and the exchange of files with R |
| `intel_lab/context` | Card payments in Bangladesh, apart from any dataset |
| `r` | The delivery figures again, in R, with one more model |
| `powerbi` | A Power BI project on the reporting views |
| `intel_lab/api` | Addresses. Reading is open, starting a run needs `X-Api-Key` |
| `web/src/pages`, `components`, `theme`, `scene` | Pages, shared parts, the six themes, the pixel scenes |
| `infra/monitoring` | Prometheus alerts and the Grafana dashboard |

**To add an analysis,** write a function that returns a Pydantic model and list it in
`jobs/kinds.py`. **To add a dataset,** add a YAML file and an adapter. If it knows more than order
lines, name the extra runs in its file.

## Data

| | Online Retail II | Olist | CommerceFlow demo |
| --- | --- | --- | --- |
| Origin | [UCI](https://archive.ics.uci.edu/dataset/502/online+retail+ii), a real shop | [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), a real marketplace | Invented by [CommerceFlow](https://github.com/beiged-kybou/commerceflow) |
| Licence | CC BY 4.0 | CC BY-NC-SA 4.0: name the source, no commercial use | Own work |
| Lines read | 1,067,371 | 112,650 | A small export |
| Only here | Returns, product names | Deliveries, reviews, marketing leads | |

**Card payments in Bangladesh** come from
[a table of Bangladesh Bank](https://www.bb.org.bd/econdata/fin_digitalfstat/tab4.pdf). The bank
replaces the file every month. `python -m intel_lab context` reads it, checks every row against its
total and keeps the older months.

What was left out of Olist: 1,131 lines outside 5 January 2017 to 21 August 2018, because the file
holds only scattered orders there, and 549 lines of cancelled or unavailable orders. Olist publishes
no product names, so its 74 categories stand in for products.

What was left out of Online Retail II:

| Reason | Lines | Value |
| --- | --- | --- |
| Repeated in the second sheet (1 to 9 December 2010) | 22,523 | £377,488 |
| Exact copy of another line | 11,812 | £54,228 |
| Postage, fees, vouchers, corrections | 5,800 | −£71,865 |
| Stock corrections | 3,392 | £0 |
| No price | 2,572 | £0 |

Exact copies may include a few real repeats. The source has no line number to tell them apart.

## Definitions

| Term | Meaning |
| --- | --- |
| Order | An order number with at least one sold line |
| Gross sales | Sold lines after discounts, without postage and fees |
| Net sales | Gross sales minus returns, on the day of the return |
| Average order | Gross sales divided by orders |
| Repeat rate | Share of known customers with more than one order |
| Late | Arrived after the promised day, on the clock of the shop |
| Typical days | Median: half of the parcels were faster |
| Win rate | Share of marketing leads that agreed to sell |
| Share missed (WAPE) | All forecast misses added up, divided by all actual sales |

## Models

**Forecast.** Five models: last value, same as last season, average of the last four seasons,
exponential smoothing and seasonal ARIMA. A season is a week. Each forecasts 28 days, eight times,
seeing only earlier days. The model with the smallest
error is chosen, with two conditions. It must beat "same as last season" in most replays, and a
complex model must miss at least 5% less than the best simple one. The second rule was added after
seeing the first results, because ARIMA's small lead changed from computer to computer. The range comes from the errors in the replays. It should hold 80% of days and
held 79%. *Do not use it for* single products, other horizons or holidays.

**Customer groups.** Scores from 1 to 5 for how recently and how often a customer ordered, then
named rules (`analysis/rfm.py`). K-Means gives a second opinion with 2 to 6 groups. The best split
has 2 groups (silhouette 0.43). *Do not use it for* decisions about single people.

**Scenarios.** The last eight weeks are drawn at random by weekday, 2,000 times. The result is
multiplied by price, demand and stock. These numbers are assumptions, not estimates.

**Late parcels.** A logistic regression in R (`r/late_delivery.R`) on five facts about each order.
It shows what goes together with lateness. *Do not use it for* predicting single parcels.

**Unusual days.** A day is compared with the same weekday in the eight weeks before. It is flagged
when it differs at least five times more than usual.

## Decisions

| Decision | Reason |
| --- | --- |
| A React dashboard. The plan named Streamlit | It can be hosted as plain files: free, fast, nothing to break |
| One kind of run for everything | A new analysis needs no new table or address |
| The queue is a PostgreSQL table | One service less to run |
| The large tables have no foreign keys | Loading is much faster. A test looks for orphans instead |
| Results are published from the Docker image | ARIMA and smoothing differ slightly between Windows and Linux. Everything else is identical |
| Result files are committed | Every published figure has a version |

## Work on it

You need [uv](https://docs.astral.sh/uv/), Node 24 and Docker.

```
docker compose up -d postgres
uv sync
uv run alembic upgrade head
uv run python -m intel_lab refresh online_retail_ii
npm --prefix web ci
npm --prefix web run dev
```

Checks, the same as in CI:

```
uv run ruff check .
uv run mypy intel_lab
uv run pytest
npm --prefix web run lint
npm --prefix web test
```

After changing the API, run `uv run python -m intel_lab.contract` and `npm --prefix web run types`.

For the demo data, export the order lines from CommerceFlow (`/api/v1/reports/order-lines.csv`) to
`data/raw/commerceflow_order_lines.csv`, then refresh `commerceflow_demo`.

**Olist** is refreshed on its own: `python -m intel_lab refresh olist`.

**R** repeats the delivery figures. If R and Python disagree, the export stops.

```
docker compose run --rm r late_delivery.R olist
uv run python -m intel_lab export
```

**MLflow** keeps every forecast for comparison. Start it with `docker compose up -d mlflow`, set
`MLFLOW_TRACKING_URI` as described in `.env.example`, and open http://127.0.0.1:5002.

**Power BI:** open `powerbi/intel_lab.pbip` in Power BI Desktop while the database is running, sign
in to it with the user and password from `docker-compose.yml`, and refresh. The totals must match
the dashboard. Other tools can read the same views in the schema `reporting`.

## Running it

- **CI**: backend checks with a real PostgreSQL, web checks, image build.
- **Monitoring**: Prometheus reads the API and the worker. Three alerts: a service is down, a run
  failed, runs are piling up.
- **Vercel** serves the folder `web` as a static site. Settings are in `web/vercel.json`.

## Progress

| Part | State |
| --- | --- |
| Pipeline, analyses, forecasts, API | Done |
| Dashboard | Live |
| Olist, deliveries, marketing, Bangladesh Bank | Done |
| R check, MLflow | Done, optional |
| Power BI | Written and checked by Microsoft's own parser and file schemas. Not yet opened in Power BI Desktop |
| Docker, CI, monitoring | Done |
| Publishing on every push | Waiting for GitHub to be connected in Vercel. Until then: `vercel deploy --prod` |

## Known limits

- A full refresh takes about two and a half minutes, half of it for the import.
- If a worker is stopped in the middle of a run, its dataset waits up to ten minutes.
- The CommerceFlow demo covers 91 days. Forecasts need 112, so it has none.
- Olist names no advertising costs, so the lab cannot say which channel pays off.
- The bank's table covers cards only, not bKash, Nagad or cash on delivery.
- Power BI has no pages for forecasts, scenarios and data quality. The dashboard shows those.
