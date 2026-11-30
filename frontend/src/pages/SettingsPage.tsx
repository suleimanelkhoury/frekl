/**
 * Settings Page — profile summary and a compact row list.
 *
 * The page is a stack of cards, each a list of rows (no section prose
 * — the modals carry their own explanations):
 * - profile summary: email + member since
 * - account rows: change email / change password expand into their
 *   forms (CollapsibleSection); language has an inline switcher
 * - tool rows: budget analysis, subscriptions, row-label translations
 *   (each opens its modal)
 * - data rows: backup download / restore
 * - a red logout row
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../hooks/useAuth';
import { backupApi } from '../api';
import { BudgetAnalysisModal } from '../components/BudgetAnalysisModal';
import { ChangeEmailForm } from '../components/ChangeEmailForm';
import { ChangePasswordForm } from '../components/ChangePasswordForm';
import { LanguageSwitcher } from '../components/LanguageSwitcher';
import { LabelTranslationsModal } from '../components/LabelTranslationsModal';
import { RecurringItemsModal } from '../components/RecurringItemsModal';
import { RestoreBackupModal } from '../components/RestoreBackupModal';
import {
  CollapsibleSection,
  SettingsActionRow,
} from '../components/SettingsRows';
import { formatDate } from '../utils/format';
import { panelCardClass, pageTitleClass } from '../utils/ui';

/** Row-list card — same panel look as panelCardClass, but the padding
 * lives on the rows (the card only supplies the divide-y separators). */
const rowCardClass =
  'divide-y divide-gray-200 rounded-2xl border border-gray-200 bg-white shadow-sm dark:divide-gray-700 dark:border-gray-700 dark:bg-gray-800';

export function SettingsPage() {
  const { user, logout } = useAuth();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [analysisOpen, setAnalysisOpen] = useState(false);
  const [subscriptionsOpen, setSubscriptionsOpen] = useState(false);
  const [translationsOpen, setTranslationsOpen] = useState(false);
  const [restoreOpen, setRestoreOpen] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState(false);

  const handleDownloadBackup = async () => {
    setDownloading(true);
    setDownloadError(false);
    try {
      await backupApi.download();
    } catch {
      setDownloadError(true);
    } finally {
      setDownloading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="max-w-2xl">
      <h1 className={pageTitleClass}>
        {t('settings.title')}
      </h1>

      {/* ── Profile ───────────────────────────── */}
      <div className={`${panelCardClass} mb-4`}>
        <p className="text-sm font-semibold text-gray-900 dark:text-white">
          {user?.email}
        </p>
        <p className="mt-1 text-xs text-gray-500 dark:text-gray-500">
          {user?.created_at
            ? `${t('settings.profile.memberSince')} ${formatDate(user.created_at)}`
            : t('settings.profile.noDate')}
        </p>
      </div>

      {/* ── Account ───────────────────────────── */}
      <div className={`${rowCardClass} mb-4`}>
        <CollapsibleSection title={t('settings.changeEmail.title')}>
          <ChangeEmailForm />
        </CollapsibleSection>
        <CollapsibleSection title={t('settings.changePassword.title')}>
          <p className="mb-4 text-sm text-gray-500 dark:text-gray-500">
            {t('settings.changePassword.hint')}
          </p>
          <ChangePasswordForm />
        </CollapsibleSection>
        <div className="flex items-center justify-between px-5 py-3">
          <span className="text-sm font-medium text-gray-900 dark:text-white">
            {t('settings.language.title')}
          </span>
          <div className="w-40">
            <LanguageSwitcher />
          </div>
        </div>
      </div>

      {/* ── Tools ─────────────────────────────── */}
      <div className={`${rowCardClass} mb-4`}>
        <SettingsActionRow
          title={t('settings.analysis.title')}
          onClick={() => setAnalysisOpen(true)}
        />
        <SettingsActionRow
          title={t('settings.subscriptions.title')}
          onClick={() => setSubscriptionsOpen(true)}
        />
        <SettingsActionRow
          title={t('settings.translations.title')}
          onClick={() => setTranslationsOpen(true)}
        />
      </div>

      {/* ── Backup & restore ──────────────────── */}
      <div className={`${rowCardClass} mb-4`}>
        <SettingsActionRow
          title={t('settings.backup.download')}
          onClick={handleDownloadBackup}
          busy={downloading}
        />
        <SettingsActionRow
          title={t('settings.backup.restore')}
          onClick={() => setRestoreOpen(true)}
        />
        {downloadError && (
          <p className="px-5 py-3 text-xs text-red-600 dark:text-red-400">
            {t('settings.backup.downloadError')}
          </p>
        )}
      </div>

      {/* ── Logout ────────────────────────────── */}
      <div className={rowCardClass}>
        <SettingsActionRow
          title={t('settings.logout.title')}
          onClick={handleLogout}
          danger
        />
      </div>

      {/* ── Budget analysis modal ─────────────── */}
      {analysisOpen && (
        <BudgetAnalysisModal onClose={() => setAnalysisOpen(false)} />
      )}

      {/* ── Subscriptions modal ───────────────── */}
      {subscriptionsOpen && (
        <RecurringItemsModal onClose={() => setSubscriptionsOpen(false)} />
      )}
      {translationsOpen && (
        <LabelTranslationsModal onClose={() => setTranslationsOpen(false)} />
      )}

      {/* ── Restore backup modal ──────────────── */}
      {restoreOpen && (
        <RestoreBackupModal onClose={() => setRestoreOpen(false)} />
      )}
    </div>
  );
}
