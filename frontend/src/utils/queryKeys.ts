/**
 * Centralized React Query key factories and invalidation helpers.
 *
 * All query keys used across the app live here as magic-string-free factories.
 * The `invalidateBudgetData` helper is the single place that knows which
 * queries a budget-editing mutation must refresh — call it instead of
 * duplicating invalidateQueries calls in every mutation's onSuccess.
 */

import type { QueryClient } from '@tanstack/react-query';

export const queryKeys = {
  budgets: ['budgets'] as const,
  budget: {
    detail: (id: number) => ['budget', id] as const,
    summary: (id: number) => ['budget-summary', id] as const,
    chartData: (id: number) => ['chart-data', id] as const,
    categoryTrend: (category: string) => ['category-trend', category] as const,
  },
  comparison: ['budget-comparison'] as const,
  yearlyComparison: ['budget-comparison-yearly'] as const,
  topItems: ['top-items'] as const,
  itemHistory: (label: string) => ['item-history', label] as const,
  analysis: ['budget-analysis'] as const,
  recurring: ['recurring-items'] as const,
  investments: ['investments'] as const,
  goals: ['goals'] as const,
  yearlyGoals: ['yearly-goals'] as const,
  goalCategoryNames: ['goals', 'category-names'] as const,
  roundUpSetting: ['round-up-setting'] as const,
  roundUpRows: (category: string) => ['round-up-rows', category] as const,
  notifications: ['notifications'] as const,
  notificationsUnread: ['notifications', 'unread-count'] as const,
  // Row-label translations — two different shapes live behind this
  // feature, so their cache keys are siblings under one root. The root
  // stays useful as a bulk-invalidation prefix (e.g. after the inline
  // translate affordance saves a new translation). Sharing ONE key
  // between the two shapes made the Settings modal read the loader's
  // cached LabelTranslation[] and crash on the missing `kinds` field.
  labelTranslationsRoot: ['label-translations'] as const,
  labelTranslations: {
    /** The user's own translation rows (LabelTranslation[]) — fetched
     * once by LabelTranslationsLoader to feed the display cache. */
    list: ['label-translations', 'list'] as const,
    /** One row per distinct stored label (UsedLabel[]) — the Settings
     * translations editor. */
    used: ['label-translations', 'used'] as const,
  },
  search: (query: string) => ['search', query] as const,
};

/**
 * Invalidate every query that reflects a budget's edited data.
 *
 * Safe to call after any mutation that adds, updates, or deletes income,
 * categories, or expense items inside a budget.
 */
export function invalidateBudgetData(
  queryClient: QueryClient,
  budgetId: number,
): void {
  queryClient.invalidateQueries({
    queryKey: queryKeys.budget.detail(budgetId),
  });
  queryClient.invalidateQueries({
    queryKey: queryKeys.budget.summary(budgetId),
  });
}

/**
 * Invalidate every AGGREGATE view derived from the budget list —
 * call after budgets are created, cloned, deleted, or restored:
 * the list itself, the comparisons, and the derived recurring /
 * investments views.
 */
export function invalidateGlobalBudgetData(queryClient: QueryClient): void {
  for (const key of [
    queryKeys.budgets,
    queryKeys.comparison,
    queryKeys.yearlyComparison,
    queryKeys.recurring,
    queryKeys.investments,
  ]) {
    queryClient.invalidateQueries({ queryKey: key });
  }
}
