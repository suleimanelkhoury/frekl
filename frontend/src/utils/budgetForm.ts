/**
 * Budget form helpers — shared default-state factories.
 *
 * Several pages manage "create budget" / "clone budget" forms with the same
 * initial shape. These factories keep the defaults (including "now"-based
 * month/year) in one place.
 *
 * Budgets have no stored title — the display name derives from the
 * month and year, so a draft is just month/year.
 */

export interface BudgetDraft {
  month: number;
  year: number;
}

/** A blank budget draft pre-filled with the current month/year. */
export function emptyBudgetDraft(): BudgetDraft {
  return {
    month: new Date().getMonth() + 1,
    year: new Date().getFullYear(),
  };
}
