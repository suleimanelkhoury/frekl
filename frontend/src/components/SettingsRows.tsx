/**
 * Settings Rows — the row primitives for the Settings page's
 * card-and-row layout.
 *
 * - SettingsActionRow: a clickable row that triggers an action (opens
 *   a modal, starts the backup download, logs out). Shows a
 *   right-pointing chevron; while `busy` the chevron is replaced by a
 *   small spinner and clicks are disabled.
 * - CollapsibleSection: a disclosure row — clicking toggles an
 *   expandable content area (the chevron rotates). The content
 *   unmounts when collapsed, so embedded forms reset naturally.
 *
 * Both rows fill the width of their card; the cards themselves supply
 * the divide-y separators (see SettingsPage).
 */

import { useState, type ReactNode } from 'react';

/** Chevron pointing down — rotates 180° when its section is open. */
function ChevronDown({ className = '' }: { className?: string }) {
  return (
    <svg
      className={`h-4 w-4 shrink-0 text-gray-400 transition-transform ${className}`}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="m6 9 6 6 6-6" />
    </svg>
  );
}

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

/** Small inline spinner shown while a row's action is running. */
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
  onClick,
  busy = false,
  danger = false,
}: {
  title: string;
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
      className={`flex w-full items-center justify-between px-5 py-4 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${
        danger
          ? 'text-red-600 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-900/20'
          : 'text-gray-900 hover:bg-gray-50 dark:text-white dark:hover:bg-gray-700/50'
      }`}
    >
      <span className="text-sm font-medium">{title}</span>
      {busy ? <BusySpinner /> : <ChevronRight />}
    </button>
  );
}

export function CollapsibleSection({
  title,
  children,
  defaultOpen = false,
}: {
  title: string;
  children: ReactNode;
  /** Render expanded on first mount (none of the settings rows do). */
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="flex w-full items-center justify-between px-5 py-4 text-left text-gray-900 transition-colors hover:bg-gray-50 dark:text-white dark:hover:bg-gray-700/50"
      >
        <span className="text-sm font-medium">{title}</span>
        <ChevronDown className={open ? 'rotate-180' : ''} />
      </button>
      {open && <div className="px-5 pb-5">{children}</div>}
    </div>
  );
}
