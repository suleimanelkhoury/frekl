/**
 * Settings → Round-up — where the calculator's round-up difference
 * lands. A category/row name pair, matched against the active budget
 * when amounts are committed (names are per-month; the pair is the
 * stable identity across months). Empty = the built-in default: the
 * "MSCI World" row in the investments category.
 *
 * Two dependent selects: picking a category loads the row labels that
 * exist for it across the user's budgets. Saving validates the pair
 * server-side (it must exist somewhere) — a row you haven't booked
 * yet can't be chosen. "Reset to default" clears the setting.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { goalsApi, settingsApi } from '../../api';
import { ErrorBanner } from '../../components/ErrorBanner';
import { apiErrorMessage } from '../../utils/apiError';
import { categoryDisplayName } from '../../utils/categoryDisplay';
import { queryKeys } from '../../utils/queryKeys';
import {
  fieldInputClass,
  fieldLabelClass,
  neutralButtonClass,
  primaryButtonClass,
  rowListCardClass,
} from '../../utils/ui';

const mutedClass = 'text-sm text-gray-500 dark:text-gray-400';

export function SettingsRoundUpPage() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();

  const { data: setting, isLoading } = useQuery({
    queryKey: queryKeys.roundUpSetting,
    queryFn: settingsApi.getRoundUp,
  });
  const { data: categoryNames } = useQuery({
    queryKey: queryKeys.goalCategoryNames,
    queryFn: goalsApi.categoryNames,
  });

  const [category, setCategory] = useState('');
  const [rowLabel, setRowLabel] = useState('');
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const rowsQuery = useQuery({
    queryKey: queryKeys.roundUpRows(category),
    queryFn: () => settingsApi.listRoundUpRows(category),
    enabled: category !== '',
  });

  const invalidate = () =>
    queryClient.invalidateQueries({ queryKey: queryKeys.roundUpSetting });

  const saveMutation = useMutation({
    mutationFn: () =>
      settingsApi.updateRoundUp({
        category_name: category,
        row_label: rowLabel,
      }),
    onSuccess: () => {
      invalidate();
      setCategory('');
      setRowLabel('');
      setSaved(true);
    },
    onError: (err) => {
      setSaved(false);
      setError(apiErrorMessage(err));
    },
  });

  const resetMutation = useMutation({
    mutationFn: () => settingsApi.resetRoundUp(),
    onSuccess: () => {
      invalidate();
      setSaved(true);
    },
    onError: (err) => {
      setSaved(false);
      setError(apiErrorMessage(err));
    },
  });

  const isConfigured = !!setting?.category_name && !!setting.row_label;
  const pending =
    saveMutation.isPending || resetMutation.isPending || isLoading;

  const save = () => {
    setSaved(false);
    setError(null);
    if (!category || !rowLabel) {
      setError(t('settings.roundUp.errors.incomplete'));
      return;
    }
    saveMutation.mutate();
  };

  return (
    <div className={rowListCardClass}>
      <ErrorBanner message={error} className="mb-4" />

      {/* ── Current target ─────────────────────── */}
      <div className="px-5 py-4">
        <p className={mutedClass}>{t('settings.roundUp.current')}</p>
        <p className="mt-1 text-sm font-medium text-gray-900 dark:text-white">
          {isLoading
            ? '…'
            : isConfigured
              ? `${categoryDisplayName(setting!.category_name!)} → ${setting!.row_label}`
              : t('settings.roundUp.default')}
        </p>
      </div>

      {/* ── Choose a new target ────────────────── */}
      <div className="space-y-4 px-5 py-4">
        <div>
          <label htmlFor="roundup-category" className={fieldLabelClass}>
            {t('settings.roundUp.categoryLabel')}
          </label>
          <select
            id="roundup-category"
            value={category}
            onChange={(e) => {
              setCategory(e.target.value);
              setRowLabel('');
              setSaved(false);
              setError(null);
            }}
            className={fieldInputClass}
          >
            <option value="">
              {t('settings.roundUp.categoryPlaceholder')}
            </option>
            {(categoryNames ?? []).map((name) => (
              <option key={name} value={name}>
                {categoryDisplayName(name)}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="roundup-row" className={fieldLabelClass}>
            {t('settings.roundUp.rowLabel')}
          </label>
          <select
            id="roundup-row"
            value={rowLabel}
            onChange={(e) => {
              setRowLabel(e.target.value);
              setSaved(false);
              setError(null);
            }}
            disabled={category === ''}
            className={fieldInputClass}
          >
            <option value="">
              {category === ''
                ? t('settings.roundUp.rowPlaceholderCategory')
                : t('settings.roundUp.rowPlaceholder')}
            </option>
            {(rowsQuery.data ?? []).map((label) => (
              <option key={label} value={label}>
                {label}
              </option>
            ))}
          </select>
          <p className={`mt-1 ${mutedClass}`}>{t('settings.roundUp.hint')}</p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={save}
            disabled={pending}
            className={primaryButtonClass}
          >
            {t('settings.roundUp.save')}
          </button>
          {isConfigured && (
            <button
              type="button"
              onClick={() => resetMutation.mutate()}
              disabled={pending}
              className={neutralButtonClass}
            >
              {t('settings.roundUp.reset')}
            </button>
          )}
          {saved && !error && (
            <span className="text-sm font-medium text-teal-600 dark:text-teal-400">
              {t('settings.roundUp.saved')}
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
