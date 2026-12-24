# Design

Why the lab works the way it does, seen from four sides. The [overview](README.md) says where
everything is.

## Product: which question, which page

| Reader | Question | Page |
| --- | --- | --- |
| Shop owner | How is business, and what stands out? | Overview |
| Marketing | Who buys, who left, which channels bring sellers? | Customers, Marketing |
| Buyer | What sells, what fades, what goes together? | Products |
| Operations | How often are we late, where, and does it hurt? | Delivery |
| Planner | What comes next, and what if? | Forecast, Scenarios |
| Anyone who doubts a figure | Where does it come from? | Data |
| Anyone new to Bangladesh | How do people there pay online? | Bangladesh |

Rules that keep the answers honest:

- Every page starts with one sentence that answers its question.
- What was observed, forecast and simulated never look alike and are always named.
- A link between two things is not called a cause.
- A page without data for the chosen dataset is not offered.
- Only totals are published, never single customers.

## Engineering: how a dataset grows into a page

```mermaid
flowchart LR
  yaml[Dataset file] --> lines[Order lines] & more[Deliveries, leads]
  lines & more --> star[(Star schema)] --> kinds[Runs] --> snapshot[Snapshot]
  kinds -. optional .-> mlflow[MLflow]
  star --> export[CSV] --> r[R] --> snapshot
  star --> bi[Power BI]
  snapshot --> page[Dashboard]
  bank[Bangladesh Bank PDF] --> context[Context] --> page
```

- **Order lines are the common ground.** Every dataset has them, so every general analysis works
  for all. Deliveries and leads are extra tables for the datasets that know them.
- **A dataset declares its own abilities** in its YAML file: extra files, extra runs, and whether its
  regions are countries or states. No code asks for a dataset by name.
- **Python produces, R checks.** R reads the same export, repeats the headline figures with its own
  code and adds one model. The two must agree, or the command fails.
- **Power BI reads views, not tables,** and its measures repeat the definitions of the lab.
- **National statistics are context.** They are never mixed with the figures of a shop.

## Operations: how it runs

| Concern | Choice |
| --- | --- |
| Reproducible | Pinned checksums, locked packages, results published from the Docker image |
| Failure | A run fails alone and says why. A broken MLflow never breaks a forecast |
| Optional tools | R and MLflow are Compose profiles. Nothing starts unless asked for |
| Hosting | Static files on Vercel: nothing to attack, nothing to pay |

## Interface: how it feels

- One idea per section: a heading, a sentence on how to read it, one chart or table.
- Colour carries meaning only in charts, and never alone.
- The pixel grove grows one tree per month, as tall as its sales.
- Six themes share one layout. Reduced motion turns movement off.
