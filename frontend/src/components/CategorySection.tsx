/**
 * CategorySection — a category block with its expense items and subtotal.
 *
 * Shows the category name, a table of expense items, the Zwischensumme
 * (subtotal), and buttons to add items or delete the category.
 */

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { memo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { categoriesApi, expenseItemsApi } from '../api';
import { AddRowForm } from './AddRowForm';
import { invalidateBudgetData } from '../utils/queryKeys';
import { balanceColor } from '../utils/balance';
import { categoryDisplayName } from '../utils/categoryDisplay';
import { formatCurrency, formatDifference, toNumber } from '../utils/format';
import {
  detailTableColumns,
  iconDeleteButtonClass,
  tableHeadUppercaseClass,
} from '../utils/ui';
import { ExpenseItemRow } from './ExpenseItemRow';
import type { Category } from '../types';
import { Trash2Icon } from './Icons';

interface CategorySectionProps {
  category: Category;
  budgetId: number;
}

// Memoized: the detail page re-renders on parent-level state changes
// (drag highlight, pending cards, summary refetch) that leave the
// category data untouched — memo skips the whole items table then.
export const CategorySection = memo(function CategorySection({
  category,
  budgetId,
}: CategorySectionProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [showAddItem, setShowAddItem] = useState(false);

  // Calculate subtotal (Zwischensumme)
  const projectedSubtotal = category.items.reduce(
    (sum, item) => sum + toNumber(item.projected_cost),
    0,
  );
  const actualSubtotal = category.items.reduce(
    (sum, item) => sum + toNumber(item.actual_cost),
    0,
  );
  const difference = projectedSubtotal - actualSubtotal;

  const addItemMutation = useMutation({
    mutationFn: (data: {
      label: string;
      projected_cost: string;
      actual_cost: string;
    }) => expenseItemsApi.create(category.id, data),
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
      setShowAddItem(false);
    },
  });

  const deleteCategoryMutation = useMutation({
    mutationFn: () => categoriesApi.delete(category.id),
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
    },
  });

  return (
    <div className="mb-4 rounded-2xl border border-gray-200 bg-white shadow-sm dark:border-gray-700 dark:bg-gray-800">
      {/* ── Category header ───────────────────── */}
      <div className="flex items-center justify-between border-b border-gray-200 px-5 py-3 dark:border-gray-700">
        <h3 className="text-base font-semibold text-gray-900 dark:text-white">
          {categoryDisplayName(category.name)}
        </h3>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowAddItem(!showAddItem)}
            className="rounded-md bg-gray-100 px-3 py-1 text-xs font-medium text-gray-700 hover:bg-gray-200 dark:bg-gray-800 dark:text-gray-300 dark:hover:bg-gray-700"
          >
            {t('detail.category.addItem')}
          </button>
          <button
            onClick={() => deleteCategoryMutation.mutate()}
            className={iconDeleteButtonClass}
            title={t('detail.category.deleteTooltip')}
          >
            <Trash2Icon size={16} />
          </button>
        </div>
      </div>

      {/* ── Add item form ─────────────────────── */}
      {showAddItem && (
        <AddRowForm
          onSubmit={(values) =>
            addItemMutation.mutate({
              label: values.label,
              projected_cost: values.projected,
              actual_cost: values.actual,
            })
          }
          isPending={addItemMutation.isPending}
          labelPlaceholder={t('detail.category.itemPlaceholder')}
          className="flex flex-wrap gap-2 border-b border-gray-100 bg-gray-50 px-5 py-3 dark:border-gray-700 dark:bg-gray-900"
        />
      )}

      {/* ── Items table ───────────────────────── */}
      <div className="overflow-x-auto">
        {/* Column widths mirror the income table's proportions: SOLL/
            IST/DIFF/delete are pinned, the label column takes the rest
            (~40%) instead of hogging the card. Auto layout still grows
            a pinned column if its content ever needs more (e.g. at the
            narrow-scroll floor). */}
        <table className="w-full min-w-[450px]">
          <thead>
            <tr className={tableHeadUppercaseClass}>
              {/* Same column labels as the income table (i18n'd); the
                  widths come from the shared detailTableColumns so both
                  tables' geometry stays in sync. */}
              <th className="px-5 py-2">{t('detail.category.label')}</th>
              <th className={`${detailTableColumns.number} px-5 py-2 text-right`}>
                {t('detail.income.sollProjected')}
              </th>
              <th className={`${detailTableColumns.number} px-5 py-2 text-right`}>
                {t('detail.income.istActual')}
              </th>
              <th className={`${detailTableColumns.diff} px-5 py-2 text-right`}>
                {t('detail.income.difference')}
              </th>
              <th className={`${detailTableColumns.actions} px-5 py-2`}></th>
            </tr>
          </thead>
          <tbody>
            {category.items.map((item) => (
              <ExpenseItemRow key={item.id} item={item} budgetId={budgetId} />
            ))}
            {category.items.length === 0 && (
              <tr>
                <td
                  colSpan={5}
                  className="px-5 py-3 text-center text-sm text-gray-400 dark:text-gray-500"
                >
                  {t('detail.category.empty')}
                </td>
              </tr>
            )}
          </tbody>
          {/* ── Subtotal (Zwischensumme) ─────────── */}
          <tfoot>
            <tr className="border-t border-gray-200 bg-gray-50 font-medium dark:border-gray-700 dark:bg-gray-800">
              <td className="px-5 py-2 text-sm text-gray-700 dark:text-gray-300">
                {t('detail.category.subtotal')}
              </td>
              <td className="px-5 py-2 text-right text-sm text-gray-900 dark:text-gray-100">
                {formatCurrency(projectedSubtotal)}
              </td>
              <td className="px-5 py-2 text-right text-sm text-gray-900 dark:text-gray-100">
                {formatCurrency(actualSubtotal)}
              </td>
              <td className={`px-5 py-2 text-right text-sm ${balanceColor(difference)}`}>
                {formatDifference(difference)}
              </td>
              <td></td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  );
});
