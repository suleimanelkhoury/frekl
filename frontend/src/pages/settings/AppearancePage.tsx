/**
 * Settings → Appearance — theme (light/dark) and interface language.
 *
 * One row-list card, one preference per divided row; each control
 * applies immediately and reverses easily — autosave semantics
 * (isolated, low-risk preferences), so there is no Save button. The
 * header's quick theme toggle stays; this is the discoverable home of
 * the same preference.
 */

import { useTranslation } from 'react-i18next';
import { useSeasonalArt } from '../../hooks/useSeasonalArt';
import { useTheme } from '../../hooks/useTheme';
import { LanguageSwitcher } from '../../components/LanguageSwitcher';
import { rowListCardClass, pillButtonClass } from '../../utils/ui';

const rowLabelClass = 'text-sm font-medium text-gray-900 dark:text-white';
const rowDescClass = 'mt-0.5 text-xs text-gray-500 dark:text-gray-400';

export function SettingsAppearancePage() {
  const { theme, setTheme } = useTheme();
  const [seasonalArt, setSeasonalArt] = useSeasonalArt();
  const { t } = useTranslation();

  return (
    <div className={rowListCardClass}>
      {/* ── Theme ─────────────────────────────── */}
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3 px-5 py-4">
        <span className={rowLabelClass}>{t('settings.appearance.theme')}</span>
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
      </div>

      {/* ── Language ──────────────────────────── */}
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3 px-5 py-4">
        <span className={rowLabelClass}>{t('settings.language.title')}</span>
        <div className="w-44">
          <LanguageSwitcher />
        </div>
      </div>

      {/* ── Seasonal card art ─────────────────── */}
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3 px-5 py-4">
        <div>
          <span className={rowLabelClass}>
            {t('settings.appearance.seasonalArt')}
          </span>
          <p className={rowDescClass}>
            {t('settings.appearance.seasonalArtDesc')}
          </p>
        </div>
        <div className="inline-flex gap-2">
          <button
            type="button"
            onClick={() => setSeasonalArt(true)}
            aria-pressed={seasonalArt}
            className={pillButtonClass(seasonalArt)}
          >
            {t('settings.appearance.on')}
          </button>
          <button
            type="button"
            onClick={() => setSeasonalArt(false)}
            aria-pressed={!seasonalArt}
            className={pillButtonClass(!seasonalArt)}
          >
            {t('settings.appearance.off')}
          </button>
        </div>
      </div>
    </div>
  );
}
