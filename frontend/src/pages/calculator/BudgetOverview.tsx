/**
 * BudgetOverview — the calculator page's left column: the budget's
 * running balance (from the summary endpoint), the income rows, and
 * one CategoryOverviewCard per category. Owns the row-deletion and
 * row-renaming state (the "−" next to the selected row, double-click
 * to rename).
 */

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Trans, useTranslation } from 'react-i18next';
import { expenseItemsApi, incomeApi } from '../../api';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { apiErrorMessage } from '../../utils/apiError';
import { balanceColor } from '../../utils/balance';
import { categoryDisplayName } from '../../utils/categoryDisplay';
import { itemDisplayName } from '../../utils/labelDisplay';
import {
  formatCurrency,
  formatDifference,
  toNumber,
} from '../../utils/format';
import { invalidateBudgetData } from '../../utils/queryKeys';
import type { BudgetDetail, BudgetSummary } from '../../types';
import { CalculatorRow } from './CalculatorRow';
import { CategoryOverviewCard } from './CategoryOverviewCard';

/** The expense row pending deletion (incomes can't be deleted here). */
interface DeleteTarget {
  id: number;
  label: string;
  /** Human context, e.g. "category Lebensmittel". */
  context: string;
}

interface BudgetOverviewProps {
  budget: BudgetDetail;
  summary: BudgetSummary | undefined;
  selectedItemId: string;
  newRowCategoryId: number | '';
  newRowLabel: string;
  /** The Income section's inline input is open (its ＋ was clicked). */
  isPendingNewIncome: boolean;
  onSelectItem: (itemId: string) => void;
  onAddRow: (categoryId: number) => void;
  onAddIncome: () => void;
  onNewRowLabel: (label: string) => void;
  onCreateRow: (categoryId: number, label: string) => void;
  onCreateIncome: (label: string) => void;
  onCancelNewRow: () => void;
}

export function BudgetOverview({
  budget,
  summary,
  selectedItemId,
  newRowCategoryId,
  newRowLabel,
  isPendingNewIncome,
  onSelectItem,
  onAddRow,
  onAddIncome,
  onNewRowLabel,
  onCreateRow,
  onCreateIncome,
  onCancelNewRow,
}: BudgetOverviewProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  // Row deletion (the "−" next to the selected row), with confirm
  const [deleteTarget, setDeleteTarget] = useState<DeleteTarget | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const deleteRowMutation = useMutation({
    mutationFn: (t: DeleteTarget) => expenseItemsApi.delete(t.id),
    onSuccess: (_result, t) => {
      invalidateBudgetData(queryClient, budget.id);
      // The deleted row can no longer be the entry target
      if (selectedItemId === `item:${t.id}`) onSelectItem('');
      setDeleteTarget(null);
      setDeleteError(null);
    },
    onError: (err) => setDeleteError(apiErrorMessage(err)),
  });

  // ── Row renaming (double-click on a row) ─────
  const [renaming, setRenaming] = useState<{
    kind: 'item' | 'income';
    id: number;
  } | null>(null);
  const [renameValue, setRenameValue] = useState('');
  const [renameError, setRenameError] = useState<string | null>(null);

  const renameRowMutation = useMutation({
    mutationFn: async ({
      kind,
      id,
      label,
    }: {
      kind: 'item' | 'income';
      id: number;
      label: string;
    }) => {
      if (kind === 'item') await expenseItemsApi.update(id, { label });
      else await incomeApi.update(id, { label });
    },
    onSuccess: () => {
      invalidateBudgetData(queryClient, budget.id);
      setRenaming(null);
      setRenameError(null);
    },
    onError: (err) => setRenameError(apiErrorMessage(err)),
  });

  const startRename = (
    kind: 'item' | 'income',
    id: number,
    label: string,
  ) => {
    setRenaming({ kind, id });
    setRenameValue(label);
    setRenameError(null);
  };

  const submitRename = () => {
    if (!renaming) return;
    const label = renameValue.trim();
    if (!label) {
      setRenameError(t('calculator.errors.nameRequired'));
      return;
    }
    renameRowMutation.mutate({ ...renaming, label });
  };

  const cancelRename = () => {
    setRenaming(null);
    setRenameError(null);
  };

  return (
    <div className="space-y-4">
      {/* ── Balance — the budget's running result ──
          Updates after every committed amount (the summary
          query is invalidated by each mutation). */}
      {summary && (
        <section className="rounded-2xl border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800">
          <div className="flex items-baseline justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
              {t('calculator.balance.title')}
            </h2>
            <span className="text-right">
              <span
                data-testid="calculator-balance"
                className={`text-sm font-semibold ${balanceColor(
                  toNumber(summary.actual_balance),
                )}`}
              >
                {formatCurrency(summary.actual_balance)}
              </span>
              <span className="ml-2 text-xs text-gray-400 dark:text-gray-500">
                {t('calculator.balance.diffFromSoll')}{' '}
                <span
                  className={balanceColor(
                    toNumber(summary.balance_difference),
                  )}
                >
                  {formatDifference(summary.balance_difference)}
                </span>
              </span>
            </span>
          </div>
        </section>
      )}

      {/* ── Incomes ───────────────────────────── */}
      <section
        className={`rounded-2xl border bg-white p-4 dark:bg-gray-800 ${
          isPendingNewIncome
            ? 'border-brand-400 ring-1 ring-brand-400 dark:border-brand-500'
            : 'border-gray-200 dark:border-gray-700'
        }`}
      >
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            {t('calculator.income.title')}
          </h2>
          <button
            type="button"
            onClick={onAddIncome}
            title={t('calculator.income.addRowTitle')}
            className="rounded-lg bg-brand-50 px-2 py-0.5 text-sm font-semibold leading-5 text-brand-600 hover:bg-brand-100 dark:bg-brand-900/40 dark:text-brand-300 dark:hover:bg-brand-900/60"
          >
            ＋
          </button>
        </div>
        {budget.incomes.length === 0 && !isPendingNewIncome ? (
          <p className="mt-2 text-sm text-gray-400 dark:text-gray-500">
            {t('calculator.income.empty')}
          </p>
        ) : (
          <ul className="mt-2 space-y-1">
            {budget.incomes.map((income) => {
              const rowId = `income:${income.id}`;
              const isSelected = rowId === selectedItemId;
              const isRenaming =
                renaming?.kind === 'income' && renaming.id === income.id;
              return (
                <li key={income.id} className="flex items-center gap-1">
                  <CalculatorRow
                    label={income.label}
                    actual={income.actual_amount}
                    projected={income.projected_amount}
                    selected={isSelected && !isRenaming}
                    renaming={isRenaming}
                    renameValue={renameValue}
                    onRenameChange={setRenameValue}
                    onRenameSubmit={submitRename}
                    onRenameCancel={cancelRename}
                    renameError={renameError}
                    onSelect={() => onSelectItem(rowId)}
                    onRenameStart={() =>
                      startRename('income', income.id, income.label)
                    }
                  />
                </li>
              );
            })}
          </ul>
        )}
        {/* ── Inline new-income input (opened by the ＋ button) ── */}
        {isPendingNewIncome && (
          <input
            autoFocus
            type="text"
            value={newRowLabel}
            onChange={(e) => onNewRowLabel(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                onCreateIncome(newRowLabel.trim());
              } else if (e.key === 'Escape') {
                e.preventDefault();
                onCancelNewRow();
              }
            }}
            placeholder={t('calculator.newRow.placeholder')}
            className="mt-2 w-full rounded-lg border border-brand-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none dark:border-brand-700 dark:bg-gray-900 dark:text-gray-100"
          />
        )}
      </section>

      {/* ── Categories with items ─────────────── */}
      {budget.categories.map((category) => (
        <CategoryOverviewCard
          key={category.id}
          category={category}
          selectedItemId={selectedItemId}
          isPendingNewTarget={newRowCategoryId === category.id}
          onSelectItem={onSelectItem}
          onAddRow={onAddRow}
          newRowLabel={newRowLabel}
          onNewRowLabel={onNewRowLabel}
          onCreateRow={onCreateRow}
          onCancelNewRow={onCancelNewRow}
          renamingId={
            renaming ? `${renaming.kind}:${renaming.id}` : null
          }
          renameValue={renameValue}
          onRenameValue={setRenameValue}
          onRenameStart={(item) =>
            startRename('item', item.id, item.label)
          }
          onRenameSubmit={submitRename}
          onRenameCancel={cancelRename}
          renameError={renameError}
          onRequestDelete={(item) =>
            setDeleteTarget({
              id: item.id,
              label: itemDisplayName(item.label),
              context: t('calculator.deleteDialog.context', {
                category: categoryDisplayName(category.name),
              }),
            })
          }
        />
      ))}

      {/* ── Delete-row confirmation ───────────── */}
      {deleteTarget && (
        <ConfirmDialog
          title={t('calculator.deleteDialog.title')}
          message={
            <Trans
              i18nKey="calculator.deleteDialog.message"
              values={{
                label: deleteTarget.label,
                context: deleteTarget.context,
              }}
              components={[<strong key="0" />]}
            />
          }
          confirmLabel={t('common.actions.delete')}
          isPending={deleteRowMutation.isPending}
          errorMessage={deleteError}
          onConfirm={() => deleteRowMutation.mutate(deleteTarget)}
          onCancel={() => {
            setDeleteTarget(null);
            setDeleteError(null);
          }}
        />
      )}
    </div>
  );
}
