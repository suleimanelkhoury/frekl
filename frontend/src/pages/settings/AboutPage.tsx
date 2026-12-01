/**
 * Settings → About — the app's identity card: what's running (build
 * version), where it lives (GitHub repository), and the license.
 * Pure display — static facts, no forms and no save state.
 */

import { useTranslation } from 'react-i18next';
import { GithubIcon } from '../../components/Icons';
import { rowListCardClass } from '../../utils/ui';

/** The project's public home — also where issues and releases live. */
const GITHUB_URL = 'https://github.com/suleimanelkhoury/frekl';

const rowLabelClass = 'text-sm text-gray-500 dark:text-gray-400';
const rowValueClass = 'text-sm font-medium text-gray-900 dark:text-white';
const externalLinkClass =
  'font-semibold text-brand-600 hover:text-brand-700 dark:text-brand-400 dark:hover:text-brand-300';

export function SettingsAboutPage() {
  const { t } = useTranslation();

  return (
    <div className={rowListCardClass}>
      <div className="flex items-center justify-between gap-4 px-5 py-4">
        <span className={rowLabelClass}>{t('settings.about.version')}</span>
        <span className={rowValueClass}>{__APP_VERSION__}</span>
      </div>

      <div className="flex items-center justify-between gap-4 px-5 py-4">
        <span className={rowLabelClass}>{t('settings.about.license')}</span>
        <a
          href={`${GITHUB_URL}/blob/master/LICENSE`}
          target="_blank"
          rel="noopener noreferrer"
          className={rowValueClass + ' ' + externalLinkClass}
        >
          MIT
        </a>
      </div>

      <div className="flex items-center justify-between gap-4 px-5 py-4">
        <span className={rowLabelClass}>{t('settings.about.sourceCode')}</span>
        <a
          href={GITHUB_URL}
          target="_blank"
          rel="noopener noreferrer"
          className={`inline-flex items-center gap-1.5 ${rowValueClass} ${externalLinkClass}`}
        >
          <GithubIcon size={14} />
          suleimanelkhoury/frekl
        </a>
      </div>
    </div>
  );
}
