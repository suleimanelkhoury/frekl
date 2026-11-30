/**
 * Row-label display translations — hand-entered labels ("Rent",
 * "CsFloat") are user data stored English-canonical; this module
 * supplies optional German display names for the German UI.
 *
 * Two layers, mirroring the backend (services/label_translations.py —
 * keep BUILTIN_LABEL_TRANSLATIONS in sync):
 *
 * - BUILTIN_LABEL_TRANSLATIONS covers common English finance words and
 *   needs no setup;
 * - the user's own entries (fetched from /api/label-translations into
 *   the module cache by LabelTranslationsLoader) win over it.
 *
 * Matching normalizes case and whitespace ("CSFloat" == "CsFloat");
 * labels without a translation are shown exactly as stored. Display
 * only — lookups and API calls keep using the stored label.
 */
import i18n from '../i18n';

export const BUILTIN_LABEL_TRANSLATIONS: Record<string, string> = {
  // Housing / utilities
  rent: 'Miete',
  electricity: 'Strom',
  water: 'Wasser',
  gas: 'Gas',
  heating: 'Heizung',
  'rental deposit': 'Mietkaution',
  'home contents': 'Hausrat',
  // Communication
  'mobile phone': 'Handy',
  // Transport
  fuel: 'Benzin',
  'germany ticket': 'Deutschland Ticket',
  // Food
  groceries: 'Lebensmittel',
  'weekly shopping': 'Wocheneinkauf',
  bakery: 'Bäckerei',
  'eating out': 'Essen gehen',
  // Everyday life
  cinema: 'Kino',
  doctor: 'Arzt',
  pharmacy: 'Apotheke',
  medication: 'Medikamente',
  hairdresser: 'Friseur',
  clothes: 'Kleidung',
  shoes: 'Schuhe',
  subscription: 'Abo',
  vacation: 'Urlaub',
  // Money
  gift: 'Geschenk',
  gifts: 'Geschenke',
  insurance: 'Versicherung',
  taxes: 'Steuern',
  savings: 'Sparen',
  // Income
  income: 'Einkommen',
  salary: 'Gehalt',
  'side income': 'Nebeneinkunft',
  'additional income': 'Zusatzeinkommen',
  'net income': 'Nettoeinkommen',
};

/** The user's own entries, keyed by normalized label (fed by the
 * LabelTranslationsLoader). */
let userTranslations: Record<string, string> = {};

function normalize(value: string): string {
  return value.toLowerCase().replace(/\s+/g, '');
}

/** Store the user's translations (called on fetch / after changes). */
export function setLabelTranslations(
  rows: { label: string; translation: string }[],
): void {
  const map: Record<string, string> = {};
  for (const row of rows) {
    map[normalize(row.label)] = row.translation;
  }
  userTranslations = map;
}

/** German display name for a row label: the user's entry, else the
 * built-in dictionary, else the stored label. The English UI always
 * shows the stored (English-canonical) label. */
export function itemDisplayName(label: string): string {
  if (!i18n.language.startsWith('de')) return label;
  const key = normalize(label);
  return userTranslations[key] ?? BUILTIN_LABEL_TRANSLATIONS[key] ?? label;
}

/** True when the label already has a German display name (used to
 * offer the inline translate affordance only where it's missing). In
 * the English UI every label is already canonical, so nothing to do. */
export function hasLabelTranslation(label: string): boolean {
  if (!i18n.language.startsWith('de')) return true;
  const key = normalize(label);
  return key in userTranslations || key in BUILTIN_LABEL_TRANSLATIONS;
}
