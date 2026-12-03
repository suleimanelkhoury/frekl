/**
 * Notifications API service — 'goal reached' records for the header
 * bell. The backend detects newly-reached goals on read; the unread
 * count drives the badge, and marking read clears it.
 */

import { api } from './client';
import type { GoalNotification } from '../types';

export const notificationsApi = {
  /** All notifications, newest first (also runs the detector). */
  list: async (): Promise<GoalNotification[]> => {
    const response = await api.get<GoalNotification[]>('/notifications');
    return response.data;
  },

  /** Unread count for the bell badge. */
  unreadCount: async (): Promise<{ unread: number }> => {
    const response = await api.get<{ unread: number }>(
      '/notifications/unread-count',
    );
    return response.data;
  },

  /** Mark every notification as read. */
  markAllRead: async (): Promise<{ unread: number }> => {
    const response = await api.post<{ unread: number }>(
      '/notifications/read-all',
    );
    return response.data;
  },
};
