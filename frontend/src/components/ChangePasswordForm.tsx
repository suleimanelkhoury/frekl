/**
 * Change Password Form — Settings page.
 *
 * Current password + new password + confirmation, validated with
 * React Hook Form + Zod (same stack as the login/register pages). On
 * success the backend invalidates every other session and returns a
 * fresh token for this one; AuthContext swaps the stored token, so the
 * user stays logged in without noticing.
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

type ChangePasswordFormData = {
  currentPassword: string;
  newPassword: string;
  confirmPassword: string;
};

export function ChangePasswordForm({
  onCancel,
}: {
  /** When given, a Cancel button collapses the form back to display. */
  onCancel?: () => void;
}) {
  const { changePassword } = useAuth();
  const { t } = useTranslation();
  const [errorMessage, setErrorMessage] = useState('');
  const [success, setSuccess] = useState(false);

  // Built per render so validation messages follow the UI language
  const changePasswordSchema = useMemo(
    () =>
      z
        .object({
          currentPassword: z
            .string()
            .min(1, t('common.validation.passwordRequired')),
          newPassword: z.string().min(8, t('common.validation.passwordMinLength')),
          confirmPassword: z.string(),
        })
        .refine((data) => data.newPassword === data.confirmPassword, {
          message: t('common.validation.passwordsDoNotMatch'),
          path: ['confirmPassword'],
        }),
    [t],
  );

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<ChangePasswordFormData>({
    resolver: zodResolver(changePasswordSchema),
  });

  const onSubmit = async (data: ChangePasswordFormData) => {
    setErrorMessage('');
    setSuccess(false);
    try {
      await changePassword({
        current_password: data.currentPassword,
        new_password: data.newPassword,
      });
      reset();
      setSuccess(true);
    } catch (err: unknown) {
      setErrorMessage(
        apiErrorMessage(err, t('settings.changePassword.error')),
      );
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <ErrorBanner message={errorMessage} />
      {success && (
        <p className="text-sm text-green-600 dark:text-green-400">
          {t('settings.changePassword.success')}
        </p>
      )}

      <div>
        <label className={fieldLabelClass}>
          {t('settings.changePassword.currentPassword')}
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

      <div>
        <label className={fieldLabelClass}>
          {t('settings.changePassword.newPassword')}
        </label>
        <input
          {...register('newPassword')}
          type="password"
          autoComplete="new-password"
          className={`w-full ${fieldInputClass}`}
          placeholder="••••••••"
        />
        {errors.newPassword && (
          <p className={fieldErrorClass}>{errors.newPassword.message}</p>
        )}
      </div>

      <div>
        <label className={fieldLabelClass}>
          {t('settings.changePassword.confirmPassword')}
        </label>
        <input
          {...register('confirmPassword')}
          type="password"
          autoComplete="new-password"
          className={`w-full ${fieldInputClass}`}
          placeholder="••••••••"
        />
        {errors.confirmPassword && (
          <p className={fieldErrorClass}>{errors.confirmPassword.message}</p>
        )}
      </div>

      <div className="flex flex-col gap-3 sm:flex-row">
        <button
          type="submit"
          disabled={isSubmitting}
          className={`${primaryButtonClass} w-full sm:w-auto`}
        >
          {isSubmitting
            ? t('settings.changePassword.submitting')
            : t('settings.changePassword.submit')}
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
