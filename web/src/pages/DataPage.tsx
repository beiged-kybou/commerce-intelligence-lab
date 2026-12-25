/** Where the figures come from, what was left out and what each term means. */

import { Section } from "../components/Section";
import { Table } from "../components/Table";
import { useSnapshot } from "../lib/data";
import { formatFullDay, formatNumber, formatPercent, moneyFormat } from "../lib/format";

const EXCLUSION_REASONS: Record<string, string> = {
  repeated_between_sheets: "Repeated in the second sheet of the source file",
  duplicate_line: "Exact copy of another line",
  not_a_product: "Postage, fees, vouchers and corrections",
  stock_correction: "Stock corrections without a sale",
  no_price: "No price",
  invalid_return: "Return with a positive quantity",
  outside_full_period: "Outside the days that the source covers fully",
  order_not_a_sale: "Draft, cancelled or returned order",
};

const DEFINITIONS = [
  ["Order", "A distinct order number with at least one sold line. Returns are not orders."],
  ["Gross sales", "Value of sold lines after discounts, without postage and fees."],
  ["Net sales", "Gross sales minus the value of returned or cancelled lines, on the day of the return."],
  ["Average order", "Gross sales divided by orders."],
  ["Known customer", "A customer with an id in the source. Orders without one count as sales but belong to nobody."],
  ["Customer groups", "Customers are scored from 1 to 5 on how recently and how often they ordered. Equal customers get equal scores."],
  ["Complete month", "A month that the data covers from its first to its last day. Charts leave out other months."],
  ["Share missed", "All forecast misses added up, divided by all sales or orders of the same days (WAPE)."],
] as const;

export function DataPage() {
  const { dataset, citation } = useSnapshot();
  const { quality } = dataset;
  const money = moneyFormat(dataset.currency);
  return (
    <>
      <h1 className="headline">
        {formatPercent(quality.accepted_lines / quality.source_lines)} of {formatNumber(quality.source_lines)} lines count.
      </h1>
      <p className="lead">
        {quality.lines_without_customer === 0
          ? "Every one of them names its customer."
          : `${formatPercent(quality.lines_without_customer)} of them name no customer. They carry ${formatPercent(quality.sales_without_customer)} of net sales, which customer figures cannot include.`}
      </p>
      {quality.exclusions.length > 0 && (
        <Section title="Left out" intro="Every line has one reason. Nothing is dropped silently.">
          <Table
            caption="Lines left out"
            rows={quality.exclusions}
            columns={[
              { header: "Reason", cell: (row) => EXCLUSION_REASONS[row.reason] ?? row.reason },
              { header: "Lines", cell: (row) => formatNumber(row.lines), numeric: true },
              { header: "Value", cell: (row) => money(row.amount), numeric: true },
            ]}
          />
        </Section>
      )}
      <Section title="Source">
        <dl className="facts">
          <dt>Dataset</dt>
          <dd><a href={dataset.source_uri}>{dataset.title}</a></dd>
          <dt>Licence</dt>
          <dd>{dataset.license}</dd>
          <dt>Citation</dt>
          <dd>{citation}</dd>
          <dt>Period</dt>
          <dd>{formatFullDay(dataset.first_order_date)} to {formatFullDay(dataset.last_order_date)}</dd>
          <dt>File checksum</dt>
          <dd>{dataset.file_sha256}</dd>
        </dl>
      </Section>
      <Section title="What the terms mean">
        <dl className="facts">
          {DEFINITIONS.map(([term, meaning]) => (
            <div key={term} style={{ display: "contents" }}>
              <dt>{term}</dt>
              <dd>{meaning}</dd>
            </div>
          ))}
        </dl>
      </Section>
    </>
  );
}
