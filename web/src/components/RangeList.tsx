/** Ranked shares, each drawn as a point on the range in which the true value probably lies. */

import type { CSSProperties } from "react";

import { formatFinePercent, formatPercent } from "../lib/format";

export interface Range {
  name: string;
  value: number;
  low: number;
  high: number;
  /** Extra words shown after the name, such as a count. */
  note?: string;
}

export function RangeList({ ranges }: { ranges: Range[] }) {
  const largest = Math.max(...ranges.map(({ high }) => high));
  return (
    <ul className="bars">
      {ranges.map(({ name, value, low, high, note }) => {
        const place = { "--value": value / largest, "--low": low / largest, "--high": high / largest };
        return (
          <li key={name}>
            <span className="bar-name">
              {name} {note && <small>{note}</small>}
            </span>
            <span className="range-row">
              <span className="range" style={place as CSSProperties} />
              <span>
                <strong>{formatFinePercent(value)}</strong>{" "}
                <small>
                  {formatPercent(low)} to {formatPercent(high)}
                </small>
              </span>
            </span>
          </li>
        );
      })}
    </ul>
  );
}
