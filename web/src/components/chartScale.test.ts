/** Chart arithmetic. */
import { expect, test } from "vitest";

import { bandPath, linePath, niceTicks, spreadPositions } from "./chartScale";

test("ticks are round and cover the largest value", () => {
  expect(niceTicks(870)).toEqual([0, 250, 500, 750, 1000]);
  expect(niceTicks(0)).toEqual([0, 1]);
});

test("label positions are evenly spread", () => {
  expect(spreadPositions(30, 5)).toEqual([0, 6, 12, 18, 24]);
  expect(spreadPositions(3, 5)).toEqual([0, 1, 2]);
});

test("a missing value leaves a gap in the line", () => {
  expect(linePath([{ x: 0, y: 1 }, null, { x: 2, y: 3 }])).toBe("M0.0 1.0M2.0 3.0");
});

test("a band runs along the top and back along the bottom", () => {
  const lower = [null, { x: 1, y: 9 }, { x: 2, y: 8 }];
  const upper = [null, { x: 1, y: 3 }, { x: 2, y: 2 }];
  expect(bandPath(lower, upper)).toBe("M1.0 3.0L2.0 2.0L2.0 8.0L1.0 9.0Z");
});
