/**
 * PendingCategoryCard — a provisional category awaiting its first row.
 *
 * Picking a suggestion (or typing a name) does NOT create anything on
 * the server yet: it only shows this card. Submitting the first row
 * creates the category together with that row (or, for a picked
 * existing-but-empty category, adds the row to it). Discarding simply
 * removes the card — so the UI can never accumulate empty categories
 * (which the exports and this page hide).
 */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { AddRowForm, type AddRowValues } from './AddRowForm';
import { ErrorBanner } from './ErrorBanner';
import { XIcon } from './Icons';
import { fieldInputCompactClass, iconDeleteButtonClass } from '../utils/ui';

interface PendingCategoryCardProps {
  /** Name suggestion (from a chip); editable in the card. */
  initialName: string;
  /** True while the create mutation is in flight. */
  isPending: boolean;
  /** API error for this card's submit attempt, if any. */
  error?: string | null;
  /** Called with the (possibly edited) name and the first row's values. */
  onSubmit: (name: string, values: AddRowValues) => void;
  onDiscard: () => void;
}

export function PendingCategoryCard({
  initialName,
  isPending,
  error,
  onSubmit,
  onDiscard,
}: PendingCategoryCardProps) {
  const { t } = useTranslation();
  const [name, setName] = useState(initialName);
  const [nameError, setNameError] = useState(false);

  const handleSubmit = (values: AddRowValues) => {
    if (!name.trim()) {
      setNameError(true);
      return;
    }
    setNameError(false);
    onSubmit(name.trim(), values);
  };

  return (
    <div className="mb-4 rounded-2xl border border-dashed border-gray-300 bg-white shadow-sm dark:border-gray-600 dark:bg-gray-800">
      {/* ── Provisional category header ────────── */}
      <div className="flex items-center justify-between border-b border-gray-200 px-5 py-3 dark:border-gray-700">
        <input
          type="text"
          value={name}
          onChange={(e) => {
            setName(e.target.value);
            setNameError(false);
          }}
          placeholder={t('detail.page.categoryNamePlaceholder')}
          className={`flex-1 mr-2 font-semibold ${fieldInputCompactClass}`}
        />
        <button
          type="button"
          onClick={onDiscard}
          className={iconDeleteButtonClass}
          title={t('detail.page.discardCategory')}
        >
          <XIcon size={16} />
        </button>
      </div>
      <div className="px-5 py-3">
        <p className="mb-2 text-xs text-gray-400 dark:text-gray-500">
          {t('detail.page.pendingHint')}
        </p>
        <ErrorBanner
          message={nameError ? t('detail.page.categoryNameRequired') : error}
        />
        <AddRowForm
          onSubmit={handleSubmit}
          isPending={isPending}
          labelPlaceholder={t('detail.category.itemPlaceholder')}
          className="flex flex-wrap items-center gap-2"
        />
      </div>
    </div>
  );
}
