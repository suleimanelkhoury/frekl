/**
 * CalculatorRow — one selectable row in the calculator page's budget
 * overview (an expense item or an income; both render identically).
 * Shows the rename-input state while renaming, otherwise the select
 * button (with the "−" delete action on the selected expense row).
 * The amounts + SOLL hint are shared by both states.
 */

import { useTranslation } from 'react-i18next';
import { formatCurrency } from '../../utils/format';

interface CalculatorRowProps {
  label: string;
  /** Decimal strings straight from the API. */
  actual: string;
  projected: string;
  /** Highlight (also colors the amounts) — off while renaming. */
  selected: boolean;
  renaming: boolean;
  renameValue: string;
  onRenameChange: (value: string) => void;
  onRenameSubmit: () => void;
  onRenameCancel: () => void;
  renameError: string | null;
  onSelect: () => void;
  onRenameStart: () => void;
  /** Delete action for the selected expense row (incomes have none). */
  onRequestDelete?: () => void;
  deleteTitle?: string;
}

export function CalculatorRow({
  label,
  actual,
  projected,
  selected,
  renaming,
  renameValue,
  onRenameChange,
  onRenameSubmit,
  onRenameCancel,
  renameError,
  onSelect,
  onRenameStart,
  onRequestDelete,
  deleteTitle,
}: CalculatorRowProps) {
  const { t } = useTranslation();
  const amounts = (
    <span className="text-right text-sm">
      <span
        className={`font-semibold ${
          selected
            ? 'text-brand-700 dark:text-brand-200'
            : 'text-gray-900 dark:text-gray-100'
        }`}
      >
        {formatCurrency(actual)}
      </span>
      <span className="ml-2 text-xs text-gray-400 dark:text-gray-500">
        SOLL {formatCurrency(projected)}
      </span>
    </span>
  );

  if (renaming) {
    return (
      <>
        <input
          autoFocus
          type="text"
          value={renameValue}
          onChange={(e) => onRenameChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              onRenameSubmit();
            } else if (e.key === 'Escape') {
              e.preventDefault();
              onRenameCancel();
            }
          }}
          onBlur={onRenameCancel}
          className="min-w-0 flex-1 rounded-lg border border-brand-400 px-2 py-1.5 text-sm focus:border-brand-500 focus:outline-none dark:bg-gray-900 dark:text-gray-100"
        />
        {amounts}
        {renameError && (
          <span className="text-xs text-red-600 dark:text-red-300">
            {renameError}
          </span>
        )}
      </>
    );
  }

  return (
    <>
      <button
        type="button"
        onClick={onSelect}
        onDoubleClick={onRenameStart}
        title={t('calculator.row.clickToSelect')}
        className={`flex flex-1 items-baseline justify-between rounded-lg px-2 py-1.5 text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 ${
          selected
            ? 'bg-brand-100 ring-1 ring-brand-400 dark:bg-brand-900/50 dark:ring-brand-500'
            : 'hover:bg-gray-100 dark:hover:bg-gray-700'
        }`}
      >
        <span
          className={`text-left ${
            selected
              ? 'font-semibold text-brand-700 dark:text-brand-200'
              : 'text-gray-900 dark:text-gray-100'
          }`}
        >
          {label}
        </span>
        {amounts}
      </button>
      {/* Delete button — only on the selected expense row */}
      {selected && onRequestDelete && (
        <button
          type="button"
          onClick={onRequestDelete}
          title={deleteTitle}
          className="rounded-lg bg-red-50 px-2 py-1.5 text-sm font-semibold text-red-600 hover:bg-red-100 dark:bg-red-900/30 dark:text-red-300 dark:hover:bg-red-900/50"
        >
          −
        </button>
      )}
    </>
  );
}
