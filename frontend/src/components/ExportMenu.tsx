/**
 * ExportMenu — dropdown for downloading a budget as Excel or PDF.
 *
 * Both formats come from the same backend layout: Excel is the
 * import-template workbook, the PDF renders that same styled workbook
 * (converted server-side with LibreOffice), so the two always match.
 *
 * Used on the dashboard card (icon trigger) and the budget detail page
 * (labeled button). Clicks stop propagation because the dashboard card
 * itself is clickable and would otherwise navigate.
 */

import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { budgetsApi } from '../api';
import { neutralButtonClass } from '../utils/ui';
import {
  DownloadIcon,
  FileSpreadsheetIcon,
  FileTextIcon,
} from './Icons';

/** Small inline spinner shown on the active menu item / trigger. */
function ExportSpinner() {
  return (
    <span
      className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-gray-300 border-t-brand-600 dark:border-gray-700 dark:border-t-brand-400"
      aria-hidden="true"
    />
  );
}

export function ExportMenu({
  budgetId,
  budgetTitle,
  variant = 'button',
}: {
  budgetId: number;
  /** Budget title for the per-format aria labels. */
  budgetTitle: string;
  /** 'icon' = compact icon trigger (dashboard card), 'button' = labeled. */
  variant?: 'icon' | 'button';
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState<'excel' | 'pdf' | null>(null);
  const [failed, setFailed] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close on outside click or Escape while the menu is open.
  useEffect(() => {
    if (!open) return;
    const handlePointerDown = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  const run = async (format: 'excel' | 'pdf') => {
    setPending(format);
    setFailed(false);
    try {
      await budgetsApi.exportBudget(budgetId, format, budgetTitle);
      setOpen(false);
    } catch {
      // Keep the menu open so the error line inside it is visible.
      setFailed(true);
    } finally {
      setPending(null);
    }
  };

  const triggerTitle = t('common.exportMenu.label');
  const itemClass =
    'flex w-full items-center gap-2 px-3 py-2 text-left text-sm text-gray-700 transition-colors hover:bg-brand-50 dark:text-gray-200 dark:hover:bg-brand-950 disabled:cursor-not-allowed disabled:opacity-50';

  return (
    <div
      ref={menuRef}
      className="relative"
      onClick={(e) => e.stopPropagation()}
    >
      {variant === 'icon' ? (
        <button
          onClick={() => setOpen((v) => !v)}
          disabled={pending !== null}
          className="rounded-md p-1 text-gray-400 transition-colors hover:bg-brand-50 hover:text-brand-600 dark:hover:bg-brand-950 dark:hover:text-brand-400 disabled:opacity-50"
          title={triggerTitle}
          aria-label={triggerTitle}
          aria-haspopup="menu"
          aria-expanded={open}
        >
          {pending !== null ? <ExportSpinner /> : <DownloadIcon size={16} />}
        </button>
      ) : (
        <button
          onClick={() => setOpen((v) => !v)}
          disabled={pending !== null}
          className={`${neutralButtonClass} inline-flex items-center gap-2 disabled:opacity-50`}
          title={triggerTitle}
          aria-haspopup="menu"
          aria-expanded={open}
        >
          {pending !== null ? (
            <>
              <ExportSpinner /> {t('common.exportMenu.exporting')}
            </>
          ) : (
            <>
              <DownloadIcon size={14} /> {triggerTitle}
            </>
          )}
        </button>
      )}

      {open && (
        <div
          role="menu"
          className="absolute right-0 top-full z-20 mt-1 w-44 overflow-hidden rounded-lg border border-gray-200 bg-white shadow-lg dark:border-gray-700 dark:bg-gray-800"
        >
          <button
            role="menuitem"
            onClick={() => run('excel')}
            disabled={pending !== null}
            className={itemClass}
            aria-label={t('common.exportMenu.excelAriaLabel', {
              title: budgetTitle,
            })}
          >
            {pending === 'excel' ? (
              <ExportSpinner />
            ) : (
              <FileSpreadsheetIcon size={14} />
            )}
            {t('common.exportMenu.excel')}
          </button>
          <button
            role="menuitem"
            onClick={() => run('pdf')}
            disabled={pending !== null}
            className={itemClass}
            aria-label={t('common.exportMenu.pdfAriaLabel', {
              title: budgetTitle,
            })}
          >
            {pending === 'pdf' ? <ExportSpinner /> : <FileTextIcon size={14} />}
            {t('common.exportMenu.pdf')}
          </button>
          {failed && (
            <p className="border-t border-gray-100 px-3 py-2 text-xs text-red-600 dark:border-gray-700 dark:text-red-400">
              {t('common.exportMenu.error')}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
