/**
 * Backend error-envelope extraction.
 *
 * Mutating endpoints return errors as
 * ``{ error: { status_code, message, detail?, path, method } }`` where
 * `message` is already localized (the frontend sends Accept-Language).
 * Every error surface should show that message instead of a generic
 * string — this is the single place that walks the axios error shape.
 */

import i18n from '../i18n';

interface ErrorEnvelope {
  error?: {
    message?: string;
    detail?: unknown;
  };
}

/** Human-readable message from an axios error, falling back to the
 * given fallback, then the app's generic error string. A string-shaped
 * `detail` (used by the Excel import for parse errors) counts as a
 * message too. */
export function apiErrorMessage(err: unknown, fallback?: string): string {
  const envelope = (err as { response?: { data?: ErrorEnvelope } })?.response
    ?.data;
  const error = envelope?.error;
  return (
    error?.message ??
    (typeof error?.detail === 'string' ? error.detail : undefined) ??
    fallback ??
    i18n.t('common.errors.generic')
  );
}
