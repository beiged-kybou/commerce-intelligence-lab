/** How long parcels take, how often they are late and what buyers say then. */

import { BarList } from "../components/BarList";
import { LineChart } from "../components/LineChart";
import { Section } from "../components/Section";
import { Table } from "../components/Table";
import { useSnapshot } from "../lib/data";
import { formatFinePercent, formatMonth, formatNumber, formatPercent, formatShort, toSentenceCase } from "../lib/format";
import type { Snapshot } from "../lib/types";
import { ParcelRoad } from "../scene/ParcelRoad";

const FACTORS: Record<string, string> = {
  slow_handover: "More than 3 days until the carrier has the parcel",
  other_region: "Sent outside the state with the most buyers",
  short_promise: "Promised in less than 20 days",
  holiday_season: "Ordered in November or December",
  costly_freight: "Freight above the typical price",
};

/** What the statistical model in R found. */
function LateFactors({ factors }: { factors: NonNullable<Snapshot["late_factors"]> }) {
  return (
    <Section
      title="What goes with being late"
      intro="How many times higher the odds of a late parcel are when this is true and the other rows stay the same. A model in R estimates them together. They point to where to look. They do not prove a cause."
    >
      <Table
        caption="What goes with being late"
        rows={factors}
        columns={[
          { header: "When this is true", cell: (row) => FACTORS[row.name] ?? row.name },
          { header: "Times higher odds", cell: (row) => formatShort(row.odds_ratio), numeric: true },
          { header: "Likely range", cell: (row) => `${formatShort(row.low)} to ${formatShort(row.high)}`, numeric: true, minor: true },
        ]}
      />
    </Section>
  );
}

export function DeliveryPage() {
  const { dataset, region_kind: region, delivery, late_factors: factors = [] } = useSnapshot();
  if (!delivery) return <p className="empty">{dataset.title} does not record deliveries. Choose another dataset.</p>;
  const { totals, months, regions, reviews } = delivery;
  const onTime = reviews.find(({ arrival }) => arrival === "On time");
  const veryLate = reviews.at(-1);

  return (
    <>
      <h1 className="headline">{formatPercent(1 - totals.late_share)} of parcels keep the promise.</h1>
      <p className="lead">
        Buyers are typically told {formatNumber(totals.median_promised_days)} days, and half of the{" "}
        {formatNumber(totals.orders)} parcels arrive within {formatNumber(totals.median_days)}. The promise is generous,
        so a late parcel is a very slow one.
      </p>
      <ParcelRoad
        arrival={totals.median_days}
        stops={[
          { day: 0, label: "ordered" },
          { day: totals.median_handover_days, label: "half are with the carrier" },
          { day: totals.median_days, label: "half have arrived" },
          { day: totals.slowest_tenth_days, label: "9 in 10 have arrived" },
        ]}
      />
      <LineChart
        title="Share of late parcels, by month of the order"
        labels={months.map(({ month }) => formatMonth(month))}
        series={[{ name: "late", values: months.map((month) => month.late_share), tone: 1 }]}
        formatValue={formatFinePercent}
        formatTick={formatPercent}
      />
      <BarList
        title="Buyers who gave only 1 or 2 stars, by arrival"
        bars={reviews.map(({ arrival, unhappy_share, orders }) => ({
          name: arrival,
          value: unhappy_share,
          note: `${formatNumber(orders)} reviews`,
        }))}
        formatValue={formatPercent}
      />
      {onTime && veryLate && (
        <p className="fine-print chart-note">
          The average score falls from {formatShort(onTime.average_score)} of 5 stars on time to{" "}
          {formatShort(veryLate.average_score)} when parcels are more than a week late.
        </p>
      )}
      <Section title="Where parcels are late most often" intro={`Every ${region} listed received at least 300 parcels.`}>
        <Table
          caption={`Late parcels by ${region}`}
          rows={regions}
          columns={[
            { header: toSentenceCase(region), cell: (row) => row.name },
            { header: "Parcels", cell: (row) => formatNumber(row.orders), numeric: true, minor: true },
            { header: "Late", cell: (row) => formatPercent(row.late_share), numeric: true },
            { header: "Typical days", cell: (row) => formatNumber(row.median_days), numeric: true },
          ]}
        />
      </Section>
      {factors.length > 0 && <LateFactors factors={factors} />}
    </>
  );
}
