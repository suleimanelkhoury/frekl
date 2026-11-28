/**
 * AddRowForm — the shared inline "create a row" form (label + SOLL + IST).
 *
 * Used by the budget detail page (income section) and CategorySection
 * (expense items), which previously duplicated the same three inputs,
 * the spread-update handlers, and the submit button. The form owns its
 * own state and unmounts on success/close, so a fresh one starts blank
 * every time.
 */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  fieldInputCompactClass,
  primaryButtonCompactClass,
} from '../utils/ui';

export interface AddRowValues {
  label: string;
  projected: string;
  actual: string;
}

interface AddRowFormProps {
  /** Called with the typed values; the parent runs the mutation. */
  onSubmit: (values: AddRowValues) => void;
  /** Disables the submit button while the mutation is in flight. */
  isPending: boolean;
  /** Placeholder for the label input (i18n'd by the caller). */
  labelPlaceholder: string;
  /** Layout classes for the form element (spacing/borders differ per site). */
  className: string;
  /** Placeholder for the SOLL/IST number inputs (defaults to SOLL/IST). */
  projectedPlaceholder?: string;
  actualPlaceholder?: string;
}

export function AddRowForm({
  onSubmit,
  isPending,
  labelPlaceholder,
  className,
  projectedPlaceholder = 'SOLL',
  actualPlaceholder = 'IST',
}: AddRowFormProps) {
  const { t } = useTranslation();
  const [values, setValues] = useState<AddRowValues>({
    label: '',
    projected: '0',
    actual: '0',
  });

  const setField = (field: keyof AddRowValues, value: string) =>
    setValues((prev) => ({ ...prev, [field]: value }));

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit(values);
      }}
      className={className}
    >
      <input
        type="text"
        value={values.label}
        onChange={(e) => setField('label', e.target.value)}
        placeholder={labelPlaceholder}
        required
        className={`flex-1 ${fieldInputCompactClass}`}
      />
      <input
        type="number"
        value={values.projected}
        onChange={(e) => setField('projected', e.target.value)}
        placeholder={projectedPlaceholder}
        step="0.01"
        className={`w-24 ${fieldInputCompactClass}`}
      />
      <input
        type="number"
        value={values.actual}
        onChange={(e) => setField('actual', e.target.value)}
        placeholder={actualPlaceholder}
        step="0.01"
        className={`w-24 ${fieldInputCompactClass}`}
      />
      <button
        type="submit"
        disabled={isPending}
        className={primaryButtonCompactClass}
      >
        {t('detail.page.add')}
      </button>
    </form>
  );
}
