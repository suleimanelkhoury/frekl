/**
 * Change Email Form — two steps.
 *
 * Step 1 collects only the new address; submitting opens the
 * authentication prompt, which collects the current password (step-up
 * authentication). The credential change goes through only with it —
 * a stolen token alone must not be able to take over the login
 * identity. The backend receives both values in one request, as
 * before; only the collection is split.
 */

import { zodResolver } from '@hookform/resolvers/zod';
import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';
import { useAuth } from '../hooks/useAuth';
import { ErrorBanner } from './ErrorBanner';
import { Modal } from './Modal';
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

  // ── Step 2: authentication prompt ────────────
  const [authOpen, setAuthOpen] = useState(false);
  const [pendingEmail, setPendingEmail] = useState('');
  const [password, setPassword] = useState('');
  const [authError, setAuthError] = useState('');
  const [authenticating, setAuthenticating] = useState(false);

  // Built per render so validation messages follow the UI language
  const changeEmailSchema = useMemo(
    () =>
      z.object({
        newEmail: z.string().email(t('common.validation.invalidEmail')),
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

  const submitEmail = (data: ChangeEmailFormData) => {
    setErrorMessage('');
    setSuccess(false);
    setPendingEmail(data.newEmail);
    setPassword('');
    setAuthError('');
    setAuthOpen(true);
  };

  const handleAuthenticate = async () => {
    if (!password) return;
    setAuthenticating(true);
    setAuthError('');
    try {
      await changeEmail({
        new_email: pendingEmail,
        current_password: password,
      });
      setAuthOpen(false);
      reset();
      setSuccess(true);
    } catch (err: unknown) {
      setAuthError(
        apiErrorMessage(err, t('settings.changeEmail.authError')),
      );
    } finally {
      setAuthenticating(false);
    }
  };

  const closeAuth = () => setAuthOpen(false);

  return (
    <>
      {/* ── Step 1: the new address ─────────────── */}
      <form onSubmit={handleSubmit(submitEmail)} className="space-y-4">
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

        <div className="flex flex-col gap-3 sm:flex-row">
          <button
            type="submit"
            disabled={isSubmitting}
            className={`${primaryButtonClass} w-full sm:w-auto`}
          >
            {t('settings.changeEmail.submit')}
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

      {/* ── Step 2: authenticate ────────────────── */}
      {authOpen && (
        <Modal
          title={t('settings.changeEmail.authTitle')}
          onClose={closeAuth}
          widthClassName="max-w-sm"
        >
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAuthenticate();
            }}
            className="space-y-4"
          >
            <div>
              <label className={fieldLabelClass}>
                {t('settings.changeEmail.authLabel')}
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                autoFocus
                className={`w-full ${fieldInputClass}`}
              />
            </div>

            <ErrorBanner message={authError} />

            <div className="flex flex-col gap-3 sm:flex-row">
              <button
                type="submit"
                disabled={authenticating || !password}
                className={`${primaryButtonClass} w-full sm:w-auto`}
              >
                {authenticating
                  ? t('settings.changeEmail.submitting')
                  : t('common.actions.confirm')}
              </button>
              <button
                type="button"
                onClick={closeAuth}
                className={`${neutralButtonClass} w-full sm:w-auto`}
              >
                {t('common.actions.cancel')}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
