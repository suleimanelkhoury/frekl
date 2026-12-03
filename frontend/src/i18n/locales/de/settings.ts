/** Texte der Einstellungs-Seite — Bereichs-Navigation, Formulare und Modals. */

const settings = {
  title: 'Einstellungen',
  sections: {
    account: { title: 'Konto' },
    appearance: { title: 'Darstellung' },
    tools: { title: 'Werkzeuge' },
    data: { title: 'Daten' },
    about: { title: 'Über' },
  },
  roundUp: {
    title: 'Aufrundungsziel',
    desc: 'Wähle, auf welche Zeile die Cent-Aufrundungen des Taschenrechners landen',
    current: 'Cent-Aufrundungen landen derzeit auf',
    default: 'MSCI World (Standard)',
    categoryLabel: 'Kategorie',
    categoryPlaceholder: 'Kategorie wählen …',
    rowLabel: 'Zeile',
    rowPlaceholder: 'Zeile wählen …',
    rowPlaceholderCategory: 'Zuerst Kategorie wählen',
    hint: 'Die Aufrundung jedes gebuchten Betrags landet auf dieser Zeile im aktiven Budget. Das Paar wird namensbasiert über deine Budgets hinweg zugeordnet.',
    save: 'Ziel speichern',
    reset: 'Auf Standard zurücksetzen',
    saved: 'Gespeichert ✓',
    errors: {
      incomplete: 'Wähle zuerst eine Kategorie und eine Zeile.',
    },
  },
  about: {
    version: 'Version',
    license: 'Lizenz',
    sourceCode: 'Quellcode',
  },
  appearance: {
    theme: 'Design',
    seasonalArt: 'Jahreszeiten-Szenen',
    seasonalArtDesc:
      'Zeigt die kleinen Jahreszeiten-Szenen auf den Monatskarten des Dashboards',
    on: 'Ein',
    off: 'Aus',
  },
  profile: {
    memberSince: 'Mitglied seit',
    noDate: '—',
    password: 'Passwort',
  },
  language: {
    title: 'Sprache',
  },
  analysis: {
    title: 'Budget-Analyse',
    desc: 'Einmalige Zeilen und sehr ähnliche Namen finden.',
    oneTime: {
      title: 'Einmalige Zeilen',
      empty: 'Keine einmaligen Zeilen gefunden.',
    },
    similar: {
      title: 'Sehr ähnliche Namen',
      empty: 'Keine ähnlichen Zeilennamen gefunden.',
      occurrences_one: '{{count}}× in {{budgets}} Budget',
      occurrences_other: '{{count}}× in {{budgets}} Budgets',
    },
    columns: {
      label: 'Zeile',
      category: 'Kategorie',
      budget: 'Budget',
      ist: 'IST',
    },
  },
  subscriptions: {
    title: 'Abos & Wiederkehrendes',
    desc: 'Wiederkehrende Zeilen mit Ø-Kosten und Preistrend.',
    empty: 'Noch keine wiederkehrenden Zeilen.',
    columns: {
      label: 'Zeile',
      category: 'Kategorie',
      seen: 'Vorkommen',
      period: 'Zeitraum',
      avg: 'Ø Ist',
      trend: 'Trend',
    },
    seen_one: '{{count}}× in {{budgets}} Monat',
    seen_other: '{{count}}× in {{budgets}} Monaten',
    cadenceMonthly: 'monatlich',
    cadenceEvery: 'alle {{months}} Monate',
    trend: {
      hint: 'Durchschnitt der frühesten Einträge vs. der letzten Einträge',
    },
  },
  translations: {
    title: 'Zeilen-Übersetzungen',
    desc: 'Deutsche Anzeigenamen für deine englischen Zeilen.',
    description:
      'Jeder Begriff, den du jemals eingegeben hast — über alle Budgets hinweg. Wenn du den englischen Namen änderst, wird er in allen deinen Budgets umbenannt — die Historie bleibt in einem Stück. Der deutsche Name dient nur der Anzeige und ist optional; übliche Finanzbegriffe sind schon vorübersetzt.',
    labelPlaceholder: 'Englischer Name…',
    columns: {
      label: 'Begriff',
      seen: 'Verwendet',
      german: 'Deutscher Name',
    },
    placeholder: 'Deutscher Name…',
    seen_one: '{{count}}×',
    seen_other: '{{count}}×',
    incomeTag: 'Einkommen',
    builtinTag: 'vorübersetzt',
    clear: 'löschen',
    clearHint:
      'Eigene Übersetzung entfernen — fällt auf die Vorübersetzung oder den Originalnamen zurück.',
    empty:
      'Noch keine Zeilen — Begriffe erscheinen hier, sobald du sie in einem Budget nutzt.',
  },
  changeEmail: {
    title: 'E-Mail ändern',
    newEmail: 'Neue E-Mail-Adresse',
    authTitle: 'Authentifizieren',
    authLabel: 'Passwort',
    authError: 'Authentifizierung fehlgeschlagen.',
    submit: 'E-Mail aktualisieren',
    submitting: 'Wird aktualisiert…',
    success: 'Deine E-Mail-Adresse wurde aktualisiert.',
  },
  changePassword: {
    title: 'Passwort ändern',
    hint: 'Meldet alle anderen Geräte ab.',
    currentPassword: 'Aktuelles Passwort',
    newPassword: 'Neues Passwort',
    confirmPassword: 'Neues Passwort bestätigen',
    submit: 'Passwort ändern',
    submitting: 'Wird geändert…',
    success: 'Passwort geändert. Alle anderen Sitzungen wurden abgemeldet.',
    error: 'Das Passwort konnte nicht geändert werden.',
  },
  backup: {
    download: 'Backup herunterladen',
    downloadDesc: 'Alle deine Budgets als JSON-Datei.',
    downloadError:
      'Backup konnte nicht erstellt werden. Bitte versuche es erneut.',
    restore: 'Backup wiederherstellen',
    restoreDesc: 'Budgets aus einer Backup-Datei importieren.',
    modal: {
      title: 'Aus Backup wiederherstellen',
      fileLabel: 'Backup-Datei (.json)',
      fileError: 'Keine gültige frekl-Backup-Datei.',
      summary: 'Backup vom {{date}} · {{email}} · {{budgets}} Budgets',
      modeLabel: 'Wiederherstellungs-Modus',
      modeMerge: 'Zusammenführen (füllt fehlende Monate, behält vorhandene)',
      modeReplace: 'Alles ersetzen (löscht alle aktuellen Budgets!)',
      replaceWarning:
        'Der Ersetzen-Modus löscht dauerhaft ALLE deine aktuellen Budgets. Es gibt kein Zurück — lade vorher sicherheitshalber ein Backup herunter.',
      restore: 'Wiederherstellen',
      restoring: 'Wird wiederhergestellt…',
      result:
        '{{created}} Budgets wiederhergestellt, {{skipped}} übersprungen.',
      close: 'Schließen',
      error:
        'Wiederherstellung fehlgeschlagen. Bitte prüfe die Datei und versuche es erneut.',
    },
  },
  logout: {
    title: 'Abmelden',
  },
};

export default settings;
