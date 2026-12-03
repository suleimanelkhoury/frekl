/**
 * NotificationBell — header bell with an unread badge and a dropdown
 * panel of 'goal reached' records. The badge polls the unread count
 * every minute (the backend runs the goal detector on that read, so
 * newly reached goals surface without visiting the Goals page).
 * Opening the panel loads the list and marks everything read.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { notificationsApi } from '../api';
import { BellIcon, TargetIcon } from './Icons';
import { formatCurrency, formatDateTime } from '../utils/format';
import { queryKeys } from '../utils/queryKeys';

const POLL_UNREAD_MS = 60_000;

export function NotificationBell() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);

  const { data: unread } = useQuery({
    queryKey: queryKeys.notificationsUnread,
    queryFn: notificationsApi.unreadCount,
    refetchInterval: POLL_UNREAD_MS,
  });
  const { data: items } = useQuery({
    queryKey: queryKeys.notifications,
    queryFn: notificationsApi.list,
    enabled: open,
  });

  const markAll = useMutation({
    mutationFn: notificationsApi.markAllRead,
    onSuccess: () => {
      // The list key is a prefix of the unread key — both refresh.
      queryClient.invalidateQueries({ queryKey: queryKeys.notifications });
    },
  });

  const toggle = () => {
    const next = !open;
    setOpen(next);
    if (next) markAll.mutate();
  };

  const unreadCount = unread?.unread ?? 0;

  return (
    <div className="relative">
      <button
        onClick={toggle}
        className="relative rounded-lg bg-gray-100 px-2.5 py-1.5 text-sm dark:bg-gray-800"
        title={t('notifications.title')}
        aria-label={t('notifications.title')}
      >
        <BellIcon size={16} />
        {unreadCount > 0 && (
          <span className="absolute -right-1.5 -top-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-semibold leading-none text-white">
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <>
          {/* ── Click-away overlay ─────────────── */}
          <div
            className="fixed inset-0 z-40"
            onClick={() => setOpen(false)}
            aria-hidden="true"
          />
          <div className="absolute right-0 top-full z-50 mt-2 w-80 overflow-hidden rounded-xl border border-gray-200 bg-white shadow-lg dark:border-gray-700 dark:bg-gray-800">
            <p className="border-b border-gray-200 px-4 py-3 text-sm font-semibold text-gray-900 dark:border-gray-700 dark:text-white">
              {t('notifications.title')}
            </p>
            {!items || items.length === 0 ? (
              <p className="px-4 py-6 text-sm text-gray-500 dark:text-gray-400">
                {t('notifications.empty')}
              </p>
            ) : (
              <ul className="max-h-80 divide-y divide-gray-200 overflow-y-auto dark:divide-gray-700">
                {items.map((n) => (
                  <li key={n.id} className="flex gap-3 px-4 py-3">
                    <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-teal-100 text-teal-700 dark:bg-teal-900/40 dark:text-teal-300">
                      <TargetIcon size={14} />
                    </span>
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-gray-900 dark:text-white">
                        {t('notifications.goalReached')}
                      </p>
                      <p className="truncate text-sm text-gray-700 dark:text-gray-300">
                        {n.name}
                        {n.year !== null && (
                          <span className="text-gray-500 dark:text-gray-400">
                            {' · '}
                            {t('notifications.yearlySuffix', {
                              year: n.year,
                            })}
                          </span>
                        )}
                      </p>
                      <p className="mt-0.5 text-xs text-gray-500 dark:text-gray-400">
                        {formatCurrency(n.target_amount)} ·{' '}
                        {formatDateTime(n.created_at)}
                      </p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
    </div>
  );
}
