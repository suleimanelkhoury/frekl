/**
 * Display names for the template's fixed categories.
 *
 * Mirrors the backend's excel_layout.CATEGORY_NAME_TRANSLATIONS (keep
 * in sync): in the English UI the fixed German category names show
 * their English counterparts — the same mapping the English Excel/PDF
 * export uses. Everything else (unknown categories, item/income
 * labels) is user data and is shown exactly as stored; the German UI
 * always shows the stored name.
 */
import i18n from '../i18n';

const CATEGORY_NAME_TRANSLATIONS: Record<string, string> = {
  wohnen: 'Housing',
  transport: 'Transportation',
  essen: 'Food',
  versicherung: 'Insurance',
  investitionen: 'Investments',
  haustiere: 'Pets',
  geschenke: 'Gifts',
  'persönliche pflege': 'Personal Care',
  'bank konto': 'Bank Account',
  bankkonto: 'Bank Account',
  bank: 'Bank',
  steuer: 'Taxes',
  steuern: 'Taxes',
  lebensmittel: 'Groceries',
  freizeit: 'Leisure',
  gesundheit: 'Health',
  spenden: 'Donations',
  bildung: 'Education',
};

/**
 * Display name for a stored category name: the English counterpart for
 * the template's fixed categories in the English UI, the stored name
 * otherwise. Never persisted or sent to the API — lookups and API
 * calls keep using the stored name.
 */
export function categoryDisplayName(name: string): string {
  if (!i18n.language.startsWith('de')) {
    const translated = CATEGORY_NAME_TRANSLATIONS[name.trim().toLowerCase()];
    if (translated) return translated;
  }
  return name;
}
