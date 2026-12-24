/** The picture must not misstate the figures. */
import { expect, test } from "vitest";

import { plantTrees } from "./groveDrawing";

test("twice the sales gives twice the tree", () => {
  const [small, large] = plantTrees([500, 1000], 200);
  expect(large!.height).toBe(2 * small!.height);
});

test("narrow screens keep the latest months and stay inside the picture", () => {
  const trees = plantTrees([1000, ...Array<number>(23).fill(10)], 88);
  expect(trees).toHaveLength(12);
  expect(trees.at(-1)!.x + trees.at(-1)!.crown).toBeLessThanOrEqual(88);
});
