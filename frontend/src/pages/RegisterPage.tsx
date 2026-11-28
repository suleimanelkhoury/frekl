/**
 * Register Page — email + password + confirm password.
 *
 * Uses React Hook Form + Zod for validation. On success, redirects to
 * the dashboard (auto-login after registration).
 */

import { zodResolver } from '@hookform/resolvers/zod';
import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { z } from 'zod';
import { useAuth } from '../hooks/useAuth';
import { ErrorBanner } from '../components/ErrorBanner';
import { LogoMark } from '../components/Logo';
import {
  fieldErrorClass,
  fieldInputClass,
  fieldLabelClass,
  primaryButtonClass,
} from '../utils/ui';

type RegisterFormData = {
  email: string;
  password: string;
  confirmPassword: string;
};

export function RegisterPage() {
  const { register: registerUser } = useAuth();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [errorMessage, setErrorMessage] = useState('');

  // Built per render so validation messages follow the UI language
  const registerSchema = useMemo(
    () =>
      z
        .object({
          email: z.string().email(t('common.validation.invalidEmail')),
          password: z
            .string()
            .min(8, t('common.validation.passwordMinLength')),
          confirmPassword: z.string(),
        })
        .refine((data) => data.password === data.confirmPassword, {
          message: t('common.validation.passwordsDoNotMatch'),
          path: ['confirmPassword'],
        }),
    [t],
  );

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (data: RegisterFormData) => {
    setErrorMessage('');
    try {
      await registerUser({ email: data.email, password: data.password });
      navigate('/');
    } catch (err: unknown) {
      const message =
        err instanceof Error
          ? err.message
          : t('common.errors.registrationFailed');
      setErrorMessage(message);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 px-4 dark:bg-gray-950">
      <div className="w-full max-w-md">
        <div className="rounded-2xl bg-white p-8 shadow-lg dark:bg-gray-800">
          <div className="mb-6 flex justify-center">
            <LogoMark variant="light" size={64} />
          </div>
          <h1 className="mb-6 text-center text-2xl font-bold text-gray-900 dark:text-white">
            {t('auth.register.title')}
          </h1>

          <ErrorBanner message={errorMessage} className="mb-4" />

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className={fieldLabelClass}>
                {t('auth.register.email')}
              </label>
              <input
                {...register('email')}
                type="email"
                className={`w-full ${fieldInputClass}`}
                placeholder={t('auth.register.emailPlaceholder')}
              />
              {errors.email && (
                <p className={fieldErrorClass}>
                  {errors.email.message}
                </p>
              )}
            </div>

            <div>
              <label className={fieldLabelClass}>
                {t('auth.register.password')}
              </label>
              <input
                {...register('password')}
                type="password"
                className={`w-full ${fieldInputClass}`}
                placeholder={t('auth.register.passwordPlaceholder')}
              />
              {errors.password && (
                <p className={fieldErrorClass}>
                  {errors.password.message}
                </p>
              )}
            </div>

            <div>
              <label className={fieldLabelClass}>
                {t('auth.register.confirmPassword')}
              </label>
              <input
                {...register('confirmPassword')}
                type="password"
                className={`w-full ${fieldInputClass}`}
                placeholder={t('auth.register.confirmPasswordPlaceholder')}
              />
              {errors.confirmPassword && (
                <p className={fieldErrorClass}>
                  {errors.confirmPassword.message}
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className={`w-full ${primaryButtonClass}`}
            >
              {isSubmitting
                ? t('common.actions.creatingAccount')
                : t('common.actions.register')}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-gray-600 dark:text-gray-400">
            {t('auth.switch.hasAccount')}{' '}
            <Link
              to="/login"
              className="font-semibold text-brand-600 hover:text-brand-700 dark:text-brand-400 dark:hover:text-brand-300"
            >
              {t('common.actions.logIn')}
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
