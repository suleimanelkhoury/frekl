/**
 * Goals page strings — savings goals tracked from budget categories.
 */

const goals = {
  savingsTitle: 'Savings goals',
  newGoal: 'New Goal',
  empty: {
    text: 'No savings goals yet.',
    cta: 'Create your first goal',
  },
  yearly: {
    title: 'Yearly goals',
    newGoal: 'New Yearly Goal',
    empty: 'No yearly goals yet.',
    createTitle: 'New yearly goal',
    editTitle: 'Edit yearly goal',
    targetHint:
      'The target applies to every year — progress is shown per year.',
  },
  form: {
    createTitle: 'New savings goal',
    editTitle: 'Edit goal',
    nameLabel: 'Name',
    namePlaceholder: 'e.g. Vacation, emergency fund',
    targetLabel: 'Target amount',
    startLabel: 'Start',
    endLabel: 'End',
    categoryLabel: 'Tracked category',
    categoryPlaceholder: 'Choose a category…',
    trackedHint:
      'Progress is tracked automatically from the actual amounts booked in this category across your budgets, inside the start–end window.',
    create: 'Create goal',
    save: 'Save',
    cancel: 'Cancel',
    errorRequired: 'Please enter a name and a target amount.',
    errorTarget: 'The target amount must be greater than zero.',
    errorWindow: 'Please choose a start and an end month.',
    errorCategory: 'Choose a category to track.',
  },
  card: {
    of: 'of',
    reached: 'Goal reached',
    overfilled: '{{amount}} over target',
    remaining: '{{amount}} to go',
    needed: '{{amount}} needed',
    perMonth: '{{amount}}/month needed',
    deadline: 'by {{date}}',
    deadlinePassed: 'deadline passed',
    trackedFrom: 'Tracked from {{category}}',
  },
  delete: {
    goalTitle: 'Delete goal',
    goalMessage:
      'Delete "{{name}}"? Your budget data is not affected. This cannot be undone.',
  },
};

export default goals;
