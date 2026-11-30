/**
 * LanguageSwitcher — select for the UI language (English / Deutsch).
 *
 * The choice takes effect immediately (react-i18next re-renders every
 * translated component) and is persisted to localStorage — see
 * src/i18n/index.ts. Rendered bare (no label/hint): the Settings page
 * embeds it in a row whose title serves as the label.
 */

import { useTranslation } from 'react-i18next';
import { changeLanguage, LANGUAGES, type LanguageCode } from '../i18n';
import { fieldInputClass } from '../utils/ui';

export function LanguageSwitcher() {
  const { i18n, t } = useTranslation();

  return (
    <select
      id="language"
      value={i18n.language}
      onChange={(e) => changeLanguage(e.target.value as LanguageCode)}
      aria-label={t('settings.language.title')}
      className={`block w-full ${fieldInputClass}`}
    >
      {LANGUAGES.map((lang) => (
        <option key={lang.code} value={lang.code}>
          {lang.label}
        </option>
      ))}
    </select>
  );
}
