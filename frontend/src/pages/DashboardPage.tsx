/**
 * Dashboard Page — overview of all budgets.
 *
 * Year pills select the year; the selected year shows its money
 * snapshot (summary panel) directly above its budget cards — one
 * coherent block per year. Includes a button to create a new budget
 * and a button to import an Excel file.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { lazy, Suspense, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { budgetsApi } from '../api';
import { useTranslation } from 'react-i18next';
import { BudgetCard } from '../components/BudgetCard';
import { DashboardSummary } from '../components/DashboardSummary';
import { ErrorBanner } from '../components/ErrorBanner';
import { Spinner } from '../components/Spinner';
import { apiErrorMessage } from '../utils/apiError';
import { emptyBudgetDraft } from '../utils/budgetForm';
import { latestBudget } from '../utils/budgets';
import { invalidateGlobalBudgetData, queryKeys } from '../utils/queryKeys';
import {
  emptyStateClass,
  fieldInputClass,
  fieldLabelClass,
  neutralButtonClass,
  panelCardClass,
  pillButtonClass,
  primaryButtonClass,
} from '../utils/ui';
import type { PrefillStrategy } from '../types';
import { UploadIcon } from '../components/Icons';

// Lazy: SheetJS (xlsx) is ~380 kB and only needed once the user
// actually opens the import dialog.
const ExcelImportModal = lazy(() =>
  import('../components/ExcelImportModal').then((m) => ({
    default: m.ExcelImportModal,
  })),
);

export function DashboardPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [showImportModal, setShowImportModal] = useState(false);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newBudget, setNewBudget] = useState(emptyBudgetDraft);
  // Prefill source for the new budget's SOLL rows ("average" = actual
  // spending of the last up to three budgets, "last" = previous plan).
  // Falls back to "none" while no earlier budget exists for the target
  // month — see hasEarlier below.
  const [prefill, setPrefill] = useState<PrefillStrategy>('average');
  // Selected year for the combined summary + cards block (null =
  // automatic: the current year if it has budgets, else the newest)
  const [selectedYear, setSelectedYear] = useState<number | null>(null);

  const { data: budgets, isLoading } = useQuery({
    queryKey: queryKeys.budgets,
    queryFn: budgetsApi.list,
  });

  // Budget creation/import affects every derived view, so all related
  // caches are invalidated together (see queryKeys.ts).
  const invalidateBudgetQueries = () => invalidateGlobalBudgetData(queryClient);

  const createMutation = useMutation({
    mutationFn: budgetsApi.create,
    onSuccess: (budget) => {
      invalidateBudgetQueries();
      setShowCreateForm(false);
      setNewBudget(emptyBudgetDraft());
      navigate(`/budgets/${budget.id}`);
    },
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate({ ...newBudget, prefill: effectivePrefill });
  };

  const handleImportSuccess = (budgetId: number) => {
    invalidateBudgetQueries();
    setShowImportModal(false);
    navigate(`/budgets/${budgetId}`);
  };

  if (isLoading) {
    return <Spinner />;
  }

  // ── Year selection ──────────────────────────
  // Years with budgets, newest first. The current year is the default
  // when it has budgets, otherwise the newest one.
  const now = new Date();
  const years = [...new Set((budgets ?? []).map((b) => b.year))].sort(
    (a, b) => b - a,
  );
  const activeYear =
    selectedYear ??
    (years.includes(now.getFullYear()) ? now.getFullYear() : years[0]);
  const activeBudgets = (budgets ?? [])
    .filter((b) => b.year === activeYear)
    .sort((a, b) => b.month - a.month); // newest month first

  // ── Prefill availability ────────────────────
  // The create form can draft SOLL rows from history only if some
  // budget exists strictly before the target month/year.
  const hasEarlier = (budgets ?? []).some(
    (b) =>
      b.year < newBudget.year ||
      (b.year === newBudget.year && b.month < newBudget.month),
  );
  const effectivePrefill: PrefillStrategy = hasEarlier ? prefill : 'none';

  // One budget per month: months already taken in the chosen year are
  // disabled in the picker. The backend enforces the same rule (409).
  const existingMonths = new Set(
    (budgets ?? [])
      .filter((b) => b.year === newBudget.year)
      .map((b) => b.month),
  );

  // ── Current/latest budget ───────────────────
  // This month's budget if one exists, otherwise the most recent one.
  // The backend returns budgets sorted by (year, month) ascending, so
  // the last element is the latest.
  const currentBudget = budgets
    ? (budgets.find(
        (b) => b.month === now.getMonth() + 1 && b.year === now.getFullYear(),
      ) ?? latestBudget(budgets))
    : undefined;

  return (
    <div>
      {/* ── Year pills + actions, one top row — same first-element
             geometry as the Charts tabs (mb-6 below the search bar) ── */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        {years.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {years.map((year) => (
              <button
                key={year}
                type="button"
                onClick={() => setSelectedYear(year)}
                className={pillButtonClass(year === activeYear)}
              >
                {year}
              </button>
            ))}
          </div>
        )}
        <div className="ml-auto flex flex-1 gap-3 sm:flex-none">
          <button
            onClick={() => setShowImportModal(true)}
            className={`${neutralButtonClass} inline-flex flex-1 items-center justify-center gap-2 sm:flex-none`}
          >
            <UploadIcon size={14} /> {t('dashboard.actions.importExcel')}
          </button>
          <button
            onClick={() => {
              createMutation.reset();
              setShowCreateForm(true);
            }}
            className={`flex-1 ${primaryButtonClass} sm:flex-none`}
          >
            {t('dashboard.actions.newBudget')}
          </button>
        </div>
      </div>

      {/* ── Create budget form ────────────────── */}
      {showCreateForm && (
        <div className={`${panelCardClass} mb-6`}>
          <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-white">
            {t('dashboard.create.heading')}
          </h2>
          <ErrorBanner
            message={
              createMutation.error
                ? apiErrorMessage(createMutation.error)
                : null
            }
            className="mb-4"
          />
          <form onSubmit={handleCreate} className="flex flex-wrap gap-4">
            <div className="min-w-24 flex-1">
              <label className={fieldLabelClass}>
                {t('dashboard.create.monthLabel')}
              </label>
              <select
                value={newBudget.month}
                onChange={(e) =>
                  setNewBudget({
                    ...newBudget,
                    month: parseInt(e.target.value),
                  })
                }
                className={`w-full ${fieldInputClass}`}
              >
                {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
                  <option key={m} value={m} disabled={existingMonths.has(m)}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
            <div className="min-w-24 flex-1">
              <label className={fieldLabelClass}>
                {t('dashboard.create.yearLabel')}
              </label>
              <input
                type="number"
                value={newBudget.year}
                onChange={(e) =>
                  setNewBudget({ ...newBudget, year: parseInt(e.target.value) })
                }
                min="2000"
                max="2100"
                className={`w-full ${fieldInputClass}`}
              />
            </div>
            <div className="min-w-24 flex-1">
              <label className={fieldLabelClass}>
                {t('dashboard.create.prefillLabel')}
              </label>
              <select
                value={effectivePrefill}
                onChange={(e) => setPrefill(e.target.value as PrefillStrategy)}
                className={`w-full ${fieldInputClass}`}
              >
                <option value="average" disabled={!hasEarlier}>
                  {t('dashboard.create.prefillAverage')}
                </option>
                <option value="last" disabled={!hasEarlier}>
                  {t('dashboard.create.prefillLast')}
                </option>
                <option value="none">
                  {t('dashboard.create.prefillNone')}
                </option>
              </select>
            </div>
            <div className="flex w-full gap-2 sm:w-auto">
              <button
                type="submit"
                disabled={createMutation.isPending}
                className={`flex-1 ${primaryButtonClass} sm:flex-none`}
              >
                {createMutation.isPending
                  ? t('dashboard.create.submitting')
                  : t('dashboard.create.submit')}
              </button>
              <button
                type="button"
                onClick={() => setShowCreateForm(false)}
                className={`flex-1 ${neutralButtonClass} sm:flex-none`}
              >
                {t('common.actions.cancel')}
              </button>
            </div>
            <p className="w-full text-xs text-gray-500 dark:text-gray-500">
              {hasEarlier
                ? t('dashboard.create.prefillHint')
                : t('dashboard.create.prefillUnavailable')}
            </p>
          </form>
        </div>
      )}

      {/* ── Year pills + combined summary & cards ── */}
      {years.length > 0 ? (
        <>
          {/* Year snapshot + this year's cards, one block */}
          <DashboardSummary year={activeYear} />
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {activeBudgets.map((budget) => (
              <BudgetCard
                key={budget.id}
                budget={budget}
                isCurrent={budget.id === currentBudget?.id}
              />
            ))}
          </div>
        </>
      ) : (
        <div className={emptyStateClass}>
          <p className="text-gray-500 dark:text-gray-500">
            {t('dashboard.archive.empty')}
          </p>
        </div>
      )}

      {/* ── Import modal (mounted only while open, so the xlsx chunk
             loads on first use) ──────────────────── */}
      {showImportModal && (
        <Suspense fallback={null}>
          <ExcelImportModal
            isOpen
            onClose={() => setShowImportModal(false)}
            onSuccess={handleImportSuccess}
          />
        </Suspense>
      )}
    </div>
  );
}
