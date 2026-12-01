/**
 * Settings → Appearance — theme (light/dark) and interface language.
 *
 * Both controls apply immediately and reverse easily — autosave
 * semantics (isolated, low-risk preferences), so there is no Save
 * button. The header's quick theme toggle stays; this is the
 * discoverable home of the same preference.
 */

import { useTranslation } from 'react-i18next';
import { useTheme } from '../../hooks/useTheme';
import { LanguageSwitcher } from '../../components/LanguageSwitcher';
import {
  panelCardClass,
  pillButtonClass,
  sectionHeadingClass,
} from '../../utils/ui';

const cardTitleClass =
  'text-sm font-semibold text-gray-900 dark:text-white';

export function SettingsAppearancePage() {
  const { theme, setTheme } = useTheme();
  const { t } = useTranslation();

  return (
    <div>
      <h2 className={sectionHeadingClass}>
        {t('settings.sections.appearance.title')}
      </h2>

      <div className="space-y-4">
        {/* ── Theme ─────────────────────────────── */}
        <section className={panelCardClass}>
          <h3 className={`mb-4 ${cardTitleClass}`}>
            {t('settings.appearance.theme')}
          </h3>
          <div className="inline-flex gap-2">
            <button
              type="button"
              onClick={() => setTheme('light')}
              aria-pressed={theme === 'light'}
              className={pillButtonClass(theme === 'light')}
            >
              {t('common.theme.light')}
            </button>
            <button
              type="button"
              onClick={() => setTheme('dark')}
              aria-pressed={theme === 'dark'}
              className={pillButtonClass(theme === 'dark')}
            >
              {t('common.theme.dark')}
            </button>
          </div>
        </section>

        {/* ── Language ──────────────────────────── */}
        <section className={panelCardClass}>
          <h3 className={`mb-4 ${cardTitleClass}`}>
            {t('settings.language.title')}
          </h3>
          <div className="max-w-xs">
            <LanguageSwitcher />
          </div>
        </section>
      </div>
    </div>
  );
}
