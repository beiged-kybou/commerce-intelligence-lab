/** Which leads became sellers, and which of those sold something. */

import { BarList } from "../components/BarList";
import { RangeList } from "../components/RangeList";
import { Section } from "../components/Section";
import { Table } from "../components/Table";
import { useSnapshot } from "../lib/data";
import { formatFullDay, formatNumber, formatPercent, moneyFormat, toSentenceCase } from "../lib/format";

/** "paid_search" -> "Paid search" */
const sourceName = (source: string): string =>
  source === "unknown" ? "Not recorded" : toSentenceCase(source.replaceAll("_", " "));

export function MarketingPage() {
  const { dataset, marketing } = useSnapshot();
  if (!marketing) return <p className="empty">{dataset.title} does not record marketing. Choose another dataset.</p>;
  const { totals, sources } = marketing;
  const money = moneyFormat(dataset.currency);
  const bySales = [...sources].sort((a, b) => b.sales - a.sales);

  return (
    <>
      <h1 className="headline">
        {formatNumber(totals.won)} of {formatNumber(totals.leads)} leads became sellers.
      </h1>
      <p className="lead">
        A lead here is a business that might sell on the marketplace, not a buyer. {formatPercent(totals.active / totals.won)}{" "}
        of the new sellers went on to sell something. A lead that said yes typically did so within{" "}
        {formatNumber(totals.median_days_to_win)} days.
      </p>
      <BarList
        title="From contact to first sale"
        bars={[
          { name: "Contacted", value: totals.leads },
          { name: "Agreed to sell", value: totals.won, note: `${formatPercent(totals.won / totals.leads)} of contacts` },
          { name: "Sold something", value: totals.active, note: `${formatPercent(totals.active / totals.won)} of those` },
        ]}
        formatValue={formatNumber}
      />
      <p className="fine-print chart-note">
        First contacts from {formatFullDay(totals.first_contact)} to {formatFullDay(totals.last_contact)}, sales until{" "}
        {formatFullDay(dataset.last_order_date)}.
      </p>
      <Section
        title="Leads that said yes, by where they came from"
        intro="The point is the share seen. The line is the range in which the true share probably lies (95%). Where two lines overlap, the order may be chance."
      >
        <RangeList
          ranges={sources.map((source) => ({
            ...source,
            name: sourceName(source.name),
            value: source.win_rate,
            note: `${formatNumber(source.leads)} leads`,
          }))}
        />
      </Section>
      <Section
        title="What the new sellers sold"
        intro="All their sales until the data ends, so sellers won early had more time. The source holds no advertising costs, so it cannot tell which channel pays off."
      >
        <Table
          caption="Sales of new sellers by source"
          rows={bySales}
          columns={[
            { header: "Source", cell: (row) => sourceName(row.name) },
            { header: "New sellers", cell: (row) => formatNumber(row.won), numeric: true },
            { header: "Sold something", cell: (row) => formatNumber(row.active), numeric: true, minor: true },
            { header: "Sales", cell: (row) => money(row.sales), numeric: true },
          ]}
        />
      </Section>
    </>
  );
}
