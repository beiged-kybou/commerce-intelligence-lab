/** Who buys, how they differ and whether they come back. */

import { CohortGrid } from "../components/CohortGrid";
import { Section } from "../components/Section";
import { Table } from "../components/Table";
import { useSnapshot } from "../lib/data";
import { formatNumber, formatPercent, formatShort, moneyFormat } from "../lib/format";
import type { Snapshot } from "../lib/types";

/** Below this share of repeat buyers, a ranking of loyal groups says nothing. */
const FEW_RETURN = 0.1;

type Clusters = NonNullable<NonNullable<Snapshot["segments"]>["clusters"]>;

/** What an algorithm finds without being told the rules. */
function ClusterCheck({ report, currency }: { report: Clusters; currency: string }) {
  const best = report.candidates.find(({ clusters }) => clusters === report.chosen)!;
  return (
    <Section
      title="A second opinion from clustering"
      intro={`K-Means was given the same three facts about each customer but not the rules. It separates ${report.chosen} groups best, with a silhouette of ${best.silhouette.toFixed(2)} on a scale up to 1. Repeated on random halves of the customers, the groups agree ${formatPercent(best.stability)}.`}
    >
      <Table
        caption="Clusters"
        rows={report.clusters}
        columns={[
          { header: "Customers", cell: (row) => formatNumber(row.customers), numeric: true },
          { header: "Days since last order", cell: (row) => formatShort(row.recency_days), numeric: true },
          { header: "Orders", cell: (row) => formatShort(row.orders), numeric: true },
          { header: "Spent", cell: (row) => moneyFormat(currency)(row.spend), numeric: true },
        ]}
      />
      <p className="fine-print">Typical values are medians: half of the group is above, half below.</p>
    </Section>
  );
}

export function CustomersPage() {
  const { dataset, sales, segments, cohorts } = useSnapshot();
  if (!segments) return <p className="empty">The customer analysis has not run yet.</p>;
  const top = segments.segments[0]!;

  return (
    <>
      {sales && sales.totals.repeat_rate < FEW_RETURN ? (
        <>
          <h1 className="headline">Only {formatPercent(sales.totals.repeat_rate)} of customers came back.</h1>
          <p className="lead">
            Almost everyone here ordered once, so the time since that order is what tells the groups apart.
          </p>
        </>
      ) : (
        <>
          <h1 className="headline">
            {formatPercent(top.customer_share)} of customers bring {formatPercent(top.sales_share)} of sales.
          </h1>
          <p className="lead">
            That is the group called “{top.name}”. Groups come from how recently and how often people ordered.
          </p>
        </>
      )}
      <Section title="Customer groups">
        <Table
          caption="Customer groups"
          rows={segments.segments}
          columns={[
            { header: "Group", cell: (row) => row.name },
            { header: "Customers", cell: (row) => formatNumber(row.customers), numeric: true },
            { header: "Share of sales", cell: (row) => formatPercent(row.sales_share), numeric: true },
            { header: "Days since last order", cell: (row) => formatShort(row.median_recency_days), numeric: true, minor: true },
            { header: "Orders", cell: (row) => formatShort(row.median_orders), numeric: true, minor: true },
            { header: "Spent", cell: (row) => moneyFormat(dataset.currency)(row.median_spend), numeric: true, minor: true },
          ]}
        />
      </Section>
      {cohorts && cohorts.cohorts.length > 1 && (
        <Section
          title="Do customers come back?"
          intro="Each row follows people who first ordered in the same month. The numbers are the percentage who ordered again 1, 2, 3 or more months later. The first row includes older customers, because earlier orders are not in the data."
        >
          <CohortGrid cohorts={cohorts.cohorts} />
        </Section>
      )}
      {segments.clusters && <ClusterCheck report={segments.clusters} currency={dataset.currency} />}
    </>
  );
}
