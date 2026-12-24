/** What the next weeks may bring, and how far to trust it. */

import { useState } from "react";

import { Choice } from "../components/Choice";
import { LineChart } from "../components/LineChart";
import { Section } from "../components/Section";
import { Table } from "../components/Table";
import { useSnapshot } from "../lib/data";
import { formatCompact, formatDay, formatFinePercent, formatFullDay, formatNumber, formatPercent, moneyFormat } from "../lib/format";
import type { Forecast } from "../lib/types";

const TARGETS = { gross_sales: "Sales", orders: "Orders" };
type Target = keyof typeof TARGETS;

/** Says in words what the comparison of models showed. */
function Verdict({ report }: { report: Forecast }) {
  const chosen = report.scores.find(({ name }) => name === report.chosen_model)!;
  const simplest = report.scores
    .filter(({ is_baseline }) => is_baseline)
    .reduce((best, score) => (score.wape < best.wape ? score : best));
  const noun = report.params.target === "orders" ? "orders" : "sales";
  return (
    <>
      <h1 className="headline">Forecasts miss {formatPercent(chosen.wape)} of {noun}.</h1>
      <p className="lead">
        “{chosen.name}” did best when replaying the past.{" "}
        {chosen.is_baseline
          ? "It is one of the simple methods: the complex models did not earn their place."
          : `The best simple method, “${simplest.name}”, misses by ${formatFinePercent(simplest.wape)} against ${formatFinePercent(chosen.wape)}, so the gain is small.`}
      </p>
    </>
  );
}

/** Past and expected values in one chart. */
function ForecastChart({ report, format }: { report: Forecast; format: (value: number) => string }) {
  const { history, forecast } = report;
  const gap = history.map(() => null);
  return (
    <LineChart
      title={`${TARGETS[report.params.target]} per day`}
      labels={[...history, ...forecast].map(({ day }) => formatDay(day))}
      series={[
        { name: "observed", values: [...history.map(({ value }) => value), ...forecast.map(() => null)], tone: 1 },
        { name: "forecast", values: [...gap, ...forecast.map(({ value }) => value)], tone: 2, dashed: true },
      ]}
      band={{
        name: "likely range",
        lower: [...gap, ...forecast.map(({ lower }) => lower)],
        upper: [...gap, ...forecast.map(({ upper }) => upper)],
      }}
      formatValue={format}
      formatTick={formatCompact}
    />
  );
}

export function ForecastPage() {
  const { dataset, forecasts } = useSnapshot();
  const [target, setTarget] = useState<Target>("gross_sales");
  const report = forecasts.find(({ params }) => params.target === target);
  if (!report) {
    return (
      <p className="empty">
        This dataset has too little history. A forecast needs at least 16 weeks, so that it can be tested first.
      </p>
    );
  }
  const format = target === "orders" ? formatNumber : moneyFormat(dataset.currency);

  return (
    <>
      <Verdict report={report} />
      <div className="section">
        <Choice
          label="What to forecast"
          options={Object.entries(TARGETS).map(([value, label]) => ({ value: value as Target, label }))}
          value={target}
          onChange={setTarget}
        />
      </div>
      <ForecastChart report={report} format={format} />
      <p className="fine-print">
        The data ends on {formatFullDay(report.data_cutoff)}, and the forecast covers the {report.params.horizon_days} days after it. The range is meant to hold {formatPercent(report.interval_target)} of days. In tests it held{" "}
        {formatPercent(report.interval_measured)}. It does not know about holidays, promotions or price changes.
      </p>
      <Section
        title="How the models compare"
        intro={`Each model forecast ${report.params.horizon_days} days ahead, ${report.folds} times, from ${formatFullDay(report.first_test_day)} on. It saw only the days before each start. To be chosen, a model must beat “${report.benchmark}” in most of the replays.`}
      >
        <Table
          caption="Model comparison"
          rows={report.scores}
          columns={[
            { header: "Model", cell: (row) => (row.name === report.chosen_model ? <strong>{row.name}, chosen</strong> : row.name) },
            { header: "Typical miss", cell: (row) => format(row.mae), numeric: true },
            { header: "Share missed", cell: (row) => formatFinePercent(row.wape), numeric: true },
            { header: "Replays won", cell: (row) => `${row.folds_won} of ${report.folds}`, numeric: true, minor: true },
          ]}
        />
      </Section>
    </>
  );
}
