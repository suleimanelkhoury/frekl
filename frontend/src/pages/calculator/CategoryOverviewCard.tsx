/**
 * CategoryOverviewCard — one category card in the calculator page's
 * budget overview: the category name, the "＋" add-row button, the
 * selectable rows, and the inline new-row input (opened by ＋).
 */

import { useTranslation } from 'react-i18next';
import { categoryDisplayName } from '../../utils/categoryDisplay';
import { itemDisplayName } from '../../utils/labelDisplay';
import type { Category, ExpenseItem } from '../../types';
import { CalculatorRow } from './CalculatorRow';

interface CategoryOverviewCardProps {
  category: Category;
  selectedItemId: string;
  isPendingNewTarget: boolean;
  onSelectItem: (itemId: string) => void;
  onAddRow: (categoryId: number) => void;
  newRowLabel: string;
  onNewRowLabel: (label: string) => void;
  onCreateRow: (categoryId: number, label: string) => void;
  onCancelNewRow: () => void;
  /** Namespaced id of the row currently being renamed, if any. */
  renamingId: string | null;
  renameValue: string;
  onRenameValue: (value: string) => void;
  onRenameStart: (item: ExpenseItem) => void;
  onRenameSubmit: () => void;
  onRenameCancel: () => void;
  renameError: string | null;
  onRequestDelete: (item: ExpenseItem) => void;
}

export function CategoryOverviewCard({
  category,
  selectedItemId,
  isPendingNewTarget,
  onSelectItem,
  onAddRow,
  newRowLabel,
  onNewRowLabel,
  onCreateRow,
  onCancelNewRow,
  renamingId,
  renameValue,
  onRenameValue,
  onRenameStart,
  onRenameSubmit,
  onRenameCancel,
  renameError,
  onRequestDelete,
}: CategoryOverviewCardProps) {
  const { t } = useTranslation();
  return (
    <section
      className={`rounded-2xl border bg-white p-4 dark:bg-gray-800 ${
        isPendingNewTarget
          ? 'border-brand-400 ring-1 ring-brand-400 dark:border-brand-500'
          : 'border-gray-200 dark:border-gray-700'
      }`}
    >
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold tracking-wide text-gray-500 dark:text-gray-400">
          {categoryDisplayName(category.name)}
        </h2>
        <button
          type="button"
          onClick={() => onAddRow(category.id)}
          title={t('calculator.category.addRowTitle', {
            category: categoryDisplayName(category.name),
          })}
          className="rounded-lg bg-brand-50 px-2 py-0.5 text-sm font-semibold leading-5 text-brand-600 hover:bg-brand-100 dark:bg-brand-900/40 dark:text-brand-300 dark:hover:bg-brand-900/60"
        >
          ＋
        </button>
      </div>
      {category.items.length === 0 && !isPendingNewTarget ? (
        <p className="mt-2 text-sm text-gray-400 dark:text-gray-500">
          {t('calculator.category.empty')}
        </p>
      ) : (
        <ul className="mt-2 space-y-1">
          {category.items.map((item) => {
            const rowId = `item:${item.id}`;
            const isSelected = rowId === selectedItemId;
            const isRenaming = renamingId === rowId;
            return (
              <li key={item.id} className="flex items-center gap-1">
                <CalculatorRow
                  label={itemDisplayName(item.label)}
                  actual={item.actual_cost}
                  projected={item.projected_cost}
                  selected={isSelected && !isRenaming}
                  renaming={isRenaming}
                  renameValue={renameValue}
                  onRenameChange={onRenameValue}
                  onRenameSubmit={onRenameSubmit}
                  onRenameCancel={onRenameCancel}
                  renameError={renameError}
                  onSelect={() => onSelectItem(rowId)}
                  onRenameStart={() => onRenameStart(item)}
                  onRequestDelete={() => onRequestDelete(item)}
                  deleteTitle={t('calculator.row.deleteTitle', {
                    label: item.label,
                  })}
                />
              </li>
            );
          })}
        </ul>
      )}
      {/* ── Inline new-row input (opened by the ＋ button) ── */}
      {isPendingNewTarget && (
        <input
          autoFocus
          type="text"
          value={newRowLabel}
          onChange={(e) => onNewRowLabel(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              onCreateRow(category.id, newRowLabel.trim());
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
  );
}
