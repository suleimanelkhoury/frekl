/**
 * Budget list helpers — derivations shared by several pages.
 *
 * The backend returns budgets sorted by (year, month) ascending, so the
 * "latest" budget is the last entry. Several pages (calculator, charts,
 * dashboard) auto-select it, and two clone flows roll over into the
 * next month — both rules live here once.
 */

import type { Budget } from '../types';

/**
 * The chronologically latest budget, or undefined for an empty list.
 * Relies on the list being sorted ascending (the API's ordering).
 */
export function latestBudget(budgets: Budget[] | undefined): Budget | undefined {
  return budgets?.[budgets.length - 1];
}

/** The month/year of the month after the given one (December rolls over). */
export function nextMonthYear(
  month: number,
  year: number,
): { month: number; year: number } {
  return month === 12
    ? { month: 1, year: year + 1 }
    : { month: month + 1, year };
}
