/**
 * Goals page strings — Sparziele, verfolgt über Budget-Kategorien.
 */

const goals = {
  savingsTitle: 'Sparziele',
  newGoal: 'Neues Sparziel',
  empty: {
    text: 'Noch keine Sparziele.',
    cta: 'Erstes Ziel anlegen',
  },
  yearly: {
    title: 'Jahresziele',
    newGoal: 'Neues Jahresziel',
    empty: 'Noch keine Jahresziele.',
    createTitle: 'Neues Jahresziel',
    editTitle: 'Jahresziel bearbeiten',
    targetHint:
      'Der Zielbetrag gilt für jedes Jahr — der Fortschritt wird pro Jahr angezeigt.',
  },
  form: {
    createTitle: 'Neues Sparziel',
    editTitle: 'Ziel bearbeiten',
    nameLabel: 'Name',
    namePlaceholder: 'z. B. Urlaub, Notgroschen',
    targetLabel: 'Zielbetrag',
    startLabel: 'Start',
    endLabel: 'Ende',
    categoryLabel: 'Verfolgte Kategorie',
    categoryPlaceholder: 'Kategorie wählen …',
    trackedHint:
      'Der Fortschritt wird automatisch aus den Ist-Beträgen dieser Kategorie über deine Budgets berechnet — innerhalb des Start-Ende-Zeitraums.',
    create: 'Ziel anlegen',
    save: 'Speichern',
    cancel: 'Abbrechen',
    errorRequired: 'Bitte Name und Zielbetrag angeben.',
    errorTarget: 'Der Zielbetrag muss größer als null sein.',
    errorWindow: 'Bitte Start- und Endmonat wählen.',
    errorCategory: 'Wähle eine Kategorie zum Verfolgen.',
  },
  card: {
    of: 'von',
    reached: 'Ziel erreicht',
    overfilled: '{{amount}} über Ziel',
    remaining: '{{amount}} offen',
    needed: '{{amount}} nötig',
    perMonth: '{{amount}}/Monat nötig',
    deadline: 'bis {{date}}',
    deadlinePassed: 'Datum vergangen',
    trackedFrom: 'Verfolgt aus {{category}}',
  },
  delete: {
    goalTitle: 'Sparziel löschen',
    goalMessage:
      '„{{name}}“ löschen? Deine Budgetdaten bleiben unberührt. Das kann nicht rückgängig gemacht werden.',
  },
};

export default goals;
