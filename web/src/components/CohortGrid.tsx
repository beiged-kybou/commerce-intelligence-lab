/** Shows how many customers of each first month came back later. */

import { formatMonth, formatNumber, formatPercent } from "../lib/format";
import type { Cohort } from "../lib/types";

/** Share of returning customers that gets the strongest colour. */
const STRONGEST_SHARE = 0.5;
/** Strongest mix, in percent, that still leaves the numbers readable. */
const STRONGEST_MIX = 55;

const mix = (share: number) => Math.min(1, share / STRONGEST_SHARE) * STRONGEST_MIX;

export function CohortGrid({ cohorts }: { cohorts: Cohort[] }) {
  const laterMonths = Math.max(...cohorts.map(({ retention }) => retention.length)) - 1;
  const months = Array.from({ length: laterMonths }, (_, index) => index + 1);
  return (
    <div className="scroll-area" tabIndex={0} role="group" aria-label="Returning customers by first month">
      <table className="cohorts">
        <thead>
          <tr>
            <th scope="col">First order</th>
            <th scope="col">Customers</th>
            {months.map((month) => (
              <th key={month} scope="col">{month}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {cohorts.map(({ month, customers, retention }) => (
            <tr key={month}>
              <th scope="row">{formatMonth(month)}</th>
              <th className="numeric">{formatNumber(customers)}</th>
              {retention.slice(1).map((share, index) => (
                <td
                  key={index}
                  style={{ "--strength": mix(share) } as React.CSSProperties}
                  title={`${formatPercent(share)} ordered again ${index + 1} months later`}
                >
                  {Math.round(share * 100)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
