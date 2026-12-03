/**
 * Goals API service — savings goals tracked from budget categories.
 *
 * Progress is computed server-side on every read; there is no
 * client-side ledger. Mutations invalidate the goals query.
 */

import { api } from './client';
import type {
  GoalCreate,
  GoalUpdate,
  SavingsGoal,
  YearlyGoal,
  YearlyGoalCreate,
  YearlyGoalUpdate,
} from '../types';

export const goalsApi = {
  /** List the user's savings goals (oldest first). */
  list: async (): Promise<SavingsGoal[]> => {
    const response = await api.get<SavingsGoal[]>('/goals');
    return response.data;
  },

  /** List the user's yearly goals (by year, oldest first). */
  listYearly: async (): Promise<YearlyGoal[]> => {
    const response = await api.get<YearlyGoal[]>('/yearly-goals');
    return response.data;
  },

  /** Create a yearly goal. */
  createYearly: async (data: YearlyGoalCreate): Promise<YearlyGoal> => {
    const response = await api.post<YearlyGoal>('/yearly-goals', data);
    return response.data;
  },

  /** Update a yearly goal. */
  updateYearly: async (
    id: number,
    data: YearlyGoalUpdate,
  ): Promise<YearlyGoal> => {
    const response = await api.put<YearlyGoal>(`/yearly-goals/${id}`, data);
    return response.data;
  },

  /** Delete a yearly goal. */
  deleteYearly: async (id: number): Promise<void> => {
    await api.delete(`/yearly-goals/${id}`);
  },

  /** Distinct category names across the user's budgets (goal picker). */
  categoryNames: async (): Promise<string[]> => {
    const response = await api.get<string[]>('/goals/category-names');
    return response.data;
  },

  /** Create a goal. */
  create: async (data: GoalCreate): Promise<SavingsGoal> => {
    const response = await api.post<SavingsGoal>('/goals', data);
    return response.data;
  },

  /** Update name, target, window, or tracked category. */
  update: async (id: number, data: GoalUpdate): Promise<SavingsGoal> => {
    const response = await api.put<SavingsGoal>(`/goals/${id}`, data);
    return response.data;
  },

  /** Delete a goal (budget data is untouched). */
  delete: async (id: number): Promise<void> => {
    await api.delete(`/goals/${id}`);
  },
};
