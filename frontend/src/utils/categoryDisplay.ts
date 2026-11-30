/**
 * Display names for the template's fixed categories.
 *
 * Mirrors the backend's excel_layout.CATEGORY_NAME_TRANSLATIONS (keep
 * in sync): stored category names are English-canonical; in the
 * German UI the fixed categories show their German counterparts — the
 * same mapping the German Excel/PDF export uses. Everything else
 * (unknown categories, item/income labels) is shown as stored; the
 * English UI always shows the stored name.
 */
import i18n from '../i18n';

const CATEGORY_NAME_TRANSLATIONS: Record<string, string> = {
  housing: 'Wohnen',
  transportation: 'Transport',
  food: 'Essen',
  insurance: 'Versicherung',
  investments: 'Investitionen',
  pets: 'Haustiere',
  gifts: 'Geschenke',
  'personal care': 'Persönliche Pflege',
  'bank account': 'Bankkonto',
  bank: 'Bank',
  taxes: 'Steuern',
  groceries: 'Lebensmittel',
  leisure: 'Freizeit',
  health: 'Gesundheit',
  donations: 'Spenden',
  education: 'Bildung',
};

/**
 * Display name for a stored category name: the German counterpart for
 * the template's fixed categories in the German UI, the stored name
 * otherwise. Never persisted or sent to the API — lookups and API
 * calls keep using the stored name.
 */
export function categoryDisplayName(name: string): string {
  if (i18n.language.startsWith('de')) {
    const translated = CATEGORY_NAME_TRANSLATIONS[name.trim().toLowerCase()];
    if (translated) return translated;
  }
  return name;
}

/** One suggestion in the "add category" picker: the English name to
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
 * Account" suggestion, and a German-named "Wohnen" hides "Housing"
 * (both display as "Wohnen" in the German UI). */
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
