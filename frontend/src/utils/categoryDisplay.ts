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

/** One suggestion in the "add category" picker: the German name to
 * create (stored name) and what the chip shows (display name). */
export interface KnownCategoryChoice {
  name: string;
  display: string;
}

/** The fixed category vocabulary as picker suggestions — the table's
 * keys, Title Case, with their display names. */
export function knownCategoryChoices(): KnownCategoryChoice[] {
  return Object.keys(CATEGORY_NAME_TRANSLATIONS).map((key) => {
    const titleCased = key
      .split(' ')
      .map((word) => (word ? word[0].toUpperCase() + word.slice(1) : word))
      .join(' ');
    return { name: titleCased, display: categoryDisplayName(titleCased) };
  });
}

/** Known vocabulary suggestions that aren't in the budget yet. The
 * match is alias-based — stored name AND its display translation, case-
 * and whitespace-insensitive — so "Bankkonto" also hides the "Bank
 * Konto" suggestion, and an English-named "Housing" hides "Wohnen"
 * (both display as "Housing"). */
export function knownCategorySuggestions(
  existingNames: string[],
): KnownCategoryChoice[] {
  const normalize = (value: string) => value.toLowerCase().replace(/\s+/g, '');
  const aliases = new Set(
    existingNames.flatMap((name) => [
      normalize(name),
      normalize(categoryDisplayName(name)),
    ]),
  );
  return knownCategoryChoices().filter(
    (choice) =>
      !aliases.has(normalize(choice.name)) &&
      !aliases.has(normalize(choice.display)),
  );
}
