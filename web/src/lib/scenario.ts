/** Arithmetic of the scenario page. It mirrors `simulate` in intel_lab/analysis/scenarios.py. */

export interface Assumptions {
  priceChange: number;
  demandMultiplier: number;
  availableShare: number;
}

/** Returns what sales are multiplied by under the assumptions. */
export function salesEffect({ priceChange, demandMultiplier, availableShare }: Assumptions): number {
  return (1 + priceChange) * demandMultiplier * availableShare;
}

/** Returns the demand that would leave sales unchanged, or nothing if none could. */
export function breakEvenDemand({ priceChange, availableShare }: Assumptions): number | null {
  const effect = (1 + priceChange) * availableShare;
  return effect > 0 ? 1 / effect : null;
}
