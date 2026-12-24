/** Arithmetic behind the charts, kept apart from drawing so it can be tested. */

const NICE_STEPS = [1, 2, 2.5, 5, 10];

/** Returns round axis values from zero to just above the largest value. */
export function niceTicks(largest: number, count = 4): number[] {
  if (largest <= 0) return [0, 1];
  const rough = largest / count;
  const magnitude = 10 ** Math.floor(Math.log10(rough));
  const step = magnitude * (NICE_STEPS.find((nice) => nice * magnitude >= rough) ?? 10);
  return Array.from({ length: Math.ceil(largest / step) + 1 }, (_, index) => index * step);
}

/** Picks about `count` evenly spread positions out of `length`, first one included. */
export function spreadPositions(length: number, count: number): number[] {
  const step = Math.max(1, Math.ceil(length / count));
  return Array.from({ length: Math.ceil(length / step) }, (_, index) => index * step);
}

/** A point on the plot, or nothing where a value is missing. */
type Place = { x: number; y: number } | null;

/** Builds an SVG path through the points, lifting the pen where a value is missing. */
export function linePath(points: Place[]): string {
  let penDown = false;
  return points
    .map((point) => {
      const command = penDown ? "L" : "M";
      penDown = point !== null;
      return point ? `${command}${point.x.toFixed(1)} ${point.y.toFixed(1)}` : "";
    })
    .join("");
}

/** Builds the outline of the area between two lines. */
export function bandPath(lower: Place[], upper: Place[]): string {
  const outline = [...upper, ...lower.toReversed()].filter((point) => point !== null);
  return outline.length ? `${linePath(outline)}Z` : "";
}
