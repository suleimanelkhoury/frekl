/**
 * Settings → Data — backup download and restore. The download row
 * runs inline (spinner replaces the chevron while busy); restore
 * opens its modal, which walks through file, mode, and confirmation.
 */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { backupApi } from '../../api';
import { RestoreBackupModal } from '../../components/RestoreBackupModal';
import { SettingsActionRow } from '../../components/SettingsRows';
import { rowListCardClass, sectionHeadingClass } from '../../utils/ui';

export function SettingsDataPage() {
  const { t } = useTranslation();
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

  return (
    <div>
      <h2 className={sectionHeadingClass}>
        {t('settings.sections.data.title')}
      </h2>

      <div className={rowListCardClass}>
        <SettingsActionRow
          title={t('settings.backup.download')}
          description={t('settings.backup.downloadDesc')}
          onClick={handleDownloadBackup}
          busy={downloading}
        />
        <SettingsActionRow
          title={t('settings.backup.restore')}
          description={t('settings.backup.restoreDesc')}
          onClick={() => setRestoreOpen(true)}
        />
        {downloadError && (
          <p className="px-5 py-3 text-xs text-red-600 dark:text-red-400">
            {t('settings.backup.downloadError')}
          </p>
        )}
      </div>

      {/* ── Restore backup modal ──────────────── */}
      {restoreOpen && (
        <RestoreBackupModal onClose={() => setRestoreOpen(false)} />
      )}
    </div>
  );
}
