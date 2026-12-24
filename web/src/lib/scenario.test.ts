/** The page and the pipeline must agree on every prepared scenario. */
import { readFileSync } from "node:fs";

import { expect, test } from "vitest";

import { breakEvenDemand, salesEffect } from "./scenario";
import type { Snapshot } from "./types";

const snapshot = JSON.parse(readFileSync("public/results/online_retail_ii.json", "utf-8")) as Snapshot;

test.each(snapshot.scenarios)("$scenario.title", ({ scenario, change, break_even_demand }) => {
  const assumptions = {
    priceChange: scenario.price_change,
    demandMultiplier: scenario.demand_multiplier,
    availableShare: scenario.available_share,
  };
  expect(salesEffect(assumptions) - 1).toBeCloseTo(change, 3);
  expect(breakEvenDemand(assumptions)).toBeCloseTo(break_even_demand!, 3);
});
