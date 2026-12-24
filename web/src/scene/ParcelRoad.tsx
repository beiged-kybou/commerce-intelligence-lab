/** A road with one stop per moment of a delivery. A pixel van drives to the typical arrival. */

import type { CSSProperties } from "react";

import { formatShort } from "../lib/format";

interface Stop {
  day: number;
  label: string;
}

interface Props {
  stops: Stop[];
  /** The day on which the van parks. */
  arrival: number;
}

const PIXEL = 4;
// One letter per pixel; the colours come from the theme.
const VAN = [
  "wwwwwwwwww....",
  "wwwwwwwwwwaaa.",
  "wwppwwwwwwala.",
  "wwppwwwwwwalla",
  "aaaaaaaaaaaaaa",
  "adddaaaaaaddda",
  ".dgd......dgd.",
];
const COLORS: Record<string, string> = {
  w: "var(--scene-wall)",
  a: "var(--scene-awning)",
  l: "var(--scene-light)",
  p: "var(--scene-parcel)",
  d: "var(--scene-dark)",
  g: "var(--scene-ground)",
};

function Van() {
  return (
    <svg
      className="van"
      width={VAN[0]!.length * PIXEL}
      height={VAN.length * PIXEL}
      viewBox={`0 0 ${VAN[0]!.length} ${VAN.length}`}
      shapeRendering="crispEdges"
      aria-hidden="true"
    >
      {VAN.flatMap((row, y) =>
        [...row].map((letter, x) =>
          letter === "." ? null : <rect key={`${x}-${y}`} x={x} y={y} width={1} height={1} fill={COLORS[letter]} />,
        ),
      )}
    </svg>
  );
}

export function ParcelRoad({ stops, arrival }: Props) {
  const longest = Math.max(...stops.map(({ day }) => day));
  const place = (day: number) => ({ "--at": day / longest }) as CSSProperties;
  return (
    <figure className="road">
      <div className="road-line" style={place(arrival)}>
        <Van />
      </div>
      <ol>
        {stops.map(({ day, label }) => (
          <li key={label} style={place(day)}>
            <strong>{day === 0 ? "Start" : `Day ${formatShort(day)}`}</strong>
            <span>{label}</span>
          </li>
        ))}
      </ol>
    </figure>
  );
}
