/**
 * Settings → Account — profile summary plus on-demand change forms.
 *
 * Values are displayed read-only; "Change email" / "Change password"
 * reveal their form in place. Only one form is open at a time — each
 * sensitive change re-authenticates with the current password, so two
 * open forms would ask for it twice on one screen. Cancel collapses
 * back to the display state.
 */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../hooks/useAuth';
import { ChangeEmailForm } from '../../components/ChangeEmailForm';
import { ChangePasswordForm } from '../../components/ChangePasswordForm';
import { formatDate } from '../../utils/format';
import {
  neutralButtonClass,
  panelCardClass,
  sectionHeadingClass,
} from '../../utils/ui';

/** Which change form is expanded — one at a time. */
type OpenForm = 'email' | 'password' | null;

const cardTitleClass =
  'text-sm font-semibold text-gray-900 dark:text-white';

export function SettingsAccountPage() {
  const { user } = useAuth();
  const { t } = useTranslation();
  const [openForm, setOpenForm] = useState<OpenForm>(null);

  return (
    <div>
      <h2 className={sectionHeadingClass}>
        {t('settings.sections.account.title')}
      </h2>

      <div className="space-y-4">
        {/* ── Email (display ↔ edit) ─────────────── */}
        <section className={panelCardClass}>
          <p className="text-sm font-semibold text-gray-900 dark:text-white">
            {user?.email}
          </p>
          <p className="mt-1 text-xs text-gray-500 dark:text-gray-500">
            {user?.created_at
              ? `${t('settings.profile.memberSince')} ${formatDate(user.created_at)}`
              : t('settings.profile.noDate')}
          </p>

          {openForm === 'email' ? (
            <div className="mt-4 border-t border-gray-200 pt-4 dark:border-gray-700">
              <h3 className={`mb-4 ${cardTitleClass}`}>
                {t('settings.changeEmail.title')}
              </h3>
              <ChangeEmailForm onCancel={() => setOpenForm(null)} />
            </div>
          ) : (
            <button
              type="button"
              onClick={() => setOpenForm('email')}
              className={`${neutralButtonClass} mt-4 w-full sm:w-auto`}
            >
              {t('settings.changeEmail.title')}
            </button>
          )}
        </section>

        {/* ── Password (display ↔ edit) ──────────── */}
        <section className={panelCardClass}>
          <h3 className={cardTitleClass}>
            {t('settings.profile.password')}
          </h3>
          <p className="mt-1 mb-4 text-xs text-gray-500 dark:text-gray-500">
            {t('settings.changePassword.hint')}
          </p>

          {openForm === 'password' ? (
            <ChangePasswordForm onCancel={() => setOpenForm(null)} />
          ) : (
            <button
              type="button"
              onClick={() => setOpenForm('password')}
              className={`${neutralButtonClass} w-full sm:w-auto`}
            >
              {t('settings.changePassword.title')}
            </button>
          )}
        </section>
      </div>
    </div>
  );
}
