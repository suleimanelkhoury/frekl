/**
 * Settings → Account — profile summary plus on-demand change forms.
 *
 * One row-list card: the email row (address + member since) and the
 * password row (with the "signs out other devices" hint). Clicking a
 * row reveals its change form below it, divided off; only one form is
 * open at a time — each sensitive change re-authenticates with the
 * current password, so two open forms would ask for it twice on one
 * screen. Clicking the row again (or Cancel in the form) collapses it.
 */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../hooks/useAuth';
import { ChangeEmailForm } from '../../components/ChangeEmailForm';
import { ChangePasswordForm } from '../../components/ChangePasswordForm';
import { SettingsActionRow } from '../../components/SettingsRows';
import { formatDate } from '../../utils/format';
import { rowListCardClass } from '../../utils/ui';

/** Which change form is expanded — one at a time. */
type OpenForm = 'email' | 'password' | null;

const cardTitleClass =
  'text-sm font-semibold text-gray-900 dark:text-white';

export function SettingsAccountPage() {
  const { user } = useAuth();
  const { t } = useTranslation();
  const [openForm, setOpenForm] = useState<OpenForm>(null);

  const toggle = (form: Exclude<OpenForm, null>) =>
    setOpenForm((open) => (open === form ? null : form));

  return (
    <div className={rowListCardClass}>
      {/* ── Email (display ↔ edit) ─────────────── */}
      <SettingsActionRow
        title={user?.email ?? ''}
        description={
          user?.created_at
            ? `${t('settings.profile.memberSince')} ${formatDate(user.created_at)}`
            : t('settings.profile.noDate')
        }
        onClick={() => toggle('email')}
      />
      {openForm === 'email' && (
        <div className="px-5 py-4">
          <h3 className={`mb-4 ${cardTitleClass}`}>
            {t('settings.changeEmail.title')}
          </h3>
          <ChangeEmailForm onCancel={() => setOpenForm(null)} />
        </div>
      )}

      {/* ── Password (display ↔ edit) ──────────── */}
      <SettingsActionRow
        title={t('settings.profile.password')}
        description={t('settings.changePassword.hint')}
        onClick={() => toggle('password')}
      />
      {openForm === 'password' && (
        <div className="px-5 py-4">
          <h3 className={`mb-4 ${cardTitleClass}`}>
            {t('settings.changePassword.title')}
          </h3>
          <ChangePasswordForm onCancel={() => setOpenForm(null)} />
        </div>
      )}
    </div>
  );
}
