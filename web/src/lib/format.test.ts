/** Text for people. */
import { expect, test } from "vitest";

import { formatChange, formatDay, formatMoreOrFewer, moneyFormat, toSentenceCase } from "./format";

test("money shows its sign and size", () => {
  expect(moneyFormat("GBP")(-1234.6)).toBe("−£1,235");
  expect(moneyFormat("GBP", true)(18_927_399)).toBe("£18.9M");
  expect(moneyFormat("USD")(5)).toBe("USD 5");
});

test("changes always show their direction", () => {
  expect([formatChange(0.035), formatChange(-0.2)]).toEqual(["+3.5%", "−20%"]);
  expect([formatMoreOrFewer(0.25), formatMoreOrFewer(-0.1)]).toEqual(["25% more", "10% fewer"]);
});

test("days do not shift with the reader's time zone", () => {
  expect(formatDay("2011-12-09")).toBe("9 Dec");
});

test("shouting product names calm down", () => {
  expect(toSentenceCase("RED  HARMONICA IN BOX")).toBe("Red harmonica in box");
});
