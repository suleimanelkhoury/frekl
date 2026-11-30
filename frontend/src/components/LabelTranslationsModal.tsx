/**
 * LabelTranslationsModal — the Settings page's row-label translations
 * editor.
 *
 * Lists every distinct label the user has ever entered (across all
 * budgets, most-used first). The stored (English) name is editable —
 * saving renames it in every budget it appears in; the optional
 * German display name is display only. Clearing it falls back to the
 * built-in dictionary or the raw label; untranslatable names
 * ("CsFloat") can simply be left alone.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { labelTranslationsApi } from '../api';
import { Modal } from './Modal';
import { Spinner } from './Spinner';
import { fieldInputCompactClass, tableHeadRowClass } from '../utils/ui';
import { queryKeys } from '../utils/queryKeys';
import { apiErrorMessage } from '../utils/apiError';
import { XIcon } from './Icons';

interface TranslationRowProps {
  /** The stored (English-canonical) label as currently saved. */
  label: string;
  occurrences: number;
  isIncome: boolean;
  /** Current German display name (null = untranslated). */
  current: string | null;
  source: 'user' | 'builtin' | null;
  /** Combined save: `newLabel` (null = unchanged) renames the stored
   * label everywhere; `translation` (undefined = unchanged, null =
   * cleared) upserts/clears the German display name. */
  onSave: (changes: {
    newLabel: string | null;
    translation: string | null | undefined;
  }) => void;
  saving: boolean;
}

/** One label row: editable stored name → editable German display name. */
function TranslationRow({
  label,
  occurrences,
  isIncome,
  current,
  source,
  onSave,
  saving,
}: TranslationRowProps) {
  const { t } = useTranslation();
  const [labelValue, setLabelValue] = useState(label);
  const [value, setValue] = useState(current ?? '');

  const labelDirty = labelValue.trim() !== label;
  const germanDirty = value.trim() !== (current ?? '');
  const dirty = labelDirty || germanDirty;
  const canClear = source === 'user' && !dirty;

  const submit = () => {
    if (!dirty) return;
    onSave({
      newLabel: labelDirty ? labelValue.trim() : null,
      translation: germanDirty ? value.trim() || null : undefined,
    });
  };

  return (
    <tr className="border-b border-gray-100 last:border-0 dark:border-gray-800">
      <td className="py-2 pr-4">
        <input
          type="text"
          value={labelValue}
          onChange={(e) => setLabelValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              submit();
            }
            if (e.key === 'Escape') setLabelValue(label);
          }}
          placeholder={t('settings.translations.labelPlaceholder')}
          maxLength={100}
          className={`w-full max-w-52 font-medium ${fieldInputCompactClass}`}
        />
        {isIncome && (
          <span className="ml-2 rounded bg-brand-100 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-brand-700 dark:bg-brand-900/40 dark:text-brand-300">
            {t('settings.translations.incomeTag')}
          </span>
        )}
      </td>
      <td className="py-2 pr-4 tabular-nums text-gray-500 dark:text-gray-400">
        {t('settings.translations.seen', { count: occurrences })}
      </td>
      <td className="py-2 pr-4">
        {source === 'builtin' && value && (
          <span className="mr-2 text-xs text-gray-400 dark:text-gray-500">
            {t('settings.translations.builtinTag')}
          </span>
        )}
        <input
          type="text"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              submit();
            }
            if (e.key === 'Escape') setValue(current ?? '');
          }}
          placeholder={t('settings.translations.placeholder')}
          maxLength={100}
          className={`w-full max-w-56 ${fieldInputCompactClass}`}
        />
      </td>
      <td className="py-2 text-right">
        {dirty && (
          <span className="inline-flex items-center gap-1">
            <button
              type="button"
              onClick={submit}
              disabled={saving}
              className="rounded-md bg-brand-600 px-2 py-1 text-xs font-medium text-white hover:bg-brand-700 disabled:opacity-50"
              title={t('common.actions.save')}
            >
              ✓
            </button>
            <button
              type="button"
              onClick={() => {
                setLabelValue(label);
                setValue(current ?? '');
              }}
              className="rounded-md p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
              title={t('common.actions.cancel')}
            >
              <XIcon size={14} />
            </button>
          </span>
        )}
        {!dirty && canClear && (
          <button
            type="button"
            onClick={() => onSave({ newLabel: null, translation: null })}
            disabled={saving}
            className="text-xs text-gray-400 transition-colors hover:text-rose-600 dark:hover:text-rose-400"
            title={t('settings.translations.clearHint')}
          >
            {t('settings.translations.clear')}
          </button>
        )}
      </td>
    </tr>
  );
}

export function LabelTranslationsModal({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [error, setError] = useState<string | null>(null);
  const [savingLabel, setSavingLabel] = useState<string | null>(null);

  const { data, isLoading, isError, error: queryError } = useQuery({
    queryKey: queryKeys.labelTranslations.used,
    queryFn: labelTranslationsApi.usedLabels,
  });

  const saveMutation = useMutation({
    mutationFn: async ({
      label,
      newLabel,
      translation,
    }: {
      label: string;
      newLabel: string | null;
      translation: string | null | undefined;
    }) => {
      // Rename first — the translation (if set in the same save)
      // must key on the new name.
      if (newLabel !== null) {
        await labelTranslationsApi.renameLabel(label, newLabel);
      }
      const key = newLabel ?? label;
      if (translation === null) {
        // Clear: remove the user's row (falls back to built-in/raw).
        const rows = await labelTranslationsApi.list();
        const normalized = key.trim().toLowerCase();
        const match = rows.find(
          (row) => row.label.trim().toLowerCase() === normalized,
        );
        if (match) await labelTranslationsApi.remove(match.id);
      } else if (translation !== undefined) {
        await labelTranslationsApi.create({ label: key, translation });
      }
    },
    onSuccess: () => {
      // A rename touches stored labels inside budgets — every cached
      // view (budgets, charts, history, the label cache) is stale.
      queryClient.invalidateQueries();
      setError(null);
    },
    onError: (err) => setError(apiErrorMessage(err)),
    onSettled: () => setSavingLabel(null),
  });

  const handleSave = (
    label: string,
    changes: {
      newLabel: string | null;
      translation: string | null | undefined;
    },
  ) => {
    setSavingLabel(label);
    saveMutation.mutate({ label, ...changes });
  };

  return (
    <Modal
      title={t('settings.translations.title')}
      onClose={onClose}
      widthClassName="max-w-3xl"
    >
      <p className="mb-4 text-sm text-gray-500 dark:text-gray-400">
        {t('settings.translations.description')}
      </p>
      {error && (
        <p className="mb-3 rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:bg-rose-950/40 dark:text-rose-300">
          {error}
        </p>
      )}
      {isError ? (
        // The list could not be loaded (e.g. backend not yet rebuilt)
        // — show why instead of spinning forever.
        <p className="mb-3 rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:bg-rose-950/40 dark:text-rose-300">
          {apiErrorMessage(queryError, t('common.errors.generic'))}
        </p>
      ) : isLoading || !data ? (
        <Spinner />
      ) : data.length === 0 ? (
        <p className="text-sm text-gray-500 dark:text-gray-500">
          {t('settings.translations.empty')}
        </p>
      ) : (
        <div className="max-h-[26rem] overflow-y-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className={tableHeadRowClass}>
                <th className="py-2 pr-4 text-left font-medium">
                  {t('settings.translations.columns.label')}
                </th>
                <th className="py-2 pr-4 text-left font-medium">
                  {t('settings.translations.columns.seen')}
                </th>
                <th className="py-2 pr-4 text-left font-medium">
                  {t('settings.translations.columns.german')}
                </th>
                <th className="py-2 text-right font-medium" />
              </tr>
            </thead>
            <tbody>
              {data.map((row) => (
                <TranslationRow
                  // Remount on translation change so the field shows the
                  // freshly saved value (the list re-fetches after saves).
                  key={`${row.label}:${row.translation ?? ''}`}
                  label={row.label}
                  occurrences={row.occurrences}
                  isIncome={row.kinds.includes('income')}
                  current={row.translation}
                  source={row.source}
                  saving={savingLabel === row.label}
                  onSave={(changes) => handleSave(row.label, changes)}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Modal>
  );
}
