/**
 * IncomeTable — editable income table (projected, actual, difference).
 *
 * Shows all income entries for a budget with inline-editable amounts.
 * The difference is auto-calculated and shown with a DifferenceBadge.
 */

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { incomeApi } from '../api';
import { invalidateBudgetData } from '../utils/queryKeys';
import {
  fieldInputCompactClass,
  iconDeleteButtonClass,
  tableHeadUppercaseClass,
} from '../utils/ui';
import { DifferenceBadge } from './DifferenceBadge';
import { EditableCell } from './EditableCell';
import type { Income } from '../types';
import { Trash2Icon } from './Icons';

interface IncomeTableProps {
  budgetId: number;
  incomes: Income[];
}

export function IncomeTable({ budgetId, incomes }: IncomeTableProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [showAddIncome, setShowAddIncome] = useState(false);
  const [newIncome, setNewIncome] = useState({
    label: '',
    projected_amount: '0',
    actual_amount: '0',
  });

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
      setNewIncome({ label: '', projected_amount: '0', actual_amount: '0' });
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
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addIncomeMutation.mutate(newIncome);
          }}
          className="mb-4 flex gap-2 rounded-lg border border-gray-200 bg-white p-3 dark:border-gray-700 dark:bg-gray-800"
        >
          <input
            type="text"
            value={newIncome.label}
            onChange={(e) =>
              setNewIncome({ ...newIncome, label: e.target.value })
            }
            placeholder={t('detail.page.incomeLabelPlaceholder')}
            required
            className={`flex-1 ${fieldInputCompactClass}`}
          />
          <input
            type="number"
            value={newIncome.projected_amount}
            onChange={(e) =>
              setNewIncome({
                ...newIncome,
                projected_amount: e.target.value,
              })
            }
            placeholder="SOLL"
            step="0.01"
            className={`w-24 ${fieldInputCompactClass}`}
          />
          <input
            type="number"
            value={newIncome.actual_amount}
            onChange={(e) =>
              setNewIncome({
                ...newIncome,
                actual_amount: e.target.value,
              })
            }
            placeholder="IST"
            step="0.01"
            className={`w-24 ${fieldInputCompactClass}`}
          />
          <button
            type="submit"
            disabled={addIncomeMutation.isPending}
            className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
          >
            {t('detail.page.add')}
          </button>
        </form>
      )}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[500px]">
          <thead>
            <tr
              className={`${tableHeadUppercaseClass} border-b border-gray-200 dark:border-gray-700`}
            >
              {/* Column proportions mirror the category cards
                  (label ~40% absorbs the rest, numbers 20/20/14,
                  delete 6%) so both sections' columns line up. */}
              <th className="py-2 pl-0 pr-4">{t('detail.income.label')}</th>
              <th className="w-[20%] py-2 pr-4 text-right">{t('detail.income.sollProjected')}</th>
              <th className="w-[20%] py-2 pr-4 text-right">{t('detail.income.istActual')}</th>
              <th className="w-[14%] py-2 pr-4 text-right">{t('detail.income.difference')}</th>
              <th className="w-[6%] py-2"></th>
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
}
