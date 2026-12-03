/** Settings strings — section navigation, forms, and the settings modals. */

const settings = {
  title: 'Settings',
  sections: {
    account: { title: 'Account' },
    appearance: { title: 'Appearance' },
    tools: { title: 'Tools' },
    data: { title: 'Data' },
    about: { title: 'About' },
  },
  roundUp: {
    title: 'Round-up target',
    desc: 'Choose which row the calculator’s cent round-ups land on',
    current: 'Round-ups currently land on',
    default: 'MSCI World (built-in default)',
    categoryLabel: 'Category',
    categoryPlaceholder: 'Choose a category…',
    rowLabel: 'Row',
    rowPlaceholder: 'Choose a row…',
    rowPlaceholderCategory: 'Choose a category first',
    hint: 'The round-up of every committed amount lands on this row in the active budget. The pair is matched by name across your budgets.',
    save: 'Save target',
    reset: 'Reset to default',
    saved: 'Saved ✓',
    errors: {
      incomplete: 'Choose a category and a row first.',
    },
  },
  about: {
    version: 'Version',
    license: 'License',
    sourceCode: 'Source code',
  },
  appearance: {
    theme: 'Theme',
    seasonalArt: 'Seasonal card art',
    seasonalArtDesc:
      'Show the little seasonal scenes on the dashboard’s month cards',
    on: 'On',
    off: 'Off',
  },
  profile: {
    memberSince: 'Member since',
    noDate: '—',
    password: 'Password',
  },
  language: {
    title: 'Language',
  },
  analysis: {
    title: 'Budget Analysis',
    desc: 'One-time rows and near-duplicate names.',
    oneTime: {
      title: 'One-time rows',
      empty: 'No one-time rows found.',
    },
    similar: {
      title: 'Very similar names',
      empty: 'No similar row names found.',
      occurrences_one: '{{count}}× in {{budgets}} budget',
      occurrences_other: '{{count}}× in {{budgets}} budgets',
    },
    columns: {
      label: 'Label',
      category: 'Category',
      budget: 'Budget',
      ist: 'IST',
    },
  },
  subscriptions: {
    title: 'Subscriptions & Recurring',
    desc: 'Recurring rows with average cost and price trend.',
    empty: 'No recurring rows yet.',
    columns: {
      label: 'Item',
      category: 'Category',
      seen: 'Seen',
      period: 'Period',
      avg: 'Ø Actual',
      trend: 'Trend',
    },
    seen_one: '{{count}}× in {{budgets}} months',
    seen_other: '{{count}}× in {{budgets}} months',
    cadenceMonthly: 'monthly',
    cadenceEvery: 'every {{months}} months',
    trend: {
      hint: 'Average of the earliest entries vs. the latest entries',
    },
  },
  translations: {
    title: 'Row-Label Translations',
    desc: 'German display names for your English rows.',
    description:
      'Every label you have ever entered, across all budgets. Editing the English name renames it in all your budgets — history stays in one piece. The German name is display only and optional; common finance words are already pre-translated.',
    labelPlaceholder: 'English name…',
    columns: {
      label: 'Label',
      seen: 'Used',
      german: 'German name',
    },
    placeholder: 'German name…',
    seen_one: '{{count}}×',
    seen_other: '{{count}}×',
    incomeTag: 'Income',
    builtinTag: 'pre-translated',
    clear: 'clear',
    clearHint:
      'Remove your translation — falls back to the pre-translation or the original name.',
    empty:
      'No rows yet — labels appear here as soon as you use them in a budget.',
  },
  changeEmail: {
    title: 'Change Email',
    newEmail: 'New email address',
    authTitle: 'Authenticate',
    authLabel: 'Password',
    authError: 'Authentication failed.',
    submit: 'Update email',
    submitting: 'Updating…',
    success: 'Your email address has been updated.',
  },
  changePassword: {
    title: 'Change Password',
    hint: 'Signs out all other devices.',
    currentPassword: 'Current password',
    newPassword: 'New password',
    confirmPassword: 'Confirm new password',
    submit: 'Change password',
    submitting: 'Changing…',
    success: 'Password changed. All other sessions have been signed out.',
    error: 'The password could not be changed.',
  },
  backup: {
    download: 'Download Backup',
    downloadDesc: 'All your budgets as a JSON file.',
    downloadError: 'Could not create the backup. Please try again.',
    restore: 'Restore Backup',
    restoreDesc: 'Import budgets from a backup file.',
    modal: {
      title: 'Restore from Backup',
      fileLabel: 'Backup file (.json)',
      fileError: 'Not a valid frekl backup file.',
      summary: 'Backup from {{date}} · {{email}} · {{budgets}} budgets',
      modeLabel: 'Restore mode',
      modeMerge: 'Merge (fills missing months, keeps existing)',
      modeReplace: 'Replace everything (deletes all current budgets!)',
      replaceWarning:
        'Replace mode permanently deletes ALL your current budgets. There is no undo — make sure you downloaded a backup first.',
      restore: 'Restore',
      restoring: 'Restoring…',
      result: 'Restored {{created}} budgets, skipped {{skipped}}.',
      close: 'Close',
      error: 'Restore failed. Please check the file and try again.',
    },
  },
  logout: {
    title: 'Logout',
  },
};

export default settings;
