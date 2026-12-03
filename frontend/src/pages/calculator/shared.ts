/**
 * Calculator money logic — the pure, UI-free part of the calculator
 * page: rounding helpers, the round-up rule, and the types shared by
 * the commit path and the live preview.
 *
 * Everything here is a verbatim extraction from the former single-file
 * CalculatorPage; the expression evaluator itself lives in
 * utils/calculator.ts.
 */

import type { BudgetDetail, ExpenseItem, Income } from '../../types';
import { toNumber } from '../../utils/format';

export type Op = '+' | '-' | '*' | '/';

/** Round to 2 decimals to avoid float drift from repeated additions. */
export const round2 = (v: number) => Math.round(v * 100) / 100;

/** Round up to the next full euro — whole euros still go up by one
 * (14.51 → 15.00, 3.00 → 4.00). The +1e-9 guards against float noise
 * just below a whole euro (e.g. 14.999999999). */
export const roundUpToEuro = (v: number) => Math.floor(v + 1e-9) + 1;

/** The round-up beneficiary row: either the user's configured target
 * (Settings → Round-up, a category/row name pair matched against the
 * active budget) or the built-in default — the "MSCI World" row in the
 * investments category (the legacy German category name is accepted
 * for older data). Matched case-insensitively; the round-up difference
 * is added there automatically. */
const DEFAULT_ROUND_UP_CATEGORY = 'investments';
const DEFAULT_ROUND_UP_CATEGORY_LEGACY = 'investitionen';
const DEFAULT_ROUND_UP_ROW_LABEL = 'msci world';

export interface RoundUpTarget {
  category_name: string;
  row_label: string;
}

export function findRoundUpRow(
  budget: BudgetDetail,
  roundUpTarget?: RoundUpTarget | null,
): ExpenseItem | null {
  const lowered = (name: string) => name.trim().toLowerCase();
  const categoryNames = roundUpTarget
    ? [lowered(roundUpTarget.category_name)]
    : [DEFAULT_ROUND_UP_CATEGORY, DEFAULT_ROUND_UP_CATEGORY_LEGACY];
  const rowLabel = roundUpTarget
    ? lowered(roundUpTarget.row_label)
    : DEFAULT_ROUND_UP_ROW_LABEL;
  const category = budget.categories.find((c) =>
    categoryNames.includes(lowered(c.name)),
  );
  return category?.items.find((i) => lowered(i.label) === rowLabel) ?? null;
}

/** Total round-up of every number typed into `expr`: each number is
 * rounded up to the next full euro (1 → 1.00, 0.5 → 0.50, 14.51 →
 * 0.49) and the differences are summed. */
export function typedRoundUpDiff(expr: string): number {
  let total = 0;
  for (const match of expr.matchAll(/\d+(\.\d+)?/g)) {
    const n = Number(match[0]);
    total += roundUpToEuro(n) - n;
  }
  return round2(total);
}

/** Format a number as the backend's 2-decimal decimal string
 * ("1234.56" — the wire format for SOLL/IST amounts). */
export const decimalString = (v: number) => round2(v).toFixed(2);

export const OP_SYMBOL: Record<Op, string> = {
  '+': '+',
  '-': '−',
  '*': '×',
  '/': '÷',
};

/** The row the calculator operates on: an expense item or an income. */
export type Target =
  { kind: 'item'; item: ExpenseItem } | { kind: 'income'; income: Income };

/** The outcome of the round-up rule, shared by the commit path and the
 * live preview line (they must never disagree about what Enter does). */
export interface RoundUpOutcome {
  /** Amount applied to the working row (exact unless rounded up). */
  applied: number;
  /** Summed round-up of the typed numbers (when the MSCI row gets it). */
  roundDiff: number | null;
  /** The MSCI World row receiving the round-up difference, if any. */
  msci: ExpenseItem | null;
  /** The MSCI row's new value after the commit (null = untouched). */
  extraAmount: number | null;
  /** True when the working row itself gets the rounded-up total. */
  roundedUp: boolean;
  /** +1 adds the round-ups, −1 removes them, 0 = ×/÷ (no round-up). */
  direction: number;
}

/**
 * Apply the round-up rule to a pending commit.
 *
 * With the toggle on: the working row keeps the exact amount and the
 * round-ups of every typed number (1 → 1.00, 0.5 → 0.50, …) go to the
 * "MSCI World" row in the investments category — added on add/replace, removed
 * again on subtract. × and ÷ don't touch MSCI World. If the row doesn't
 * exist (or the working row IS MSCI World), the rounded total lands on
 * the working row instead.
 */
export function resolveRoundUp(
  budget: BudgetDetail,
  target: Target,
  field: 'ist' | 'soll',
  op: Op | null,
  input: string,
  roundUp: boolean,
  rawAmount: number,
  roundUpTarget?: RoundUpTarget | null,
): RoundUpOutcome {
  const outcome: RoundUpOutcome = {
    applied: rawAmount,
    roundDiff: null,
    msci: null,
    extraAmount: null,
    roundedUp: false,
    direction: 0,
  };
  if (!roundUp) return outcome;

  const msci = findRoundUpRow(budget, roundUpTarget);
  const isSelf = target.kind === 'item' && msci?.id === target.item.id;
  const diff = typedRoundUpDiff(input);
  const direction = op === '-' ? -1 : op === null || op === '+' ? 1 : 0;
  outcome.direction = direction;
  if (direction === 0) return outcome;

  if (msci && !isSelf) {
    const msciPrevious =
      field === 'ist'
        ? toNumber(msci.actual_cost)
        : toNumber(msci.projected_cost);
    outcome.msci = msci;
    outcome.roundDiff = diff;
    outcome.extraAmount = round2(msciPrevious + direction * diff);
  } else {
    outcome.applied = roundUpToEuro(rawAmount);
    outcome.roundedUp = true;
  }
  return outcome;
}
