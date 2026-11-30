/**
 * Label translation API service — the user's row-label display
 * translations (German UI / German export; stored names are
 * English-canonical).
 */

import { api } from './client';
import type {
  LabelTranslation,
  LabelTranslationCreate,
  RenameResult,
  UsedLabel,
} from '../types';

export const labelTranslationsApi = {
  /** All of the user's label translations, newest first. */
  list: async (): Promise<LabelTranslation[]> => {
    const response = await api.get<LabelTranslation[]>('/label-translations');
    return response.data;
  },

  /** Every distinct label the user has entered, with its current
   * German display name (Settings translations page). */
  usedLabels: async (): Promise<UsedLabel[]> => {
    const response = await api.get<UsedLabel[]>(
      '/label-translations/used-labels',
    );
    return response.data;
  },

  /** Rename a stored label everywhere it appears (items and income
   * rows, across all budgets). Renaming to another existing label is
   * rejected by the backend. */
  renameLabel: async (label: string, newLabel: string): Promise<RenameResult> => {
    const response = await api.post<RenameResult>(
      '/label-translations/rename-label',
      { label, new_label: newLabel },
    );
    return response.data;
  },

  /** Create a translation — or update the existing one when a
   * translation for the same label (normalized) already exists. */
  create: async (data: LabelTranslationCreate): Promise<LabelTranslation> => {
    const response = await api.post<LabelTranslation>(
      '/label-translations',
      data,
    );
    return response.data;
  },

  /** Change the display name of one translation. */
  update: async (id: number, translation: string): Promise<LabelTranslation> => {
    const response = await api.put<LabelTranslation>(
      `/label-translations/${id}`,
      { translation },
    );
    return response.data;
  },

  /** Delete a translation — the label falls back to the built-in
   * dictionary or its stored name. */
  remove: async (id: number): Promise<void> => {
    await api.delete(`/label-translations/${id}`);
  },
};
