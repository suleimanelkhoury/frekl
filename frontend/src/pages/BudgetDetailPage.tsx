/**
 * Budget Detail Page — the main view that mirrors the Excel sheet.
 *
 * Shows income section, category sections with items, subtotals,
 * grand totals (SummaryBar), and buttons to add income/categories.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useRef, useState } from 'react';
import { Trans, useTranslation } from 'react-i18next';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { budgetsApi, categoriesApi, expenseItemsApi, incomeApi } from '../api';
import { CategorySection } from '../components/CategorySection';
import { PendingCategoryCard } from '../components/PendingCategoryCard';
import { CloneBudgetForm } from '../components/CloneBudgetForm';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { IncomeTable } from '../components/IncomeTable';
import { Spinner } from '../components/Spinner';
import { SummaryBar } from '../components/SummaryBar';
import { invalidateBudgetData, queryKeys } from '../utils/queryKeys';
import {neutralButtonClass, pageTitleClass, fieldInputCompactClass} from '../utils/ui';
import { apiErrorMessage } from '../utils/apiError';
import {
  categoryDisplayName,
  knownCategoryChoices,
} from '../utils/categoryDisplay';
import type { Category } from '../types';
import { CalendarDaysIcon, Trash2Icon } from '../components/Icons';
import { ExportMenu } from '../components/ExportMenu';

export function BudgetDetailPage() {
  const { id } = useParams<{ id: string }>();
  const budgetId = parseInt(id ?? '0');
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  // Categories without items are hidden (mirroring the exports). The
  // "add category" picker at the end of the list creates provisional
  // cards (PendingCategoryCard) that only become real categories with
  // their first row — so the UI never accumulates empty categories.
  const [pendingCategories, setPendingCategories] = useState<
    { key: number; name: string; existingId?: number }[]
  >([]);
  const [showCategoryPicker, setShowCategoryPicker] = useState(false);
  const [customCategoryName, setCustomCategoryName] = useState('');
  const [pendingError, setPendingError] = useState<{
    key: number;
    message: string;
  } | null>(null);
  const pendingKeyRef = useRef(0);
  const [showAddIncome, setShowAddIncome] = useState(false);
  const [newIncome, setNewIncome] = useState({
    label: '',
    projected_amount: '0',
    actual_amount: '0',
  });
  const [draggedCategoryId, setDraggedCategoryId] = useState<number | null>(
    null,
  );
  const [showCloneForm, setShowCloneForm] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);

  const { data: budget, isLoading } = useQuery({
    queryKey: queryKeys.budget.detail(budgetId),
    queryFn: () => budgetsApi.get(budgetId),
    enabled: !!budgetId,
  });

  const { data: summary } = useQuery({
    queryKey: queryKeys.budget.summary(budgetId),
    queryFn: () => budgetsApi.getSummary(budgetId),
    enabled: !!budgetId,
    // No polling: every mutation on this page (cells, rows, income,
    // categories) invalidates this query via invalidateBudgetData, so
    // the sticky bar refreshes right after each save.
  });

  // ── Commit a pending category with its first row ──
  // For a picked existing-but-empty category only the row is created;
  // otherwise the category is created first (appended at the end of
  // the display order) and then the row — so the section shows up
  // filled immediately and on every future visit.
  const commitPendingCategory = useMutation({
    mutationFn: async ({
      entry,
      name,
      values,
    }: {
      entry: { key: number; name: string; existingId?: number };
      name: string;
      values: { label: string; projected: string; actual: string };
    }) => {
      const item = {
        label: values.label,
        projected_cost: values.projected,
        actual_cost: values.actual,
      };
      if (entry.existingId) {
        await expenseItemsApi.create(entry.existingId, item);
        return;
      }
      const sortOrder = budget
        ? Math.max(-1, ...budget.categories.map((c) => c.sort_order)) + 1
        : 0;
      const category = await categoriesApi.create(budgetId, {
        name,
        sort_order: sortOrder,
      });
      await expenseItemsApi.create(category.id, item);
    },
    onSuccess: (_result, variables) => {
      setPendingCategories((prev) =>
        prev.filter((p) => p.key !== variables.entry.key),
      );
      setPendingError(null);
      invalidateBudgetData(queryClient, budgetId);
    },
    onError: (error, variables) => {
      setPendingError({
        key: variables.entry.key,
        message: apiErrorMessage(error),
      });
    },
  });

  /** Turn a picker choice (or custom name) into a provisional card. */
  const addPendingCategory = (entry: { name: string; existingId?: number }) => {
    pendingKeyRef.current += 1;
    setPendingCategories((prev) => [
      ...prev,
      { key: pendingKeyRef.current, ...entry },
    ]);
    setPendingError(null);
    setShowCategoryPicker(false);
  };

  const addIncomeMutation = useMutation({
    mutationFn: (data: {
      label: string;
      projected_amount: string;
      actual_amount: string;
    }) => incomeApi.create(budgetId, data),
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
      setShowAddIncome(false);
      setNewIncome({ label: '', projected_amount: '0', actual_amount: '0' });
    },
  });

  // ── Drag-and-drop category reordering ──────
  const reorderMutation = useMutation({
    mutationFn: async (reordered: Category[]) => {
      // Update sort_order for each moved category
      await Promise.all(
        reordered.map((cat, index) =>
          categoriesApi.update(cat.id, { sort_order: index }),
        ),
      );
    },
    onSuccess: () => {
      invalidateBudgetData(queryClient, budgetId);
    },
  });

  const handleDragStart = (categoryId: number) => {
    setDraggedCategoryId(categoryId);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault(); // Allow drop
  };

  const handleDrop = (targetCategoryId: number) => {
    if (
      draggedCategoryId === null ||
      draggedCategoryId === targetCategoryId ||
      !budget
    ) {
      setDraggedCategoryId(null);
      return;
    }

    const cats = [...budget.categories];
    const fromIndex = cats.findIndex((c) => c.id === draggedCategoryId);
    const toIndex = cats.findIndex((c) => c.id === targetCategoryId);

    if (fromIndex === -1 || toIndex === -1) {
      setDraggedCategoryId(null);
      return;
    }

    // Reorder
    const [moved] = cats.splice(fromIndex, 1);
    cats.splice(toIndex, 0, moved);
    reorderMutation.mutate(cats);
    setDraggedCategoryId(null);
  };

  // ── Category visibility ────────────────────
  // Categories without items are hidden (the exports skip them too) —
  // they are offered in the picker instead, so filling one keeps its
  // position in the display order. Reordering works on ids against the
  // full list, so the filtered render doesn't affect drag & drop.
  const filledCategories =
    budget?.categories.filter((c) => c.items.length > 0) ?? [];
  const emptyCategories =
    budget?.categories.filter((c) => c.items.length === 0) ?? [];
  // Fixed vocabulary suggestions that aren't in the budget yet. The
  // match is alias-based — stored name AND its display translation,
  // case- and whitespace-insensitive — so "Bankkonto" also hides the
  // "Bank Konto" suggestion, and an English-named "Housing" hides
  // "Wohnen" (both display as "Housing").
  const normalizeName = (value: string) =>
    value.toLowerCase().replace(/\s+/g, '');
  const categoryAliases = new Set(
    (budget?.categories ?? []).flatMap((c) => [
      normalizeName(c.name),
      normalizeName(categoryDisplayName(c.name)),
    ]),
  );
  const suggestedCategories = knownCategoryChoices().filter(
    (choice) =>
      !categoryAliases.has(normalizeName(choice.name)) &&
      !categoryAliases.has(normalizeName(choice.display)),
  );

  // ── Delete budget ──────────────────────────
  const deleteMutation = useMutation({
    mutationFn: (id: number) => budgetsApi.delete(id),
    onSuccess: () => {
      // Cancel any in-flight polling (the summary query refetches every 5s).
      // We intentionally do NOT call removeQueries here: these queries are
      // still observed by this component, and removing an observed query
      // triggers an immediate refetch against the just-deleted budget (404).
      queryClient.cancelQueries({ queryKey: queryKeys.budget.detail(budgetId) });
      queryClient.cancelQueries({ queryKey: queryKeys.budget.summary(budgetId) });
      queryClient.invalidateQueries({ queryKey: queryKeys.budgets });
      navigate('/');
    },
  });

  if (isLoading) {
    return <Spinner />;
  }

  if (!budget) {
    return (
      <div className="text-center">
        <p className="text-gray-500 dark:text-gray-500">
          {t('detail.page.notFound')}
        </p>
        <Link
          to="/"
          className="text-brand-600 hover:underline dark:text-brand-400"
        >
          {t('detail.page.backToDashboard')}
        </Link>
      </div>
    );
  }

  return (
    <div className="pb-24">
      {/* ── Header ─────────────────────────────── */}
      <div className="mb-6 flex items-center justify-between">
        <div>
          <Link
            to="/"
            className="mb-1 inline-block text-sm text-gray-500 hover:text-gray-700 dark:text-gray-500 dark:hover:text-gray-300"
          >
            {t('detail.page.backToDashboard')}
          </Link>
          <h1 className={pageTitleClass}>
            {budget.title}
          </h1>
        </div>
        <div className="flex items-center gap-3">
          {/* ── Clone to new month (recurring templates) ── */}
          <button
            onClick={() => setShowCloneForm(!showCloneForm)}
            className={`${neutralButtonClass} inline-flex items-center gap-2`}
            title={t('detail.page.cloneTooltip')}
          >
            <CalendarDaysIcon size={14} /> {t('detail.page.cloneButton')}
          </button>
          {/* ── Export (Excel / PDF dropdown) ─────── */}
          <ExportMenu budgetId={budgetId} budgetTitle={budget.title} />
          {/* ── Delete budget ─────────────────────── */}
          <button
            onClick={() => setShowDeleteConfirm(true)}
            className="inline-flex items-center gap-2 rounded-lg border border-red-300 bg-white px-4 py-2 text-sm font-medium text-red-600 hover:bg-red-50 dark:border-red-800 dark:bg-gray-800 dark:text-red-400 dark:hover:bg-red-950"
            title={t('detail.page.deleteTooltip')}
          >
            <Trash2Icon size={14} /> {t('detail.page.deleteButton')}
          </button>
        </div>
      </div>

      {/* ── Clone form ──────────────────────────── */}
      {showCloneForm && (
        <CloneBudgetForm
          budgetId={budgetId}
          budget={budget}
          onClose={() => setShowCloneForm(false)}
        />
      )}

      {/* ── Delete confirmation modal ──────────── */}
      {showDeleteConfirm && (
        <ConfirmDialog
          title={t('detail.page.deleteDialogTitle')}
          message={
            <Trans
              i18nKey="detail.page.deleteConfirmMessage"
              values={{ title: budget.title }}
              components={{ strong: <span className="font-semibold" /> }}
            />
          }
          confirmLabel={t('detail.page.deleteConfirmLabel')}
          isPending={deleteMutation.isPending}
          errorMessage={
            deleteMutation.isError
              ? t('detail.page.deleteErrorMessage')
              : null
          }
          onConfirm={() => deleteMutation.mutate(budgetId)}
          onCancel={() => setShowDeleteConfirm(false)}
        />
      )}

      {/* ── Income section ─────────────────────── */}
      <div className="mb-4">
        <div className="mb-2 flex items-center justify-between">
          <button
            onClick={() => setShowAddIncome(!showAddIncome)}
            className="text-sm font-medium text-brand-600 hover:text-brand-700 dark:text-brand-400 dark:hover:text-brand-300"
          >
            {t('detail.page.addIncome')}
          </button>
        </div>
        {showAddIncome && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              addIncomeMutation.mutate(newIncome);
            }}
            className="mb-4 flex gap-2 rounded-lg border border-gray-200 bg-white p-3 dark:border-gray-700 dark:bg-gray-800"
          >
            <input
              type="text"
              value={newIncome.label}
              onChange={(e) =>
                setNewIncome({ ...newIncome, label: e.target.value })
              }
              placeholder={t('detail.page.incomeLabelPlaceholder')}
              required
              className={`flex-1 ${fieldInputCompactClass}`}
            />
            <input
              type="number"
              value={newIncome.projected_amount}
              onChange={(e) =>
                setNewIncome({
                  ...newIncome,
                  projected_amount: e.target.value,
                })
              }
              placeholder="SOLL"
              step="0.01"
              className={`w-24 ${fieldInputCompactClass}`}
            />
            <input
              type="number"
              value={newIncome.actual_amount}
              onChange={(e) =>
                setNewIncome({
                  ...newIncome,
                  actual_amount: e.target.value,
                })
              }
              placeholder="IST"
              step="0.01"
              className={`w-24 ${fieldInputCompactClass}`}
            />
            <button
              type="submit"
              disabled={addIncomeMutation.isPending}
              className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {t('detail.page.add')}
            </button>
          </form>
        )}
        <IncomeTable budgetId={budgetId} incomes={budget.incomes} />
      </div>

      {/* ── Categories ─────────────────────────── */}
      <div className="mb-4">
        <h2 className="mb-2 text-lg font-semibold text-gray-900 dark:text-white">
          {t('detail.page.categoriesHeading')}
        </h2>
        {filledCategories.map((category) => (
          <div
            key={category.id}
            draggable
            onDragStart={() => handleDragStart(category.id)}
            onDragOver={handleDragOver}
            onDrop={() => handleDrop(category.id)}
            className={
              draggedCategoryId === category.id ? 'opacity-50' : 'opacity-100'
            }
          >
            <CategorySection category={category} budgetId={budgetId} />
          </div>
        ))}
        {pendingCategories.map((entry) => (
          <PendingCategoryCard
            key={entry.key}
            initialName={entry.name}
            isPending={commitPendingCategory.isPending}
            error={
              pendingError?.key === entry.key ? pendingError.message : null
            }
            onSubmit={(name, values) =>
              commitPendingCategory.mutate({ entry, name, values })
            }
            onDiscard={() =>
              setPendingCategories((prev) =>
                prev.filter((p) => p.key !== entry.key),
              )
            }
          />
        ))}
        <button
          type="button"
          onClick={() => setShowCategoryPicker(!showCategoryPicker)}
          aria-expanded={showCategoryPicker}
          className="mb-4 flex w-full items-center justify-center rounded-2xl border border-dashed border-gray-300 bg-white px-4 py-3 text-sm font-medium text-gray-500 hover:border-brand-400 hover:text-brand-600 dark:border-gray-700 dark:bg-gray-800 dark:text-gray-400 dark:hover:border-brand-500 dark:hover:text-brand-300"
        >
          {t('detail.page.addCategory')}
        </button>
        {showCategoryPicker && (
          <div className="mb-4 rounded-2xl border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800">
            {emptyCategories.length > 0 && (
              <>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-400 dark:text-gray-500">
                  {t('detail.page.emptyCategoriesHeading')}
                </p>
                <div className="mb-4 flex flex-wrap gap-2">
                  {emptyCategories.map((category) => (
                    <button
                      key={category.id}
                      type="button"
                      onClick={() =>
                        addPendingCategory({
                          name: category.name,
                          existingId: category.id,
                        })
                      }
                      className="rounded-full border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:border-brand-400 hover:text-brand-600 dark:border-gray-600 dark:text-gray-300 dark:hover:text-brand-300"
                    >
                      {categoryDisplayName(category.name)}
                    </button>
                  ))}
                </div>
              </>
            )}
            {suggestedCategories.length > 0 && (
              <>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-400 dark:text-gray-500">
                  {t('detail.page.suggestedCategoriesHeading')}
                </p>
                <div className="mb-4 flex flex-wrap gap-2">
                  {suggestedCategories.map((choice) => (
                    <button
                      key={choice.name}
                      type="button"
                      onClick={() => addPendingCategory({ name: choice.name })}
                      className="rounded-full border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:border-brand-400 hover:text-brand-600 dark:border-gray-600 dark:text-gray-300 dark:hover:text-brand-300"
                    >
                      {choice.display}
                    </button>
                  ))}
                </div>
              </>
            )}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const name = customCategoryName.trim();
                if (!name) return;
                addPendingCategory({ name });
                setCustomCategoryName('');
              }}
              className="flex gap-2"
            >
              <input
                type="text"
                value={customCategoryName}
                onChange={(e) => setCustomCategoryName(e.target.value)}
                placeholder={t('detail.page.categoryNamePlaceholder')}
                className={`flex-1 ${fieldInputCompactClass}`}
              />
              <button
                type="submit"
                className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700"
              >
                {t('detail.page.add')}
              </button>
            </form>
          </div>
        )}
        {budget.categories.length === 0 && (
          <div className="rounded-2xl border border-dashed border-gray-300 bg-white p-8 text-center dark:border-gray-700 dark:bg-gray-800">
            <p className="text-gray-500 dark:text-gray-500">
              {t('detail.page.noCategories')}
            </p>
          </div>
        )}
      </div>

      {/* ── Sticky summary bar ─────────────────── */}
      <SummaryBar summary={summary} />
    </div>
  );
}
