/**
 * Settings API service — user preferences (currently: the round-up
 * target). The target is a category/row name pair; nulls mean the
 * built-in default.
 */

import { api } from './client';
import type { RoundUpSetting, RoundUpSettingUpdate } from '../types';

export const settingsApi = {
  /** Read the round-up target (nulls = built-in default). */
  getRoundUp: async (): Promise<RoundUpSetting> => {
    const response = await api.get<RoundUpSetting>('/settings/round-up');
    return response.data;
  },

  /** Distinct row labels within a category (target picker). */
  listRoundUpRows: async (categoryName: string): Promise<string[]> => {
    const response = await api.get<string[]>('/settings/round-up/rows', {
      params: { category_name: categoryName },
    });
    return response.data;
  },

  /** Set the round-up target. */
  updateRoundUp: async (
    data: RoundUpSettingUpdate,
  ): Promise<RoundUpSetting> => {
    const response = await api.put<RoundUpSetting>('/settings/round-up', data);
    return response.data;
  },

  /** Reset the round-up target to the built-in default. */
  resetRoundUp: async (): Promise<RoundUpSetting> => {
    const response = await api.delete<RoundUpSetting>('/settings/round-up');
    return response.data;
  },
};
