/** "What if" questions with assumptions that the reader controls. */

import { useState } from "react";

import { BarList } from "../components/BarList";
import { Choice } from "../components/Choice";
import { useSnapshot } from "../lib/data";
import { formatChange, formatFinePercent, formatMoreOrFewer, formatPercent, moneyFormat } from "../lib/format";
import { type Assumptions, breakEvenDemand, salesEffect } from "../lib/scenario";
import type { Scenario } from "../lib/types";

const SLIDERS: { name: keyof Assumptions; label: string; min: number; max: number; show: (value: number) => string }[] = [
  { name: "priceChange", label: "Price", min: -0.5, max: 0.5, show: (value) => (value ? formatChange(value) : "Unchanged") },
  { name: "demandMultiplier", label: "Items wanted", min: 0, max: 2, show: (value) => (value === 1 ? "Unchanged" : formatChange(value - 1)) },
  { name: "availableShare", label: "Range in stock", min: 0, max: 1, show: formatPercent },
];

/** Reads the assumptions of a prepared scenario. */
const assumptionsOf = ({ scenario }: Scenario): Assumptions => ({
  priceChange: scenario.price_change,
  demandMultiplier: scenario.demand_multiplier,
  availableShare: scenario.available_share,
});

/** Tells what demand would have to do for sales to stay the same. */
function breakEvenText(assumptions: Assumptions): string {
  const demand = breakEvenDemand(assumptions);
  if (demand === null) return "With nothing in stock, no demand can make up for it.";
  if (Math.abs(demand - 1) < 0.0005) return "Price and stock are unchanged, so sales follow demand.";
  return `Sales would stay the same if people wanted ${formatMoreOrFewer(demand - 1)} items.`;
}

/** The outcome as one sentence. */
function outcomeText(change: number): string {
  if (Math.abs(change) < 0.0005) return "Sales would stay the same.";
  return `Sales would ${change < 0 ? "fall" : "rise"} by ${formatFinePercent(Math.abs(change))}.`;
}

function Explorer({ report, currency }: { report: Scenario; currency: string }) {
  const [assumptions, setAssumptions] = useState(() => assumptionsOf(report));
  const effect = salesEffect(assumptions);
  const money = moneyFormat(currency);
  const { base, scenario } = report;

  return (
    <>
      <h1 className="headline" aria-live="polite">
        {outcomeText(effect - 1)}
      </h1>
      <p className="lead">
        {breakEvenText(assumptions)} {scenario.rationale}
      </p>
      <div className="sliders">
        {SLIDERS.map(({ name, label, min, max, show }) => (
          <label key={name} className="slider">
            {label}
            <output>{show(assumptions[name])}</output>
            <input
              type="range"
              min={min}
              max={max}
              step={0.01}
              value={assumptions[name]}
              onChange={(event) => setAssumptions({ ...assumptions, [name]: event.target.valueAsNumber })}
            />
          </label>
        ))}
      </div>
      <BarList
        title={`Simulated sales over ${scenario.duration_days} days`}
        bars={[
          { name: "As usual", value: base.expected, note: `${money(base.lower)} to ${money(base.upper)}` },
          { name: "With your assumptions", value: base.expected * effect, note: `${money(base.lower * effect)} to ${money(base.upper * effect)}` },
        ]}
        formatValue={money}
      />
      <p className="section fine-print">
        This is a simulation, not a forecast and not observed sales. “As usual” repeats weekdays drawn at random from the
        last eight weeks of data. The ranges hold eight of ten simulations. The assumptions are yours: the data does not
        show how buyers react to prices.
      </p>
    </>
  );
}

export function ScenariosPage() {
  const { dataset, scenarios } = useSnapshot();
  const [title, setTitle] = useState(scenarios[0]?.scenario.title);
  const report = scenarios.find(({ scenario }) => scenario.title === title);
  if (!report || !title) return <p className="empty">No scenario has run yet.</p>;
  return (
    <>
      <div className="scenario-choice">
        <Choice
          label="Start from"
          options={scenarios.map(({ scenario }) => ({ value: scenario.title, label: scenario.title }))}
          value={title}
          onChange={setTitle}
        />
      </div>
      <Explorer key={title} report={report} currency={dataset.currency} />
    </>
  );
}
