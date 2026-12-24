/** Turns raw values into text for people. */

const LOCALE = "en-GB";
const CURRENCY_SIGNS: Record<string, string> = { GBP: "£", BDT: "৳", BRL: "R$" };

const wholeNumber = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 0 });
const shortNumber = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 1 });
const compactNumber = new Intl.NumberFormat(LOCALE, { notation: "compact", maximumFractionDigits: 1 });
const percent = new Intl.NumberFormat(LOCALE, { style: "percent", maximumFractionDigits: 0 });
const finePercent = new Intl.NumberFormat(LOCALE, { style: "percent", maximumFractionDigits: 1 });
// Days carry no time, so they are read and written in the same zone.
const dayMonth = new Intl.DateTimeFormat(LOCALE, { day: "numeric", month: "short", timeZone: "UTC" });
const fullDay = new Intl.DateTimeFormat(LOCALE, { dateStyle: "long", timeZone: "UTC" });
const monthYear = new Intl.DateTimeFormat(LOCALE, { month: "short", year: "numeric", timeZone: "UTC" });

/** 1234.5 -> "1,235" */
export const formatNumber = (value: number): string => wholeNumber.format(value);
/** 2.345 -> "2.3" */
export const formatShort = (value: number): string => shortNumber.format(value);
/** 12900 -> "12.9K", 24200000000 -> "24.2bn". Fixed case, because browsers disagree on it. */
export const formatCompact = (value: number): string =>
  compactNumber.format(value).toUpperCase().replace("BN", "bn");
/** 0.42 -> "42%" */
export const formatPercent = (value: number): string => percent.format(value);
/** 0.3352 -> "33.5%" */
export const formatFinePercent = (value: number): string => finePercent.format(value);
/** "2011-12-09" -> "9 Dec" */
export const formatDay = (iso: string): string => dayMonth.format(new Date(iso));
/** "2011-12-09" -> "9 December 2011" */
export const formatFullDay = (iso: string): string => fullDay.format(new Date(iso));
/** "2011-12-01" -> "Dec 2011" */
export const formatMonth = (iso: string): string => monthYear.format(new Date(iso));

/** Returns a function that writes money in one currency: "£1,235" or "£18.9M". */
export function moneyFormat(currency: string, compact = false): (amount: number) => string {
  const sign = CURRENCY_SIGNS[currency] ?? `${currency} `;
  const write = compact ? formatCompact : formatNumber;
  return (amount) => `${amount < 0 ? "−" : ""}${sign}${write(Math.abs(amount))}`;
}

/** 0.035 -> "+3.5%" */
export function formatChange(share: number): string {
  return `${share > 0 ? "+" : ""}${formatFinePercent(share).replace("-", "−")}`;
}

/** 0.25 -> "25% more", -0.1 -> "10% fewer" */
export function formatMoreOrFewer(share: number): string {
  return `${formatFinePercent(Math.abs(share))} ${share < 0 ? "fewer" : "more"}`;
}

/** "WHITE HANGING HEART" -> "White hanging heart" */
export function toSentenceCase(text: string): string {
  const clean = text.replace(/\s+/g, " ").toLowerCase();
  return clean.charAt(0).toUpperCase() + clean.slice(1);
}
