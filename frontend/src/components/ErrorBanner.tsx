/**
 * ErrorBanner — the standard block-level error box for forms and modals.
 *
 * Replaces four divergent inline red-box styles that had crept in
 * across LoginPage, RegisterPage, ExcelImportModal, CalculatorPage, and
 * ConfirmDialog. Renders nothing when `message` is empty.
 */

import { errorBannerClass } from '../utils/ui';

export function ErrorBanner({
  message,
  className = '',
}: {
  message: string | null | undefined;
  /** Extra spacing classes (the margin differs per embedding). */
  className?: string;
}) {
  if (!message) return null;
  return <p className={`${errorBannerClass} ${className}`}>{message}</p>;
}
