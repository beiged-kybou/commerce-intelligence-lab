# Commerce Intelligence Lab

What can two years of shop orders really tell you? This project turns more than a million raw lines
from two real businesses into answers about sales, customers, deliveries and the weeks ahead. It says just as clearly what the
data cannot tell.

**[Open the dashboard](https://commerce-intelligence-lab-swart.vercel.app)**

![The overview page in its six themes](docs/current/themes.png)

- **Every line is accounted for.** Each excluded line has one reason, and the totals are checked
  against the source.
- **Forecasts must earn their place.** Five models replay the past. A complex one is used only if
  it is clearly better than the simple ones.
- **Assumptions stay visible.** Scenarios have sliders and are always marked as simulated.
- **A second opinion.** R repeats the delivery figures of Python. If they differ, nothing is
  published.
- **Results can be repeated.** Every run keeps its settings and the checksum of its data.

Built with Python, R, PostgreSQL, scikit-learn, statsmodels, React and TypeScript, with a Power BI
project and optional MLflow tracking.

## What it found

1. In a British gift shop, 24% of the customers bring 70% of the sales, and 286 once regular
   customers have not ordered for about eleven months.
2. On a Brazilian marketplace, 10% of the buyers are unhappy when a parcel is on time, and 79% when
   it is more than a week late.
3. For forecasting, a simple average is about as good as the complex models.

The reasoning, the advice and the caveats are in [findings](docs/current/findings.md).

## Start it

You need Docker. Copy `.env.example` to `.env`, replace the `CHANGE-ME` value, then run:

```
docker compose up --build -d
```

The dashboard starts with the published results. To produce them yourself, run the commands below.
They download the public datasets and take a few minutes.

```
docker compose exec worker python -m intel_lab refresh online_retail_ii
docker compose exec worker python -m intel_lab refresh olist
```

| Address | What it is |
| --- | --- |
| http://127.0.0.1:8001 | The dashboard |
| http://127.0.0.1:8001/docs | The API |
| http://127.0.0.1:3002 | Grafana |
| http://127.0.0.1:9092 | Prometheus |

Everything else is in [docs/current](docs/current/README.md): structure, decisions, definitions,
progress and known gaps. Past milestones are in [docs/history](docs/history/2026-12.md).

Data: Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository.
https://doi.org/10.24432/C5CG6D, licensed under CC BY 4.0. Olist and Sionek, A. (2018).
*Brazilian E-Commerce Public Dataset by Olist*. Kaggle. https://doi.org/10.34740/kaggle/dsv/195341,
licensed under CC BY-NC-SA 4.0, which also covers the results made from it. Card payments:
Bangladesh Bank, Statistics Department.
