/**
 * TypeScript types matching the backend Pydantic schemas.
 * These mirror the API response/request bodies exactly.
 */

// ── Auth ─────────────────────────────────────
export interface User {
  id: number;
  email: string;
  created_at: string;
}

export interface UserCreate {
  email: string;
  password: string;
}

export interface UserLogin {
  email: string;
  password: string;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface ChangeEmailRequest {
  current_password: string;
  new_email: string;
}

export interface Token {
  access_token: string;
  token_type: string;
  user: User;
}

// ── Budget ───────────────────────────────────
/** How a new budget's SOLL rows are drafted from history (backend
 * `BudgetCreate.prefill`): blank, the previous budget's plan, or an
 * average of the last up to three budgets' actual spending. */
export type PrefillStrategy = 'none' | 'last' | 'average';

export interface BudgetCreate {
  month: number;
  year: number;
  prefill?: PrefillStrategy;
}

export interface Budget {
  id: number;
  user_id: number;
  month: number;
  year: number;
  created_at: string;
  updated_at: string;
}

export interface BudgetDetail extends Budget {
  incomes: Income[];
  categories: Category[];
}

// ── Income ───────────────────────────────────
export interface IncomeCreate {
  label: string;
  projected_amount?: string | number;
  actual_amount?: string | number;
}

export interface IncomeUpdate {
  label?: string;
  projected_amount?: string | number;
  actual_amount?: string | number;
}

export interface Income {
  id: number;
  budget_id: number;
  label: string;
  projected_amount: string;
  actual_amount: string;
  difference: string;
}

// ── Category ─────────────────────────────────
export interface CategoryCreate {
  name: string;
  sort_order?: number;
}

export interface CategoryUpdate {
  name?: string;
  sort_order?: number;
}

export interface Category {
  id: number;
  budget_id: number;
  name: string;
  sort_order: number;
  items: ExpenseItem[];
}

// ── Expense Item ─────────────────────────────
export interface ExpenseItemCreate {
  label: string;
  projected_cost?: string | number;
  actual_cost?: string | number;
}

// ── Label translation ────────────────────────
/** Display translation for a hand-entered row label (English UI /
 * English export). Labels are stored as entered; matching is
 * normalized. */
export interface LabelTranslation {
  id: number;
  label: string;
  translation: string;
}

export interface LabelTranslationCreate {
  label: string;
  translation: string;
}

/** One distinct row label the user has entered (Settings translations
 * page), with its current German display name. */
export interface UsedLabel {
  label: string;
  occurrences: number;
  kinds: string[]; // "item" and/or "income"
  translation: string | null;
  source: 'user' | 'builtin' | null;
}

/** How many stored rows a rename touched. */
export interface RenameResult {
  items: number;
  incomes: number;
}

export interface ExpenseItemUpdate {
  label?: string;
  projected_cost?: string | number;
  actual_cost?: string | number;
}

export interface ExpenseItem {
  id: number;
  category_id: number;
  label: string;
  projected_cost: string;
  actual_cost: string;
  difference: string;
}

// ── Summary ──────────────────────────────────
export interface BudgetSummary {
  total_projected_income: string;
  total_actual_income: string;
  total_projected_gehalt: string;
  total_actual_gehalt: string;
  total_projected_extra: string;
  total_actual_extra: string;
  total_projected_expenses: string;
  total_actual_expenses: string;
  projected_balance: string;
  actual_balance: string;
  balance_difference: string;
  expense_difference: string;
}

// ── Chart Data ───────────────────────────────
export interface ChartDataPoint {
  // Category name (chart-data). Category-trend points leave it unset —
  // their identity is the month/year pair (budgets have no stored title).
  label?: string | null;
  projected: string;
  actual: string;
  // Only set on category-trend data points
  month?: number | null;
  year?: number | null;
}

export interface ChartData {
  budget_id: number;
  expenses_by_category: ChartDataPoint[];
  income_vs_expenses: ChartDataPoint;
}

// ── Category Trend ───────────────────────────
export interface CategoryTrend {
  category_name: string;
  months: ChartDataPoint[];
}

// ── Top Items (all budgets) ──────────────────
export interface TopItem {
  label: string;
  category: string;
  total: string;
}

export interface TopItemsResponse {
  items: TopItem[];
}

// ── Item History (all budgets) ───────────────
export interface ItemHistoryEntry {
  budget_id: number;
  month: number;
  year: number;
  category: string;
  label: string;
  projected_cost: string;
  actual_cost: string;
  difference: string;
}

export interface ItemHistoryResponse {
  label: string;
  entries: ItemHistoryEntry[];
  total_projected: string;
  total_actual: string;
}

// ── Budget Analysis (label hygiene, all budgets) ──
export interface RowUsage {
  label: string;
  category: string;
  occurrences: number;
  budget_count: number;
  total_actual: string;
  month: number;
  year: number;
}

export interface SimilarNameGroup {
  labels: RowUsage[];
}

export interface BudgetAnalysisResponse {
  one_time: RowUsage[];
  similar: SimilarNameGroup[];
}

// ── Recurring items (subscriptions, all budgets) ──
export interface RecurringItem {
  label: string; // most recent spelling
  category: string; // most recent category spelling
  occurrences: number;
  budget_count: number;
  first_month: number;
  first_year: number;
  last_month: number;
  last_year: number;
  total_actual: string;
  avg_actual: string;
  /** Detected interval in months: 1 = monthly, 3 = quarterly, … */
  cadence_months: number;
  early_avg: string | null;
  late_avg: string | null;
  direction: 'up' | 'down' | 'flat' | null;
  change_pct: number | null;
}

export interface RecurringResponse {
  items: RecurringItem[];
}

// ── Investments overview (Investitionen, all budgets) ──
export interface InvestmentMonth {
  budget_id: number;
  month: number;
  year: number;
  projected: string;
  actual: string;
  cumulative: string;
}

export interface InvestmentItem {
  label: string; // most recent spelling
  occurrences: number;
  total: string;
}

export interface InvestmentsResponse {
  months: InvestmentMonth[];
  items: InvestmentItem[];
  total: string;
}

// ── Backup / restore ─────────────────────────
export type RestoreMode = 'merge' | 'replace';

export interface RestoreResponse {
  created: number;
  skipped: number;
}

// ── Global search ────────────────────────────
export interface SearchHit {
  budget_id: number;
  month: number;
  year: number;
  /** The matched text (category name / item label). Budget hits leave
   * it unset — budgets have no stored title, the display name derives
   * from month/year. */
  label?: string | null;
  /** Set for item hits: the category the item lives in. */
  category: string | null;
  /** Distinct budgets containing the name (global aggregation). */
  occurrences: number;
}

export interface SearchResponse {
  query: string;
  budgets: SearchHit[];
  categories: SearchHit[];
  items: SearchHit[];
}

// ── Multi-month Comparison ───────────────────
export interface BudgetComparisonEntry {
  budget_id: number;
  month: number;
  year: number;
  total_projected_income: string;
  total_actual_income: string;
  total_projected_gehalt: string;
  total_actual_gehalt: string;
  total_projected_extra: string;
  total_actual_extra: string;
  total_projected_expenses: string;
  total_actual_expenses: string;
  projected_balance: string;
  actual_balance: string;
}

export interface BudgetComparison {
  budgets: BudgetComparisonEntry[];
}

// ── Yearly Comparison ───────────────────────
export interface YearlyCategoryTotal {
  name: string;
  total: string;
}

export interface YearlyComparisonEntry {
  year: number;
  total_income: string;
  total_gehalt: string;
  total_extra: string;
  total_expenses: string;
  total_balance: string;
  invested: string;
  categories: YearlyCategoryTotal[];
}

export interface YearlyComparison {
  years: YearlyComparisonEntry[];
}

// ── Budget Clone (recurring templates) ───────
export interface BudgetClone {
  month: number;
  year: number;
  copy_actuals?: boolean;
}

// ── Excel Import ─────────────────────────────
export interface ExcelImportResponse {
  budget_id: number;
  month: number;
  year: number;
  categories_imported: number;
  income_imported: number;
  items_imported: number;
  message: string;
}

// ── Savings goals ────────────────────────────
/** A savings goal tracked from a category's booked actual amounts. */
export interface SavingsGoal {
  id: number;
  name: string;
  target_amount: string;
  start_date: string;
  end_date: string;
  /** The tracked category (case-insensitive match server-side). */
  category_name: string;
  /** Sum of actual amounts in the category within the window. */
  current_amount: string;
  /** target − current (negative = overfilled). */
  remaining: string;
  /** current / target as a ratio — can exceed 1.0. */
  progress: number;
  created_at: string;
  updated_at: string;
}

export interface GoalCreate {
  name: string;
  target_amount: string | number;
  start_date: string;
  end_date: string;
  category_name: string;
}

export interface GoalUpdate {
  name?: string;
  target_amount?: string | number;
  start_date?: string;
  end_date?: string;
  category_name?: string;
}

/** One year's progress of a repeating yearly goal. */
export interface YearlyProgress {
  year: number;
  current_amount: string;
  remaining: string;
  progress: number;
}

/** A per-year goal definition, shown for every year in the budget range. */
export interface YearlyGoal {
  id: number;
  name: string;
  target_amount: string;
  category_name: string;
  /** One entry per year (ascending). */
  years: YearlyProgress[];
  created_at: string;
  updated_at: string;
}

export interface YearlyGoalCreate {
  name: string;
  target_amount: string | number;
  category_name: string;
}

export interface YearlyGoalUpdate {
  name?: string;
  target_amount?: string | number;
  category_name?: string;
}

// ── Settings ─────────────────────────────────
/** The calculator round-up target; nulls = the built-in default
 * (the "MSCI World" row in the investments category). */
export interface RoundUpSetting {
  category_name: string | null;
  row_label: string | null;
}

export interface RoundUpSettingUpdate {
  category_name: string;
  row_label: string;
}

// ── Notifications ────────────────────────────
/** A 'goal reached' record for the header bell. `name` and
 * `target_amount` are snapshots taken at detection time; `year` is
 * set for yearly goals (one record per reached year), null for
 * savings goals. */
export interface GoalNotification {
  id: number;
  goal_kind: 'savings' | 'yearly';
  goal_id: number;
  year: number | null;
  name: string;
  target_amount: string;
  created_at: string;
  read_at: string | null;
}

export interface ContributionCreate {
  amount: string | number;
  note?: string | null;
}
