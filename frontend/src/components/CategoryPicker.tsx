/**
 * CategoryPicker — the panel behind the "+ Add Category" button.
 *
 * Three ways to add a category, one pick at a time: existing-but-empty
 * categories (filling one keeps its position in the display order), the
 * fixed vocabulary not yet in the budget (shown with display names), or
 * a custom name. Picking only creates a provisional card
 * (PendingCategoryCard) — nothing is persisted until its first row is
 * submitted.
 */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  categoryDisplayName,
  type KnownCategoryChoice,
} from '../utils/categoryDisplay';
import { fieldInputCompactClass, tableHeadUppercaseClass } from '../utils/ui';
import type { Category } from '../types';

interface CategoryPickerProps {
  /** Existing categories without items — filling one reuses it. */
  emptyCategories: Category[];
  /** Fixed vocabulary not yet in the budget. */
  suggestions: KnownCategoryChoice[];
  onPick: (entry: { name: string; existingId?: number }) => void;
}

/** Rounded suggestion chip. */
const chipClass =
  'rounded-full border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:border-brand-400 hover:text-brand-600 dark:border-gray-600 dark:text-gray-300 dark:hover:text-brand-300';

/** Small uppercase section label inside the panel. */
const sectionLabelClass = `${tableHeadUppercaseClass} mb-2`;

export function CategoryPicker({
  emptyCategories,
  suggestions,
  onPick,
}: CategoryPickerProps) {
  const { t } = useTranslation();
  const [customName, setCustomName] = useState('');

  return (
    <div className="mb-4 rounded-2xl border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800">
      {emptyCategories.length > 0 && (
        <>
          <p className={sectionLabelClass}>
            {t('detail.page.emptyCategoriesHeading')}
          </p>
          <div className="mb-4 flex flex-wrap gap-2">
            {emptyCategories.map((category) => (
              <button
                key={category.id}
                type="button"
                onClick={() =>
                  onPick({ name: category.name, existingId: category.id })
                }
                className={chipClass}
              >
                {categoryDisplayName(category.name)}
              </button>
            ))}
          </div>
        </>
      )}
      {suggestions.length > 0 && (
        <>
          <p className={sectionLabelClass}>
            {t('detail.page.suggestedCategoriesHeading')}
          </p>
          <div className="mb-4 flex flex-wrap gap-2">
            {suggestions.map((choice) => (
              <button
                key={choice.name}
                type="button"
                onClick={() => onPick({ name: choice.name })}
                className={chipClass}
              >
                {choice.display}
              </button>
            ))}
          </div>
        </>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const name = customName.trim();
          if (!name) return;
          onPick({ name });
          setCustomName('');
        }}
        className="flex gap-2"
      >
        <input
          type="text"
          value={customName}
          onChange={(e) => setCustomName(e.target.value)}
          placeholder={t('detail.page.categoryNamePlaceholder')}
          className={`flex-1 ${fieldInputCompactClass}`}
        />
        <button
          type="submit"
          className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700"
        >
          {t('detail.page.add')}
        </button>
      </form>
    </div>
  );
}
