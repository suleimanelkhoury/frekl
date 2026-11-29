/**
 * Budget API service — CRUD, summary, chart-data, comparison, and import.
 */

import { api } from './client';
import type {
  Budget,
  BudgetClone,
  BudgetComparison,
  BudgetCreate,
  BudgetDetail,
  BudgetSummary,
  CategoryTrend,
  ChartData,
  ExcelImportResponse,
  BudgetAnalysisResponse,
  InvestmentsResponse,
  ItemHistoryResponse,
  RecurringResponse,
  TopItemsResponse,
  YearlyComparison,
} from '../types';

export const budgetsApi = {
  /** List all budgets for the logged-in user. */
  list: async (): Promise<Budget[]> => {
    const response = await api.get<Budget[]>('/budgets/');
    return response.data;
  },

  /** Create a new monthly budget. */
  create: async (data: BudgetCreate): Promise<Budget> => {
    const response = await api.post<Budget>('/budgets/', data);
    return response.data;
  },

  /** Get a budget with all categories, items, and income. */
  get: async (id: number): Promise<BudgetDetail> => {
    const response = await api.get<BudgetDetail>(`/budgets/${id}`);
    return response.data;
  },

  /** Delete a budget and all related data. */
  delete: async (id: number): Promise<void> => {
    await api.delete(`/budgets/${id}`);
  },

  /** Get the grand totals (SOLL/IST/UNTERSCHIED) for a budget. */
  getSummary: async (id: number): Promise<BudgetSummary> => {
    const response = await api.get<BudgetSummary>(`/budgets/${id}/summary`);
    return response.data;
  },

  /** Get data structured for frontend charts. */
  getChartData: async (id: number): Promise<ChartData> => {
    const response = await api.get<ChartData>(`/budgets/${id}/chart-data`);
    return response.data;
  },

  /** Compare all budgets across months (multi-month comparison). */
  compare: async (): Promise<BudgetComparison> => {
    const response = await api.get<BudgetComparison>('/budgets/compare');
    return response.data;
  },

  /** Compare all budgets aggregated by year (yearly comparison). */
  compareYearly: async (): Promise<YearlyComparison> => {
    const response = await api.get<YearlyComparison>('/budgets/compare-yearly');
    return response.data;
  },

  /** Monthly SOLL/IST totals for one category across recent months. */
  getCategoryTrend: async (category: string): Promise<CategoryTrend> => {
    const response = await api.get<CategoryTrend>('/budgets/category-trend', {
      params: { category },
    });
    return response.data;
  },

  /** Expense rows ranked by summed actual spending across all budgets. */
  getTopItems: async (): Promise<TopItemsResponse> => {
    const response = await api.get<TopItemsResponse>('/budgets/top-items');
    return response.data;
  },

  /** Every expense item entry for one row label across all budgets. */
  getItemHistory: async (label: string): Promise<ItemHistoryResponse> => {
    const response = await api.get<ItemHistoryResponse>(
      '/budgets/item-history',
      { params: { label } },
    );
    return response.data;
  },

  /** One-time rows and rows with very similar names, all budgets. */
  getAnalysis: async (): Promise<BudgetAnalysisResponse> => {
    const response = await api.get<BudgetAnalysisResponse>('/budgets/analysis');
    return response.data;
  },

  /** Recurring rows aggregated across all budgets (subscriptions). */
  getRecurring: async (): Promise<RecurringResponse> => {
    const response = await api.get<RecurringResponse>('/budgets/recurring');
    return response.data;
  },

  /** Investing history: per-month SOLL/IST and per-row breakdown. */
  getInvestments: async (): Promise<InvestmentsResponse> => {
    const response = await api.get<InvestmentsResponse>('/budgets/investments');
    return response.data;
  },

  /** Clone a budget for a new month (recurring expense templates). */
  clone: async (
    id: number,
    data: BudgetClone,
  ): Promise<Budget> => {
    const response = await api.post<Budget>(`/budgets/${id}/clone`, data);
    return response.data;
  },

  /**
   * Export a budget and trigger a browser download.
   *
   * `excel` returns the .xlsx in the import-template format (same file
   * the import endpoint understands); `pdf` renders the same styled
   * workbook as a PDF (server-side, via LibreOffice).
   *
   * Fetches the binary blob with the auth token attached and triggers
   * a browser download of it. The download filename comes from the
   * server's Content-Disposition header (budget-<title>.<ext>);
   * `fallbackTitle` is used when the header isn't readable (e.g. a
   * backend that doesn't expose it cross-origin).
   */
  exportBudget: async (
    id: number,
    format: 'excel' | 'pdf',
    fallbackTitle?: string,
  ): Promise<void> => {
    const path =
      format === 'pdf' ? `/budgets/${id}/export/pdf` : `/budgets/${id}/export`;
    const response = await api.get<Blob>(path, {
      responseType: 'blob',
    });

    const extension = format === 'pdf' ? 'pdf' : 'xlsx';
    let filename = `budget-${(fallbackTitle ?? String(id))
      .replace(/[/\\]/g, '-')
      .trim()}.${extension}`;
    const disposition = response.headers['content-disposition'];
    if (typeof disposition === 'string') {
      const match = /filename="?([^"]+)"?/.exec(disposition);
      if (match?.[1]) filename = match[1];
    }

    const url = window.URL.createObjectURL(response.data);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
  },

  /** Import a budget from an Excel file. */
  importExcel: async (file: File): Promise<ExcelImportResponse> => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post<ExcelImportResponse>(
      '/budgets/import',
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } },
    );
    return response.data;
  },
};
