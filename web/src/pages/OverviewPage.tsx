/** The first page: what was sold, when, to whom and where. */

import { BarList } from "../components/BarList";
import { LineChart } from "../components/LineChart";
import { Section } from "../components/Section";
import { Table } from "../components/Table";
import { reportUrl, useSnapshot } from "../lib/data";
import {
  formatCompact,
  formatFullDay,
  formatMonth,
  formatNumber,
  formatPercent,
  formatShort,
  moneyFormat,
} from "../lib/format";
import type { Snapshot } from "../lib/types";
import { SalesGrove } from "../scene/SalesGrove";

type Sales = NonNullable<Snapshot["sales"]>;

/** The result as one sentence. */
function Headline({ totals, dataset }: { totals: Sales["totals"]; dataset: Snapshot["dataset"] }) {
  const { currency, first_order_date, last_order_date } = dataset;
  const money = moneyFormat(currency);
  return (
    <>
      <h1 className="headline">
        {formatNumber(totals.orders)} orders brought in {moneyFormat(currency, true)(totals.net_sales)}.
      </h1>
      <p className="lead">
        {formatFullDay(first_order_date)} to {formatFullDay(last_order_date)}. The average order was {money(totals.average_order_value)}. {formatPercent(totals.repeat_rate)} of the{" "}
        {formatNumber(totals.customers)} known customers ordered more than once.
      </p>
    </>
  );
}

/** Days that stand out, each beside what its weekday usually brings. */
function UnusualDays({ report, currency }: { report: NonNullable<Snapshot["anomalies"]>; currency: string }) {
  const money = moneyFormat(currency);
  return (
    <Section
      title="Unusual days"
      intro={`Compared with the same weekday in the ${report.compared_weeks} weeks before. ${report.flagged_days} days differed at least ${report.threshold} times more than usual. These stand out most.`}
    >
      <Table
        caption="Unusual days"
        rows={report.days.slice(0, 6)}
        columns={[
          { header: "Day", cell: (row) => formatFullDay(row.day) },
          { header: "Sales", cell: (row) => money(row.gross_sales), numeric: true },
          { header: "Usual sales", cell: (row) => money(row.usual_sales), numeric: true },
          { header: "Times the usual gap", cell: (row) => formatShort(row.times_usual_gap), numeric: true, minor: true },
        ]}
      />
    </Section>
  );
}

export function OverviewPage() {
  const { dataset, region_kind: region, sales, anomalies } = useSnapshot();
  if (!sales) return <p className="empty">The sales analysis has not run yet.</p>;
  const { currency } = dataset;
  const months = sales.months.filter((month) => month.is_complete);
  const labels = months.map(({ month }) => formatMonth(month));
  const money = moneyFormat(currency);

  return (
    <>
      <Headline totals={sales.totals} dataset={dataset} />
      <SalesGrove sales={months.map((month) => month.net_sales)} />
      <LineChart
        title="Net sales per month"
        labels={labels}
        series={[{ name: "net sales", values: months.map((month) => month.net_sales), tone: 1 }]}
        formatValue={money}
        formatTick={formatCompact}
      />
      <LineChart
        title="New and returning customers"
        labels={labels}
        series={[
          { name: "returning customers", values: months.map((month) => month.returning_customer_sales), tone: 1 },
          { name: "new customers", values: months.map((month) => month.new_customer_sales), tone: 2 },
        ]}
        formatValue={money}
        formatTick={formatCompact}
      />
      {sales.regions.length > 0 && (
        <BarList
          title={`Net sales by ${region}`}
          bars={sales.regions.map(({ name, net_sales, orders }) => ({
            name,
            value: net_sales,
            note: `${formatNumber(orders)} orders`,
          }))}
          formatValue={money}
        />
      )}
      {anomalies && anomalies.days.length > 0 && <UnusualDays report={anomalies} currency={currency} />}
      <p className="section">
        <a href={reportUrl(dataset.key)} download>
          Download these results for Excel
        </a>
      </p>
    </>
  );
}
