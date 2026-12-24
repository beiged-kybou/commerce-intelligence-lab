/** A line chart with a crosshair, arrow-key reading and a table of the same values. */

import { type KeyboardEvent, type PointerEvent, useLayoutEffect, useRef, useState } from "react";

import { bandPath, linePath, niceTicks, spreadPositions } from "./chartScale";

export interface Series {
  name: string;
  values: (number | null)[];
  /** Which series colour of the theme to use. */
  tone: 1 | 2;
  dashed?: boolean;
}

/** A shaded range, for example the uncertainty of a forecast. */
export interface Band {
  name: string;
  lower: (number | null)[];
  upper: (number | null)[];
}

interface Props {
  title: string;
  labels: string[];
  series: Series[];
  band?: Band;
  formatValue: (value: number) => string;
  formatTick: (value: number) => string;
}

const HEIGHT = 240;
const MARGIN = { top: 12, right: 8, bottom: 28, left: 52 };
const PIXELS_PER_LABEL = 90;

/** Follows the width of an element. */
function useWidth() {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(entry!.contentRect.width));
    observer.observe(ref.current!);
    return () => observer.disconnect();
  }, []);
  return { ref, width };
}

export function LineChart({ title, labels, series, band, formatValue, formatTick }: Props) {
  const { ref, width } = useWidth();
  const [active, setActive] = useState<number | null>(null);

  const shown = [...series.flatMap(({ values }) => values), ...(band?.upper ?? [])];
  const largest = Math.max(0, ...shown.map((value) => value ?? 0));
  const ticks = niceTicks(largest);
  const plotWidth = Math.max(0, width - MARGIN.left - MARGIN.right);
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const toX = (index: number) => MARGIN.left + (plotWidth * index) / Math.max(1, labels.length - 1);
  const toY = (value: number) => MARGIN.top + plotHeight * (1 - value / ticks.at(-1)!);

  /** Places the values that exist on the plot. */
  const place = (values: (number | null)[]) =>
    values.map((value, index) => (value === null ? null : { x: toX(index), y: toY(value) }));

  /** Snaps the crosshair to the label nearest the pointer. */
  function followPointer(event: PointerEvent<SVGSVGElement>) {
    const x = event.clientX - event.currentTarget.getBoundingClientRect().left - MARGIN.left;
    const index = Math.round((x / plotWidth) * (labels.length - 1));
    setActive(Math.min(labels.length - 1, Math.max(0, index)));
  }

  /** Lets the arrow keys walk along the chart. */
  function followKeys(event: KeyboardEvent) {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const start = active ?? (step > 0 ? -1 : labels.length);
    setActive(Math.min(labels.length - 1, Math.max(0, start + step)));
  }

  return (
    <figure className="chart">
      <figcaption>
        <h2>{title}</h2>
        {series.length > 1 && (
          <ul className="legend">
            {series.map(({ name, tone, dashed }) => (
              <li key={name} data-tone={tone} data-dashed={dashed}>
                {name}
              </li>
            ))}
            {band && <li data-band>{band.name}</li>}
          </ul>
        )}
      </figcaption>
      <div ref={ref} className="chart-plot">
        <svg
          width={width}
          height={HEIGHT}
          role="img"
          aria-label={`${title}. Use the left and right arrow keys to read values.`}
          tabIndex={0}
          onPointerMove={followPointer}
          onPointerLeave={() => setActive(null)}
          onKeyDown={followKeys}
          onBlur={() => setActive(null)}
        >
          {ticks.map((tick) => (
            <g key={tick}>
              <line className="grid" x1={MARGIN.left} x2={width - MARGIN.right} y1={toY(tick)} y2={toY(tick)} />
              <text x={MARGIN.left - 10} y={toY(tick)} dy="0.35em" textAnchor="end">
                {formatTick(tick)}
              </text>
            </g>
          ))}
          {spreadPositions(labels.length, plotWidth / PIXELS_PER_LABEL).map((index) => (
            <text key={index} x={toX(index)} y={HEIGHT - 6} textAnchor={index === 0 ? "start" : index === labels.length - 1 ? "end" : "middle"}>
              {labels[index]}
            </text>
          ))}
          {band && <path className="band" d={bandPath(place(band.lower), place(band.upper))} />}
          {series.map(({ name, values, tone, dashed }) => (
            <path
              key={name}
              className="line"
              data-tone={tone}
              data-dashed={dashed}
              d={linePath(place(values))}
            />
          ))}
          {active !== null && (
            <g>
              <line className="crosshair" x1={toX(active)} x2={toX(active)} y1={MARGIN.top} y2={MARGIN.top + plotHeight} />
              {series.map(({ name, values, tone }) => {
                const value = values[active] ?? null;
                return value !== null && <circle key={name} className="point" data-tone={tone} r={5} cx={toX(active)} cy={toY(value)} />;
              })}
            </g>
          )}
        </svg>
        {active !== null && (
          <div className="tooltip" role="status" style={{ left: toX(active) }} data-flip={toX(active) > width / 2}>
            <span>{labels[active]}</span>
            {series.map(({ name, values, tone }) => {
              const value = values[active] ?? null;
              return (
                value !== null && (
                  <p key={name} data-tone={tone}>
                    <strong>{formatValue(value)}</strong> {name}
                  </p>
                )
              );
            })}
            {band && band.lower[active] != null && (
              <p data-band>
                {formatValue(band.lower[active])} to {formatValue(band.upper[active]!)} {band.name}
              </p>
            )}
          </div>
        )}
      </div>
      <details className="chart-table">
        <summary>Show as a table</summary>
        <table>
          <thead>
            <tr>
              <th scope="col">Date</th>
              {series.map(({ name }) => <th key={name} scope="col" className="numeric">{name}</th>)}
            </tr>
          </thead>
          <tbody>
            {labels.map((label, index) => (
              <tr key={label}>
                <th scope="row">{label}</th>
                {series.map(({ name, values }) => {
                  const value = values[index] ?? null;
                  return <td key={name} className="numeric">{value === null ? "" : formatValue(value)}</td>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
