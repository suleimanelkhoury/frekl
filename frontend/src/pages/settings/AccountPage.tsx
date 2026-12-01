/**
 * Settings → Account — profile summary plus the change-email and
 * change-password forms. A dedicated task page, so the forms are
 * directly visible (progressive disclosure would only add clicks —
 * the page IS the "manage your account" destination).
 */

import { useTranslation } from 'react-i18next';
import { useAuth } from '../../hooks/useAuth';
import { ChangeEmailForm } from '../../components/ChangeEmailForm';
import { ChangePasswordForm } from '../../components/ChangePasswordForm';
import { formatDate } from '../../utils/format';
import { panelCardClass, sectionHeadingClass } from '../../utils/ui';

const cardTitleClass =
  'text-sm font-semibold text-gray-900 dark:text-white';

export function SettingsAccountPage() {
  const { user } = useAuth();
  const { t } = useTranslation();

  return (
    <div>
      <h2 className={sectionHeadingClass}>
        {t('settings.sections.account.title')}
      </h2>

      <div className="space-y-4">
        {/* ── Profile ───────────────────────────── */}
        <section className={panelCardClass}>
          <p className="text-sm font-semibold text-gray-900 dark:text-white">
            {user?.email}
          </p>
          <p className="mt-1 text-xs text-gray-500 dark:text-gray-500">
            {user?.created_at
              ? `${t('settings.profile.memberSince')} ${formatDate(user.created_at)}`
              : t('settings.profile.noDate')}
          </p>
        </section>

        {/* ── Change email ──────────────────────── */}
        <section className={panelCardClass}>
          <h3 className={`mb-4 ${cardTitleClass}`}>
            {t('settings.changeEmail.title')}
          </h3>
          <ChangeEmailForm />
        </section>

        {/* ── Change password ───────────────────── */}
        <section className={panelCardClass}>
          <h3 className={cardTitleClass}>
            {t('settings.changePassword.title')}
          </h3>
          <p className="mb-4 text-xs text-gray-500 dark:text-gray-500">
            {t('settings.changePassword.hint')}
          </p>
          <ChangePasswordForm />
        </section>
      </div>
    </div>
  );
}
