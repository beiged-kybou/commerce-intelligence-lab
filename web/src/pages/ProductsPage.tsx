/** Which products carry sales, which are changing and which sell together. */

import { Section } from "../components/Section";
import { type Column, Table } from "../components/Table";
import { useSnapshot } from "../lib/data";
import { formatFinePercent, formatNumber, formatPercent, formatShort, moneyFormat, toSentenceCase } from "../lib/format";
import type { Mover, Product } from "../lib/types";

export function ProductsPage() {
  const { dataset, product_kind: kind, sales, products } = useSnapshot();
  if (!products) return <p className="empty">The product analysis has not run yet.</p>;
  const money = moneyFormat(dataset.currency);
  const kinds = kind === "category" ? "categories" : "products";
  const heading = toSentenceCase(kind);
  const moverColumns: Column<Mover>[] = [
    { header: heading, cell: (row) => toSentenceCase(row.name) },
    { header: "A year earlier", cell: (row) => money(row.earlier_sales), numeric: true, minor: true },
    { header: "Last 3 months", cell: (row) => money(row.recent_sales), numeric: true },
    { header: "Change", cell: (row) => money(row.change), numeric: true },
  ];

  const hasReturns = (sales?.totals.returns ?? 0) !== 0;
  const returned: Column<Product> = {
    header: "Returned",
    cell: (row) => formatFinePercent(row.return_rate),
    numeric: true,
  };

  return (
    <>
      <h1 className="headline">
        A fifth of the {kinds} brings {formatPercent(products.top_fifth_share)} of sales.
      </h1>
      <p className="lead">{kind === "category" && "This source names categories, not single products. "}
        The range has {formatNumber(products.products)} {kinds}. These sell the most.</p>
      <Section title="Best sellers">
        <Table
          caption="Best sellers"
          rows={products.top}
          columns={[
            { header: heading, cell: (row) => toSentenceCase(row.name) },
            { header: "Orders", cell: (row) => formatNumber(row.orders), numeric: true, minor: true },
            { header: "Net sales", cell: (row) => money(row.net_sales), numeric: true },
            { header: "Share", cell: (row) => formatFinePercent(row.sales_share), numeric: true, minor: true },
            ...(hasReturns ? [returned] : []),
          ]}
        />
      </Section>
      {products.growing.length > 0 && (
        <>
          <Section title="Growing" intro="The last three complete months against the same months a year earlier.">
            <Table caption="Growing products" rows={products.growing.slice(0, 6)} columns={moverColumns} />
          </Section>
          <Section title="Shrinking" intro="The same comparison from the other end. Check stock first: a product that ran out looks the same as one that lost its buyers.">
            <Table caption="Shrinking products" rows={products.shrinking.slice(0, 6)} columns={moverColumns} />
          </Section>
        </>
      )}
      {products.pairs.length > 0 && (
        <Section
          title="Bought together"
          intro="Pairs that appear in at least 1% of orders, by how much more often they meet than chance would bring. This shows habit. It does not prove that a bundle would sell more."
        >
          <Table
            caption="Products bought together"
            rows={products.pairs}
            columns={[
              { header: "Pair", cell: (row) => `${toSentenceCase(row.first)} and ${toSentenceCase(row.second).toLowerCase()}` },
              { header: "Orders with both", cell: (row) => formatFinePercent(row.support), numeric: true },
              { header: "Times more than chance", cell: (row) => formatShort(row.lift), numeric: true },
            ]}
          />
        </Section>
      )}
    </>
  );
}
