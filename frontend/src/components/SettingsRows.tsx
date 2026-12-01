/**
 * Settings Rows — the clickable row for the Settings section pages
 * (Tools / Data). A row triggers an action: opens a modal, starts the
 * backup download, or logs out.
 *
 * Geometry: title (+ optional one-line description) on the left, a
 * right-pointing chevron on the right. While `busy` the chevron is
 * replaced by a small spinner and clicks are disabled. The row fills
 * the width of its card; the card supplies the divide-y separators
 * (rowListCardClass in utils/ui).
 */

/** Chevron pointing right — marks a row that triggers an action. */
function ChevronRight() {
  return (
    <svg
      className="h-4 w-4 shrink-0 text-gray-400"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="m9 18 6-6-6-6" />
    </svg>
  );
}

/** Small inline spinner shown while the row's action is running. */
function BusySpinner() {
  return (
    <span
      className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-gray-300 border-t-brand-600 dark:border-gray-700 dark:border-t-brand-400"
      aria-hidden="true"
    />
  );
}

export function SettingsActionRow({
  title,
  description,
  onClick,
  busy = false,
  danger = false,
}: {
  title: string;
  /** One-line scope hint — only when the title alone can't establish
   * what the row does (settings-page best practice: helper text must
   * earn its place). */
  description?: string;
  onClick: () => void;
  /** While true the row is disabled and shows a spinner. */
  busy?: boolean;
  /** Red text/hover for destructive rows (logout). */
  danger?: boolean;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={busy}
      className={`flex w-full items-center justify-between gap-4 px-5 py-4 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
        danger
          ? 'text-red-600 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-900/20'
          : 'text-gray-900 hover:bg-gray-50 dark:text-white dark:hover:bg-gray-700/50'
      }`}
    >
      <span className="min-w-0">
        <span className="block text-sm font-medium">{title}</span>
        {description && (
          <span className="mt-0.5 block text-xs text-gray-500 dark:text-gray-500">
            {description}
          </span>
        )}
      </span>
      {busy ? <BusySpinner /> : <ChevronRight />}
    </button>
  );
}
