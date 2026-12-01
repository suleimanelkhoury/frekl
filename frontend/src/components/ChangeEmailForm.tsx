/**
 * Change Email Form — Settings page.
 *
 * New email address + current password (the credential that authorizes
 * the change), validated with React Hook Form + Zod. Unlike a password
 * change, existing sessions stay valid — the token binds to the user
 * id, so only the displayed email needs updating afterwards.
 */

import { zodResolver } from '@hookform/resolvers/zod';
import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';
import { useAuth } from '../hooks/useAuth';
import { ErrorBanner } from './ErrorBanner';
import { apiErrorMessage } from '../utils/apiError';
import {
  fieldErrorClass,
  fieldInputClass,
  fieldLabelClass,
  neutralButtonClass,
  primaryButtonClass,
} from '../utils/ui';

type ChangeEmailFormData = {
  newEmail: string;
  currentPassword: string;
};

export function ChangeEmailForm({
  onCancel,
}: {
  /** When given, a Cancel button collapses the form back to display. */
  onCancel?: () => void;
}) {
  const { changeEmail } = useAuth();
  const { t } = useTranslation();
  const [errorMessage, setErrorMessage] = useState('');
  const [success, setSuccess] = useState(false);

  // Built per render so validation messages follow the UI language
  const changeEmailSchema = useMemo(
    () =>
      z.object({
        newEmail: z.string().email(t('common.validation.invalidEmail')),
        currentPassword: z
          .string()
          .min(1, t('common.validation.passwordRequired')),
      }),
    [t],
  );

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ChangeEmailFormData>({
    resolver: zodResolver(changeEmailSchema),
  });

  const onSubmit = async (data: ChangeEmailFormData) => {
    setErrorMessage('');
    setSuccess(false);
    try {
      await changeEmail({
        new_email: data.newEmail,
        current_password: data.currentPassword,
      });
      reset();
      setSuccess(true);
    } catch (err: unknown) {
      setErrorMessage(apiErrorMessage(err, t('settings.changeEmail.error')));
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <ErrorBanner message={errorMessage} />
      {success && (
        <p className="text-sm text-green-600 dark:text-green-400">
          {t('settings.changeEmail.success')}
        </p>
      )}

      <div>
        <label className={fieldLabelClass}>
          {t('settings.changeEmail.newEmail')}
        </label>
        <input
          {...register('newEmail')}
          type="email"
          autoComplete="email"
          className={`w-full ${fieldInputClass}`}
        />
        {errors.newEmail && (
          <p className={fieldErrorClass}>{errors.newEmail.message}</p>
        )}
      </div>

      <div>
        <label className={fieldLabelClass}>
          {t('settings.changeEmail.currentPassword')}
        </label>
        <input
          {...register('currentPassword')}
          type="password"
          autoComplete="current-password"
          className={`w-full ${fieldInputClass}`}
          placeholder="••••••••"
        />
        {errors.currentPassword && (
          <p className={fieldErrorClass}>{errors.currentPassword.message}</p>
        )}
      </div>

      <div className="flex flex-col gap-3 sm:flex-row">
        <button
          type="submit"
          disabled={isSubmitting}
          className={`${primaryButtonClass} w-full sm:w-auto`}
        >
          {isSubmitting
            ? t('settings.changeEmail.submitting')
            : t('settings.changeEmail.submit')}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className={`${neutralButtonClass} w-full sm:w-auto`}
          >
            {t('common.actions.cancel')}
          </button>
        )}
      </div>
    </form>
  );
}
