/** Official figures on card payments in Bangladesh, apart from any dataset. */

import { BarList } from "../components/BarList";
import { LineChart } from "../components/LineChart";
import { Section } from "../components/Section";
import { useCardPayments } from "../lib/data";
import { formatCompact, formatFullDay, formatMonth, formatNumber, formatPercent, moneyFormat } from "../lib/format";
import type { CardPayments } from "../lib/types";

const MILLION = 1_000_000;
const MONTHS_PER_YEAR = 12;
const taka = moneyFormat("BDT");
const shortTaka = moneyFormat("BDT", true);

/** Says how online payments in the latest month compare with a year earlier, if that month is known. */
function yearChange(months: CardPayments["months"]): string {
  const latest = months.at(-1)!.online.amount;
  const earlier = months.at(-1 - MONTHS_PER_YEAR)?.online.amount;
  if (!earlier) return "";
  const change = latest / earlier - 1;
  return ` Online payments were ${formatPercent(Math.abs(change))} ${change < 0 ? "less" : "more"} than a year earlier. Inflation is part of that.`;
}

export function BangladeshPage() {
  const { data, error } = useCardPayments();
  if (error) return <p className="empty">{error.message}</p>;
  if (!data) return null;
  const { months, source } = data;
  const latest = months.at(-1)!;
  const { online, shops, atm, cash_recyclers: recyclers } = latest;
  const ways = [
    { name: "Cash machines", ...atm },
    { name: "Machines that also take in cash", ...recyclers },
    { name: "Card in a shop", ...shops },
    { name: "Card online", ...online },
  ];

  return (
    <>
      <h1 className="headline">Cards in Bangladesh still mostly fetch cash.</h1>
      <p className="lead">
        In {formatMonth(latest.month)}, cards paid {shortTaka(online.amount * MILLION)} online and moved{" "}
        {shortTaka((atm.amount + recyclers.amount) * MILLION)} through cash machines.
        {yearChange(months)}
      </p>
      <LineChart
        title="Paid by card per month"
        labels={months.map(({ month }) => formatMonth(month))}
        series={[
          { name: "in shops", values: months.map((month) => month.shops.amount * MILLION), tone: 1 },
          { name: "online", values: months.map((month) => month.online.amount * MILLION), tone: 2 },
        ]}
        formatValue={shortTaka}
        formatTick={formatCompact}
      />
      <BarList
        title={`Where cards were used in ${formatMonth(latest.month)}`}
        bars={ways.map(({ name, amount, number }) => ({
          name,
          value: amount * MILLION,
          note: `${taka((amount * MILLION) / number)} each time`,
        }))}
        formatValue={shortTaka}
      />
      <Section title="What to keep in mind">
        <dl className="facts">
          <dt>Cards only</dt>
          <dd>bKash, Nagad and other mobile wallets are not in this table, and neither is cash on delivery. It is not all of online shopping.</dd>
          <dt>Prices</dt>
          <dd>Amounts are not adjusted for inflation.</dd>
          <dt>Context</dt>
          <dd>These are national figures. They say nothing about any shop on the other pages and are never mixed with them.</dd>
        </dl>
      </Section>
      <Section title="Source">
        <dl className="facts">
          <dt>Table</dt>
          <dd>
            <a href={source.source_uri}>{source.title}</a>, {source.place_in_source}
          </dd>
          <dt>Published by</dt>
          <dd>{source.publisher}</dd>
          <dt>Made on</dt>
          <dd>{formatFullDay(data.published_on)}, read on {formatFullDay(data.retrieved_on)}</dd>
          <dt>Coverage</dt>
          <dd>
            {formatNumber(months.length)} months. The bank replaces the file every month, and the lab keeps the older months.
          </dd>
        </dl>
      </Section>
    </>
  );
}
