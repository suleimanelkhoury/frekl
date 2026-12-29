/**
 * BudgetCard — card showing a budget summary on the dashboard.
 *
 * Displays the budget title, month/year, and quick stats (income, expenses,
 * balance). The stats come from the shared comparison query (one request
 * for the whole dashboard). Clicking the card navigates to the budget
 * detail page.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { memo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { budgetsApi } from '../api';
import { useTranslation, Trans } from 'react-i18next';
import { formatCurrency, formatMonthYear } from '../utils/format';
import { toNumber } from '../utils/format';
import { balanceColor } from '../utils/balance';
import { apiErrorMessage } from '../utils/apiError';
import { invalidateGlobalBudgetData, queryKeys } from '../utils/queryKeys';
import { ConfirmDialog } from './ConfirmDialog';
import { ErrorBanner } from './ErrorBanner';
import { ExportMenu } from './ExportMenu';
import { SeasonArt } from './SeasonArt';
import { useSeasonalArt } from '../hooks/useSeasonalArt';
import type { Budget } from '../types';
import { Trash2Icon } from './Icons';

// Memoized: typing in the dashboard's create/import forms re-renders
// the page; the cards' props (budget object, isCurrent) are unchanged,
// so memo keeps all card subtrees from re-rendering per keystroke.
export const BudgetCard = memo(function BudgetCard({
  budget,
  isCurrent = false,
}: {
  budget: Budget;
  isCurrent?: boolean;
}) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [seasonalArt] = useSeasonalArt();

  // Quick stats come from the shared comparison query — the same
  // single request that feeds the year snapshot panel above the cards
  // (DashboardSummary). One fetch for the whole dashboard instead of
  // one summary request per card.
  const { data: comparison } = useQuery({
    queryKey: queryKeys.comparison,
    queryFn: budgetsApi.compare,
  });
  const entry = comparison?.budgets.find((e) => e.budget_id === budget.id);

  // ── Clone quick action (current card only) ──
  // Clones this budget into the next month: projected (SOLL) amounts
  // are copied, actual (IST) amounts start at zero.
  const nextMonth = budget.month === 12 ? 1 : budget.month + 1;
  const nextYear = budget.month === 12 ? budget.year + 1 : budget.year;
  const nextTitle = formatMonthYear(nextMonth, nextYear);
  // One budget per month: if the next month already has one, the quick
  // clone has nowhere to go — the button is disabled (the API would
  // answer 409 anyway).
  const nextExists =
    comparison?.budgets.some(
      (e) => e.month === nextMonth && e.year === nextYear,
    ) ?? false;

  const cloneMutation = useMutation({
    mutationFn: () =>
      budgetsApi.clone(budget.id, {
        month: nextMonth,
        year: nextYear,
      }),
    onSuccess: (newBudget) => {
      invalidateGlobalBudgetData(queryClient);
      navigate(`/budgets/${newBudget.id}`);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => budgetsApi.delete(budget.id),
    onSuccess: () => {
      // Refresh every aggregate view (list, comparisons, recurring,
      // investments); the deleted card unmounts.
      invalidateGlobalBudgetData(queryClient);
    },
  });

  const balance = entry ? toNumber(entry.actual_balance) : 0;

  return (
    <div
      onClick={() => navigate(`/budgets/${budget.id}`)}
      className={`relative cursor-pointer overflow-hidden rounded-2xl border bg-white p-4 shadow-sm transition-colors hover:bg-gray-50 sm:p-5 dark:bg-gray-800 dark:hover:bg-gray-700 ${
        isCurrent
          ? 'border-brand-400 ring-1 ring-brand-400 dark:border-brand-500 dark:ring-brand-500'
          : 'border-gray-200 dark:border-gray-700'
      }`}
    >
      {/* ── Seasonal watermark (decorative, toggleable) ── */}
      {seasonalArt && <SeasonArt month={budget.month} />}

      {/* Header: the month is the budget's name (derived from
          month/year — there is no stored title) + actions */}
      <div className="relative mb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-base font-semibold text-gray-900 sm:text-lg dark:text-white">
            {formatMonthYear(budget.month, budget.year)}
          </h3>
          {isCurrent && (
            <span className="rounded-full bg-brand-100 px-2 py-0.5 text-xs font-semibold text-brand-700 dark:bg-brand-900 dark:text-brand-300">
              {t('dashboard.card.current')}
            </span>
          )}
        </div>
        <div className="flex items-center justify-between gap-2 sm:justify-end">
          {isCurrent && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                cloneMutation.mutate();
              }}
              disabled={cloneMutation.isPending || nextExists}
              className="rounded-md px-2 py-1 text-xs font-medium text-brand-600 transition-colors hover:bg-brand-50 dark:text-brand-400 dark:hover:bg-brand-950 disabled:opacity-50"
              title={t('dashboard.card.cloneTitle', { month: nextTitle })}
            >
              +
            </button>
          )}
          <ExportMenu budgetId={budget.id} variant="icon" />
          <button
            onClick={(e) => {
              e.stopPropagation();
              setShowDeleteConfirm(true);
            }}
            className="rounded-md p-1 text-gray-400 transition-colors hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-950 dark:hover:text-red-400"
            title={t('dashboard.card.deleteTitle')}
            aria-label={t('dashboard.card.deleteAriaLabel', {
              title: formatMonthYear(budget.month, budget.year),
            })}
          >
            <Trash2Icon size={16} />
          </button>
        </div>
      </div>

      {cloneMutation.error && (
        <div onClick={(e) => e.stopPropagation()}>
          <ErrorBanner
            message={apiErrorMessage(cloneMutation.error)}
            className="relative mb-4"
          />
        </div>
      )}

      <div className="relative grid grid-cols-2 gap-4 text-sm md:grid-cols-4">
        <div>
          <p className="text-gray-500 dark:text-gray-500">
            {t('dashboard.card.labels.gehalt')}
          </p>
          <p className="font-semibold text-gray-900 dark:text-gray-100">
            {entry ? formatCurrency(entry.total_actual_gehalt) : '—'}
          </p>
        </div>
        <div>
          <p className="text-gray-500 dark:text-gray-500">
            {t('dashboard.card.labels.extra')}
          </p>
          <p className="font-semibold text-gray-900 dark:text-gray-100">
            {entry ? formatCurrency(entry.total_actual_extra) : '—'}
          </p>
        </div>
        <div>
          <p className="text-gray-500 dark:text-gray-500">
            {t('dashboard.card.labels.expenses')}
          </p>
          <p className="font-semibold text-gray-900 dark:text-gray-100">
            {entry ? formatCurrency(entry.total_actual_expenses) : '—'}
          </p>
        </div>
        <div>
          <p className="text-gray-500 dark:text-gray-500">
            {t('dashboard.card.labels.balance')}
          </p>
          <p className={`font-semibold ${balanceColor(balance)}`}>
            {entry ? formatCurrency(entry.actual_balance) : '—'}
          </p>
        </div>
      </div>

      {/* ── Delete confirmation modal ─────────── */}
      {showDeleteConfirm && (
        <div onClick={(e) => e.stopPropagation()}>
          <ConfirmDialog
            title={t('dashboard.card.deleteConfirm.title')}
            message={
              <Trans
                i18nKey="dashboard.card.deleteConfirm.message"
                values={{ title: formatMonthYear(budget.month, budget.year) }}
                components={{ bold: <span className="font-semibold" /> }}
              />
            }
            confirmLabel={t('dashboard.card.deleteConfirm.confirmLabel')}
            isPending={deleteMutation.isPending}
            errorMessage={
              deleteMutation.isError
                ? t('dashboard.card.deleteConfirm.error')
                : null
            }
            onConfirm={() => deleteMutation.mutate()}
            onCancel={() => setShowDeleteConfirm(false)}
          />
        </div>
      )}
    </div>
  );
});
