/**
 * Calculator Page — enter amounts into the active budget.
 *
 * Layout: the whole chosen budget (incomes, categories, items) on the
 * left two-thirds (BudgetOverview); the calculator (keypad, display)
 * in the right third (CalculatorPanel). Pick the row by clicking it in
 * the overview (expense items and income rows both work); the "＋" next
 * to a category — or the one in the Income section — opens an inline
 * name field; Enter creates the row there with 0/0 values, ready to be
 * filled in with the calculator. The IST/SOLL tag in the display picks
 * which of the
 * row's values is edited — that value becomes the calculator's first
 * argument: "+ 5" then Enter adds 5, "− 5" subtracts, "× 2" doubles it,
 * and typing a plain number then Enter replaces the value outright.
 * "=" evaluates in place so results can be committed step by step.
 * The "Round up" toggle keeps the applied amount exact on the working
 * row and adds the round-ups of every typed number (1 → 1.00, 0.5 →
 * 0.50) to the "MSCI World" row in the investments category — subtracting
 * removes them from there again (× and ÷ don't touch MSCI World). If
 * that row is missing (or is the working row itself), the rounded
 * total lands on the working row instead. Double-clicking a row
 * renames it (Enter saves, Escape cancels); the selected expense row
 * can be deleted with the "−" next to it (income rows can't be
 * deleted). Escape clears the calculator and, when it's already empty,
 * deselects the row; clicking any empty spot on the page also
 * deselects it. Under the budget selector, the page shows when the
 * active budget was last edited (backend `updated_at` stamp, bumped by
 * every mutating endpoint — budget rename, categories, rows, income,
 * amounts committed here). The overview column shows the budget's
 * balance above the Income section — grand totals from the summary
 * endpoint, refreshed after every committed amount.
 *
 * This module is the page shell: budget selection, data fetching, and
 * layout. The sub-components live in this folder (BudgetOverview,
 * CategoryOverviewCard, CalculatorRow, CalculatorPanel); the pure
 * money logic is in shared.ts.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { budgetsApi, expenseItemsApi, incomeApi, settingsApi } from '../../api';
import { ErrorBanner } from '../../components/ErrorBanner';
import { Spinner } from '../../components/Spinner';
import { latestBudget } from '../../utils/budgets';
import { apiErrorMessage } from '../../utils/apiError';
import {
  formatDateTime,
  formatMonthYear,
  formatRelativeTime,
} from '../../utils/format';
import { fieldInputClass, fieldLabelClass } from '../../utils/ui';
import { invalidateBudgetData, queryKeys } from '../../utils/queryKeys';
import { BudgetOverview } from './BudgetOverview';
import { CalculatorPanel } from './CalculatorPanel';

export function CalculatorPage() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  // ── Budget selection ─────────────────────────
  const [selectedBudgetId, setSelectedBudgetId] = useState<number | null>(null);
  const [selectedRow, setSelectedRow] = useState<string>('');
  // Category currently receiving a new row (via its "＋" button); the
  // row name is typed inline in that category's section. The Income
  // section's ＋ uses the same label state — only one inline input is
  // open at a time (opening one closes the other).
  const [newRowCategoryId, setNewRowCategoryId] = useState<number | ''>('');
  const [newIncomePending, setNewIncomePending] = useState(false);
  const [newRowLabel, setNewRowLabel] = useState('');
  const [createError, setCreateError] = useState<string | null>(null);

  const { data: budgets } = useQuery({
    queryKey: queryKeys.budgets,
    queryFn: budgetsApi.list,
  });
  // Auto-select the latest budget (the API list is sorted chronologically)
  const budgetId = selectedBudgetId ?? latestBudget(budgets)?.id ?? null;

  const { data: budget, isLoading: budgetLoading } = useQuery({
    queryKey: queryKeys.budget.detail(budgetId!),
    queryFn: () => budgetsApi.get(budgetId!),
    enabled: !!budgetId,
  });

  // The user's round-up target (Settings → Round-up); null = the
  // built-in MSCI World default. The calculator resolves the row it
  // lands on from this.
  const { data: roundUpSetting } = useQuery({
    queryKey: queryKeys.roundUpSetting,
    queryFn: settingsApi.getRoundUp,
  });

  // Grand totals for the active budget — the IST BALANCE block in the
  // calculator panel reads from this. invalidateBudgetData already
  // invalidates the summary after every mutation, so the balance is
  // fresh after every committed amount.
  const { data: summary } = useQuery({
    queryKey: queryKeys.budget.summary(budgetId!),
    queryFn: () => budgetsApi.getSummary(budgetId!),
    enabled: !!budgetId,
  });

  // New rows start at 0/0 — values are assigned later with the
  // calculator. The created row is selected right away.
  const createItemMutation = useMutation({
    mutationFn: ({
      categoryId,
      label,
    }: {
      categoryId: number;
      label: string;
    }) => expenseItemsApi.create(categoryId, { label }),
    onSuccess: (item) => {
      if (budgetId) invalidateBudgetData(queryClient, budgetId);
      setSelectedRow(`item:${item.id}`);
      setNewRowCategoryId('');
      setNewRowLabel('');
      setCreateError(null);
    },
    onError: (err) => setCreateError(apiErrorMessage(err)),
  });

  // Income rows work the same way: the Income section's ＋ opens the
  // inline name field; the created row starts at 0/0 and is selected
  // right away so the calculator can fill it.
  const createIncomeMutation = useMutation({
    mutationFn: (label: string) => incomeApi.create(budgetId!, { label }),
    onSuccess: (income) => {
      if (budgetId) invalidateBudgetData(queryClient, budgetId);
      setSelectedRow(`income:${income.id}`);
      setNewIncomePending(false);
      setNewRowLabel('');
      setCreateError(null);
    },
    onError: (err) => setCreateError(apiErrorMessage(err)),
  });

  const handleCreateRow = (categoryId: number, label: string) => {
    if (!label) {
      setCreateError(t('calculator.errors.newRowNameRequired'));
      return;
    }
    createItemMutation.mutate({ categoryId, label });
  };

  const handleCreateIncome = (label: string) => {
    if (!label) {
      setCreateError(t('calculator.errors.newRowNameRequired'));
      return;
    }
    createIncomeMutation.mutate(label);
  };

  return (
    <div
      onClick={(e) => {
        // Clicking any non-interactive spot on the page deselects the
        // row (buttons, inputs, selects, and links keep working)
        const el = e.target as HTMLElement;
        if (el.closest('button, input, select, a, label, [role="button"]')) {
          return;
        }
        setSelectedRow('');
      }}
    >
      {/* ── Budget selector ─────────────────────── */}
      <div className="mb-6">
        <label htmlFor="calc-budget" className={fieldLabelClass}>
          {t('calculator.budgetSelector.label')}
        </label>
        <select
          id="calc-budget"
          value={budgetId ?? ''}
          onChange={(e) => {
            setSelectedBudgetId(parseInt(e.target.value));
            // The selected row belongs to the old budget
            setSelectedRow('');
            setNewRowCategoryId('');
            setNewIncomePending(false);
          }}
          className={`w-full max-w-sm ${fieldInputClass}`}
        >
          {(budgets ?? []).map((b) => (
            <option key={b.id} value={b.id}>
              {formatMonthYear(b.month, b.year)}
            </option>
          ))}
        </select>
        {budget && (
          <p
            className="mt-1.5 text-xs text-gray-500 dark:text-gray-400"
            title={t('calculator.budgetSelector.lastEditedTitle', {
              time: formatDateTime(budget.updated_at),
            })}
          >
            {t('calculator.budgetSelector.lastEdited', {
              time: formatRelativeTime(budget.updated_at),
            })}
          </p>
        )}
      </div>

      {budgetLoading && <Spinner />}

      <ErrorBanner message={createError} className="mb-4" />

      {budget && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* ── Left ⅔: the whole budget (below the calculator on
              phones — the keypad shouldn't sit at the bottom of a
              long scroll) ───────────────────────── */}
          <div className="order-2 lg:order-1 lg:col-span-2">
            <BudgetOverview
              budget={budget}
              summary={summary}
              selectedItemId={selectedRow}
              newRowCategoryId={newRowCategoryId}
              newRowLabel={newRowLabel}
              isPendingNewIncome={newIncomePending}
              onSelectItem={setSelectedRow}
              onAddRow={(categoryId) => {
                // Only one inline input at a time — opening a
                // category's closes the Income section's
                setNewIncomePending(false);
                setNewRowCategoryId(categoryId);
              }}
              onAddIncome={() => {
                setNewRowCategoryId('');
                setNewIncomePending(true);
              }}
              onNewRowLabel={setNewRowLabel}
              onCreateRow={handleCreateRow}
              onCreateIncome={handleCreateIncome}
              onCancelNewRow={() => {
                setNewRowCategoryId('');
                setNewIncomePending(false);
                setNewRowLabel('');
                setCreateError(null);
              }}
            />
          </div>

          {/* ── Right ⅓: calculator (first on phones) ── */}
          <div className="order-1 lg:order-2">
            <CalculatorPanel
              budget={budget}
              selectedRow={selectedRow}
              roundUpTarget={
                roundUpSetting?.category_name && roundUpSetting.row_label
                  ? {
                      category_name: roundUpSetting.category_name,
                      row_label: roundUpSetting.row_label,
                    }
                  : null
              }
              onDeselectRow={() => setSelectedRow('')}
            />
          </div>
        </div>
      )}
    </div>
  );
}
