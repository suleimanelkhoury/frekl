/**
 * IncomeTable — editable income table (projected, actual, difference).
 *
 * Shows all income entries for a budget with inline-editable amounts.
 * The difference is auto-calculated and shown with a DifferenceBadge.
 */

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { memo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { incomeApi } from '../api';
import { invalidateBudgetData } from '../utils/queryKeys';
import { itemDisplayName } from '../utils/labelDisplay';
import {
  detailTableColumns,
  iconDeleteButtonClass,
  tableHeadUppercaseClass,
} from '../utils/ui';
import { AddRowForm } from './AddRowForm';
import { DifferenceBadge } from './DifferenceBadge';
import { EditableCell } from './EditableCell';
import type { Income } from '../types';
import { Trash2Icon } from './Icons';

interface IncomeTableProps {
  budgetId: number;
  incomes: Income[];
}

// Memoized: the detail page re-renders on parent-level state changes
// (drag highlight, pending cards, summary refetch) that leave the
// incomes untouched — memo skips the whole table then.
export const IncomeTable = memo(function IncomeTable({
  budgetId,
  incomes,
}: IncomeTableProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [showAddIncome, setShowAddIncome] = useState(false);

  const updateMutation = useMutation({
    mutationFn: ({
      id,
      data,
    }: {
      id: number;
      data: {
        label?: string;
        projected_amount?: string;
        actual_amount?: string;
      };
    }) => incomeApi.update(id, data),
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: incomeApi.delete,
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
    },
  });

  const addIncomeMutation = useMutation({
    mutationFn: (data: {
      label: string;
      projected_amount: string;
      actual_amount: string;
    }) => incomeApi.create(budgetId, data),
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
      setShowAddIncome(false);
    },
  });

  return (
    <section className="mb-6">
      {/* ── Heading row: title left, add button far right ── */}
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
          {t('detail.income.heading')}
        </h2>
        <button
          onClick={() => setShowAddIncome(!showAddIncome)}
          className="text-sm font-medium text-brand-600 hover:text-brand-700 dark:text-brand-400 dark:hover:text-brand-300"
        >
          {t('detail.page.addIncome')}
        </button>
      </div>
      {showAddIncome && (
        <AddRowForm
          onSubmit={(values) =>
            addIncomeMutation.mutate({
              label: values.label,
              projected_amount: values.projected,
              actual_amount: values.actual,
            })
          }
          isPending={addIncomeMutation.isPending}
          labelPlaceholder={t('detail.page.incomeLabelPlaceholder')}
          className="mb-4 flex gap-2 rounded-lg border border-gray-200 bg-white p-3 dark:border-gray-700 dark:bg-gray-800"
        />
      )}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[500px]">
          <thead>
            <tr
              className={`${tableHeadUppercaseClass} border-b border-gray-200 dark:border-gray-700`}
            >
              {/* Column proportions mirror the category cards (shared
                  detailTableColumns; the label column takes the rest)
                  so both sections' columns line up. */}
              <th className="py-2 pl-0 pr-4">{t('detail.income.label')}</th>
              <th className={`${detailTableColumns.number} py-2 pr-4 text-right`}>
                {t('detail.income.sollProjected')}
              </th>
              <th className={`${detailTableColumns.number} py-2 pr-4 text-right`}>
                {t('detail.income.istActual')}
              </th>
              <th className={`${detailTableColumns.diff} py-2 pr-4 text-right`}>
                {t('detail.income.difference')}
              </th>
              <th className={`${detailTableColumns.actions} py-2`}></th>
            </tr>
          </thead>
          <tbody>
            {incomes.map((income) => (
              <tr
                key={income.id}
                className="border-b border-gray-100 last:border-0 dark:border-gray-700"
              >
                <td className="py-2 pl-0 pr-4">
                  <EditableCell
                    value={income.label}
                    format={(v) => itemDisplayName(v)}
                    onSave={(v) =>
                      updateMutation.mutate({
                        id: income.id,
                        data: { label: v },
                      })
                    }
                  />
                </td>
                <td className="py-2 pr-4 text-right">
                  <EditableCell
                    value={income.projected_amount}
                    type="number"
                    onSave={(v) =>
                      updateMutation.mutate({
                        id: income.id,
                        data: { projected_amount: v },
                      })
                    }
                  />
                </td>
                <td className="py-2 pr-4 text-right">
                  <EditableCell
                    value={income.actual_amount}
                    type="number"
                    onSave={(v) =>
                      updateMutation.mutate({
                        id: income.id,
                        data: { actual_amount: v },
                      })
                    }
                  />
                </td>
                <td className="py-2 pr-4 text-right">
                  <DifferenceBadge value={income.difference} />
                </td>
                <td className="py-2 pr-4 text-right">
                  <button
                    onClick={() => deleteMutation.mutate(income.id)}
                    className={iconDeleteButtonClass}
                    title={t('common.actions.delete')}
                  >
                    <Trash2Icon size={16} />
                  </button>
                </td>
              </tr>
            ))}
            {incomes.length === 0 && (
              <tr>
                <td
                  colSpan={5}
                  className="py-4 pl-0 text-center text-sm text-gray-400 dark:text-gray-500"
                >
                  {t('detail.income.empty')}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
});
