/**
 * ExpenseItemRow — single expense item row with inline-editable fields.
 *
 * Shows label, projected cost, actual cost, and the calculated difference.
 * In the German UI the label shows its display translation (if any) and
 * untranslated labels offer an inline "add German name" affordance that
 * stores a row-label translation — display only, the stored label never
 * changes.
 */

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { memo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { expenseItemsApi, labelTranslationsApi } from '../api';
import { invalidateBudgetData, queryKeys } from '../utils/queryKeys';
import { iconDeleteButtonClass, fieldInputCompactClass } from '../utils/ui';
import { formatCurrency, toNumber } from '../utils/format';
import {
  hasLabelTranslation,
  itemDisplayName,
} from '../utils/labelDisplay';
import { DifferenceBadge } from './DifferenceBadge';
import { EditableCell } from './EditableCell';
import type { ExpenseItem } from '../types';
import { LanguagesIcon, Trash2Icon, XIcon } from './Icons';

interface ExpenseItemRowProps {
  item: ExpenseItem;
  budgetId: number;
}

// Memoized: typing in one row's translate field or dragging a category
// re-renders the page, but sibling rows' props are unchanged — memo
// keeps each row's three editable cells from re-rendering.
export const ExpenseItemRow = memo(function ExpenseItemRow({
  item,
  budgetId,
}: ExpenseItemRowProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [translating, setTranslating] = useState(false);
  const [englishName, setEnglishName] = useState('');

  const updateMutation = useMutation({
    mutationFn: ({
      id,
      data,
    }: {
      id: number;
      data: { label?: string; projected_cost?: string; actual_cost?: string };
    }) => expenseItemsApi.update(id, data),
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: expenseItemsApi.delete,
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
    },
  });

  // Store a display translation for this label (German UI only).
  const translateMutation = useMutation({
    mutationFn: (translation: string) =>
      labelTranslationsApi.create({ label: item.label, translation }),
    onSuccess: () => {
      // Refresh the display cache and re-render the rows. The root
      // key covers both the loader's list cache and the Settings
      // editor's used-labels list.
      queryClient.invalidateQueries({
        queryKey: queryKeys.labelTranslationsRoot,
      });
      invalidateBudgetData(queryClient, budgetId);
      setTranslating(false);
      setEnglishName('');
    },
  });

  const canTranslate = !hasLabelTranslation(item.label);
  const isPending = translateMutation.isPending;

  const submitTranslation = () => {
    const name = englishName.trim();
    if (name) translateMutation.mutate(name);
  };

  return (
    <tr className="border-b border-gray-100 last:border-0">
      <td className="px-5 py-2">
        {translating ? (
          <input
            type="text"
            value={englishName}
            onChange={(e) => setEnglishName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') {
                setTranslating(false);
                setEnglishName('');
              }
            }}
            placeholder={t('detail.category.translatePlaceholder')}
            autoFocus
            required
            className={`w-full ${fieldInputCompactClass}`}
          />
        ) : (
          <EditableCell
            value={item.label}
            format={(v) => itemDisplayName(v)}
            onSave={(v) =>
              updateMutation.mutate({ id: item.id, data: { label: v } })
            }
          />
        )}
      </td>
      <td className="px-5 py-2 text-right">
        <EditableCell
          value={item.projected_cost}
          type="number"
          format={(v) => formatCurrency(toNumber(v))}
          onSave={(v) =>
            updateMutation.mutate({
              id: item.id,
              data: { projected_cost: v },
            })
          }
        />
      </td>
      <td className="px-5 py-2 text-right">
        <EditableCell
          value={item.actual_cost}
          type="number"
          format={(v) => formatCurrency(toNumber(v))}
          onSave={(v) =>
            updateMutation.mutate({
              id: item.id,
              data: { actual_cost: v },
            })
          }
        />
      </td>
      <td className="px-5 py-2 text-right">
        <DifferenceBadge value={item.difference} />
      </td>
      <td className="px-5 py-2 text-right">
        <span className="inline-flex items-center gap-1">
          {translating ? (
            <>
              <button
                type="button"
                onClick={submitTranslation}
                disabled={isPending || !englishName.trim()}
                className="rounded-md bg-brand-600 px-2 py-1 text-xs font-medium text-white hover:bg-brand-700 disabled:opacity-50"
                title={t('common.actions.save')}
              >
                ✓
              </button>
              <button
                type="button"
                onClick={() => {
                  setTranslating(false);
                  setEnglishName('');
                }}
                className={iconDeleteButtonClass}
                title={t('common.actions.cancel')}
              >
                <XIcon size={16} />
              </button>
            </>
          ) : (
            canTranslate && (
              <button
                type="button"
                onClick={() => setTranslating(true)}
                className="text-gray-400 transition-colors hover:text-brand-600 dark:text-gray-500 dark:hover:text-brand-400"
                title={t('detail.category.translateTitle', {
                  label: item.label,
                })}
              >
                <LanguagesIcon size={16} />
              </button>
            )
          )}
          <button
            onClick={() => deleteMutation.mutate(item.id)}
            className={iconDeleteButtonClass}
            title={t('common.actions.delete')}
          >
            <Trash2Icon size={16} />
          </button>
        </span>
      </td>
    </tr>
  );
});
