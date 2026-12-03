/**
 * Goals Page — savings goals tracked from budget categories.
 *
 * Every goal points at one of the user's categories and a start–end
 * window (month granularity); progress is computed server-side from
 * the actual amounts booked in that category across their budgets
 * inside the window. The budget is the single source of truth —
 * filling a goal means booking entries, so there is no manual-entry
 * affordance here at all.
 *
 * Cards show the live progress, a period pill, a pace hint ("€258.33/
 * month needed · by June 2027") and the tracked category. Create and
 * edit share one Modal with the mutation inside, so error state stays
 * local to the dialog; deleting goes through ConfirmDialog in the
 * page (it needs the card's context).
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { goalsApi } from '../api/goals';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { ErrorBanner } from '../components/ErrorBanner';
import { CalendarDaysIcon, TargetIcon, Trash2Icon } from '../components/Icons';
import { Modal } from '../components/Modal';
import { Spinner } from '../components/Spinner';
import { apiErrorMessage } from '../utils/apiError';
import { balanceColor } from '../utils/balance';
import { categoryDisplayName } from '../utils/categoryDisplay';
import { formatCurrency, formatMonthYear, toNumber } from '../utils/format';
import { queryKeys } from '../utils/queryKeys';
import {
  fieldInputClass,
  fieldLabelClass,
  iconDeleteButtonClass,
  neutralButtonClass,
  primaryButtonClass,
} from '../utils/ui';
import type {
  SavingsGoal,
  YearlyGoal,
  YearlyProgress,
} from '../types';

const cardTitleClass = 'text-sm font-semibold text-gray-900 dark:text-white';
const mutedTextClass = 'text-xs text-gray-500 dark:text-gray-400';

/** Whole months between now and the goal's end (0 = due this month). */
function monthsUntil(isoDate: string): number {
  const target = new Date(`${isoDate}T00:00:00`);
  const now = new Date();
  return (
    (target.getFullYear() - now.getFullYear()) * 12 +
    (target.getMonth() - now.getMonth())
  );
}

/** "Jun 2027" from an ISO date — the window is month-granular. */
function formatMonthOf(isoDate: string): string {
  const d = new Date(`${isoDate}T00:00:00`);
  return formatMonthYear(d.getMonth() + 1, d.getFullYear());
}

export function GoalsPage() {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const { data: goals, isLoading } = useQuery({
    queryKey: queryKeys.goals,
    queryFn: goalsApi.list,
  });
  const { data: yearlyGoals, isLoading: yearlyLoading } = useQuery({
    queryKey: queryKeys.yearlyGoals,
    queryFn: goalsApi.listYearly,
  });

  const [showCreate, setShowCreate] = useState(false);
  const [editGoal, setEditGoal] = useState<SavingsGoal | null>(null);
  const [deletingGoal, setDeletingGoal] = useState<SavingsGoal | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const [showYearlyCreate, setShowYearlyCreate] = useState(false);
  const [editYearlyGoal, setEditYearlyGoal] = useState<YearlyGoal | null>(null);
  const [deletingYearlyGoal, setDeletingYearlyGoal] =
    useState<YearlyGoal | null>(null);
  const [yearlyDeleteError, setYearlyDeleteError] = useState<string | null>(
    null,
  );

  const deleteGoalMutation = useMutation({
    mutationFn: (goal: SavingsGoal) => goalsApi.delete(goal.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.goals });
      setDeletingGoal(null);
      setDeleteError(null);
    },
    onError: (err) => setDeleteError(apiErrorMessage(err)),
  });

  const deleteYearlyGoalMutation = useMutation({
    mutationFn: (goal: YearlyGoal) => goalsApi.deleteYearly(goal.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.yearlyGoals });
      setDeletingYearlyGoal(null);
      setYearlyDeleteError(null);
    },
    onError: (err) => setYearlyDeleteError(apiErrorMessage(err)),
  });

  return (
    <div className="max-w-4xl">
      {/* ── Savings goals ─────────────────────── */}
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          {t('goals.savingsTitle')}
        </h2>
        <button
          onClick={() => setShowCreate(true)}
          className={`inline-flex items-center gap-2 ${primaryButtonClass}`}
        >
          <TargetIcon size={14} /> {t('goals.newGoal')}
        </button>
      </div>

      {isLoading && <Spinner />}

      {goals && goals.length === 0 && (
        <div className="rounded-2xl border border-dashed border-gray-300 p-10 text-center dark:border-gray-600">
          <TargetIcon size={32} className="mx-auto text-gray-400" />
          <p className="mt-3 text-sm text-gray-500 dark:text-gray-400">
            {t('goals.empty.text')}
          </p>
          <button
            onClick={() => setShowCreate(true)}
            className={`mt-4 ${primaryButtonClass}`}
          >
            {t('goals.empty.cta')}
          </button>
        </div>
      )}

      <ErrorBanner message={deleteError} className="mb-4" />

      <div className="grid gap-4 md:grid-cols-2">
        {(goals ?? []).map((goal) => (
          <GoalCard
            key={goal.id}
            goal={goal}
            onEdit={() => setEditGoal(goal)}
            onDelete={() => setDeletingGoal(goal)}
          />
        ))}
      </div>

      {/* ── Yearly goals ──────────────────────── */}
      <div className="mb-3 mt-10 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          {t('goals.yearly.title')}
        </h2>
        <button
          onClick={() => setShowYearlyCreate(true)}
          className={`inline-flex items-center gap-2 ${primaryButtonClass}`}
        >
          <TargetIcon size={14} /> {t('goals.yearly.newGoal')}
        </button>
      </div>

      {yearlyLoading && <Spinner />}

      {yearlyGoals && yearlyGoals.length === 0 && (
        <div className="rounded-2xl border border-dashed border-gray-300 p-10 text-center dark:border-gray-600">
          <TargetIcon size={32} className="mx-auto text-gray-400" />
          <p className="mt-3 text-sm text-gray-500 dark:text-gray-400">
            {t('goals.yearly.empty')}
          </p>
        </div>
      )}

      <ErrorBanner message={yearlyDeleteError} className="mb-4" />

      <div className="grid gap-4 md:grid-cols-2">
        {(yearlyGoals ?? []).flatMap((goal) =>
          [...goal.years]
            .sort((a, b) => b.year - a.year)
            .map((progress) => (
              <YearlyGoalCard
                key={`${goal.id}-${progress.year}`}
                goal={goal}
                progress={progress}
                onEdit={() => setEditYearlyGoal(goal)}
                onDelete={() => setDeletingYearlyGoal(goal)}
              />
            )),
        )}
      </div>

      {/* ── Dialogs ───────────────────────────── */}
      {showCreate && <GoalFormModal onClose={() => setShowCreate(false)} />}
      {editGoal && (
        <GoalFormModal goal={editGoal} onClose={() => setEditGoal(null)} />
      )}
      {deletingGoal && (
        <ConfirmDialog
          title={t('goals.delete.goalTitle')}
          message={t('goals.delete.goalMessage', { name: deletingGoal.name })}
          confirmLabel={t('common.actions.delete')}
          isPending={deleteGoalMutation.isPending}
          errorMessage={deleteError}
          onConfirm={() => deleteGoalMutation.mutate(deletingGoal)}
          onCancel={() => {
            setDeletingGoal(null);
            setDeleteError(null);
          }}
        />
      )}
      {showYearlyCreate && (
        <YearlyGoalFormModal onClose={() => setShowYearlyCreate(false)} />
      )}
      {editYearlyGoal && (
        <YearlyGoalFormModal
          goal={editYearlyGoal}
          onClose={() => setEditYearlyGoal(null)}
        />
      )}
      {deletingYearlyGoal && (
        <ConfirmDialog
          title={t('goals.delete.goalTitle')}
          message={t('goals.delete.goalMessage', {
            name: deletingYearlyGoal.name,
          })}
          confirmLabel={t('common.actions.delete')}
          isPending={deleteYearlyGoalMutation.isPending}
          errorMessage={yearlyDeleteError}
          onConfirm={() => deleteYearlyGoalMutation.mutate(deletingYearlyGoal)}
          onCancel={() => {
            setDeletingYearlyGoal(null);
            setYearlyDeleteError(null);
          }}
        />
      )}
    </div>
  );
}

// ── Goal card ────────────────────────────────

interface GoalCardProps {
  goal: SavingsGoal;
  onEdit: () => void;
  onDelete: () => void;
}

function GoalCard({ goal, onEdit, onDelete }: GoalCardProps) {
  const { t } = useTranslation();

  const reached = goal.progress >= 1;
  const months = monthsUntil(goal.end_date);

  // Period pill: "December 2026 – June 2027" (single month when equal).
  const startMonth = formatMonthOf(goal.start_date);
  const endMonth = formatMonthOf(goal.end_date);
  const period =
    startMonth === endMonth ? startMonth : `${startMonth} – ${endMonth}`;

  // Pace hint: only meaningful while the goal is unfinished.
  const pace = (() => {
    if (reached) return null;
    if (months < 0) return t('goals.card.deadlinePassed');
    const needed = toNumber(goal.remaining) / Math.max(months, 1);
    const by = t('goals.card.deadline', {
      date: formatMonthOf(goal.end_date),
    });
    if (months === 0)
      return `${t('goals.card.needed', {
        amount: formatCurrency(needed),
      })} · ${by}`;
    return `${t('goals.card.perMonth', {
      amount: formatCurrency(needed),
    })} · ${by}`;
  })();

  return (
    <section
      className={`rounded-2xl border bg-white p-5 shadow-sm dark:bg-gray-800 ${
        reached
          ? 'border-teal-500/50 dark:border-teal-500/40'
          : 'border-gray-200 dark:border-gray-700'
      }`}
    >
      {/* ── Header: name + period pill ────────── */}
      <div className="flex items-start justify-between gap-3">
        <h2 className={cardTitleClass}>{goal.name}</h2>
        <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-600 dark:bg-gray-700 dark:text-gray-300">
          <CalendarDaysIcon size={12} />
          {period}
        </span>
      </div>

      {/* ── Progress ──────────────────────────── */}
      <div className="mt-3 flex items-baseline justify-between">
        <span className="text-xl font-semibold text-gray-900 dark:text-white">
          {formatCurrency(goal.current_amount)}{' '}
          <span className="text-sm font-normal text-gray-500 dark:text-gray-400">
            {t('goals.card.of')} {formatCurrency(goal.target_amount)}
          </span>
        </span>
        <span
          className={`text-sm font-semibold ${balanceColor(
            toNumber(goal.progress),
          )}`}
        >
          {Math.round(goal.progress * 100)}%
        </span>
      </div>
      <div className="mt-2 h-2 w-full rounded-full bg-gray-100 dark:bg-gray-700">
        <div
          className={`h-2 rounded-full transition-all ${
            reached
              ? 'bg-teal-600 dark:bg-teal-500'
              : 'bg-brand-600 dark:bg-brand-500'
          }`}
          style={{
            width: `${Math.min(Math.max(goal.progress, 0), 1) * 100}%`,
          }}
        />
      </div>

      {/* ── Status line ───────────────────────── */}
      <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
        {reached ? (
          toNumber(goal.remaining) < 0 ? (
            <span className="font-medium text-teal-600 dark:text-teal-400">
              🎉 {t('goals.card.reached')} ·{' '}
              {t('goals.card.overfilled', {
                amount: formatCurrency(Math.abs(toNumber(goal.remaining))),
              })}
            </span>
          ) : (
            <span className="font-medium text-teal-600 dark:text-teal-400">
              🎉 {t('goals.card.reached')}
            </span>
          )
        ) : (
          <>
            {t('goals.card.trackedFrom', {
              category: categoryDisplayName(goal.category_name),
            })}
            {` · ${t('goals.card.remaining', {
              amount: formatCurrency(goal.remaining),
            })}`}
            {pace && ` · ${pace}`}
          </>
        )}
      </p>

      {/* ── Actions ───────────────────────────── */}
      <div className="mt-4 flex items-center justify-end gap-1">
        <button
          type="button"
          onClick={onEdit}
          title={t('goals.form.editTitle')}
          className="rounded-lg px-2 py-1.5 text-sm font-medium text-gray-600 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-700"
        >
          {t('common.actions.edit')}
        </button>
        <button
          type="button"
          onClick={onDelete}
          title={t('goals.delete.goalTitle')}
          className={iconDeleteButtonClass}
        >
          <Trash2Icon size={14} />
        </button>
      </div>
    </section>
  );
}

// ── Create / edit form ───────────────────────

interface GoalFormModalProps {
  /** Present = edit mode; absent = create. */
  goal?: SavingsGoal;
  onClose: () => void;
}

function GoalFormModal({ goal, onClose }: GoalFormModalProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [name, setName] = useState(goal?.name ?? '');
  const [target, setTarget] = useState(goal?.target_amount ?? '');
  // Month inputs ("YYYY-MM"); stored as first-of-month dates.
  const [start, setStart] = useState(goal?.start_date?.slice(0, 7) ?? '');
  const [end, setEnd] = useState(goal?.end_date?.slice(0, 7) ?? '');
  const [category, setCategory] = useState(goal?.category_name ?? '');
  const [error, setError] = useState<string | null>(null);

  // The picker lists the user's existing categories — the goal reads
  // its progress from the one it points at.
  const { data: categoryNames } = useQuery({
    queryKey: queryKeys.goalCategoryNames,
    queryFn: goalsApi.categoryNames,
  });

  const mutation = useMutation({
    mutationFn: (values: {
      name: string;
      target_amount: string;
      start_date: string;
      end_date: string;
      category_name: string;
    }) => (goal ? goalsApi.update(goal.id, values) : goalsApi.create(values)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.goals });
      onClose();
    },
    onError: (err) => setError(apiErrorMessage(err)),
  });

  const submit = () => {
    if (!name.trim() || !target) {
      setError(t('goals.form.errorRequired'));
      return;
    }
    if (toNumber(target) <= 0) {
      setError(t('goals.form.errorTarget'));
      return;
    }
    if (!start || !end) {
      setError(t('goals.form.errorWindow'));
      return;
    }
    if (!category) {
      setError(t('goals.form.errorCategory'));
      return;
    }
    mutation.mutate({
      name: name.trim(),
      target_amount: target,
      start_date: `${start}-01`,
      end_date: `${end}-01`,
      category_name: category,
    });
  };

  return (
    <Modal
      title={goal ? t('goals.form.editTitle') : t('goals.form.createTitle')}
      onClose={onClose}
    >
      <ErrorBanner message={error} className="mb-4" />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
        className="space-y-4"
      >
        <div>
          <label htmlFor="goal-name" className={fieldLabelClass}>
            {t('goals.form.nameLabel')}
          </label>
          <input
            id="goal-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={t('goals.form.namePlaceholder')}
            maxLength={100}
            className={fieldInputClass}
            autoFocus
          />
        </div>
        <div>
          <label htmlFor="goal-target" className={fieldLabelClass}>
            {t('goals.form.targetLabel')}
          </label>
          <input
            id="goal-target"
            type="number"
            step="0.01"
            min="0.01"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            className={fieldInputClass}
          />
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="goal-start" className={fieldLabelClass}>
              {t('goals.form.startLabel')}
            </label>
            <input
              id="goal-start"
              type="month"
              value={start}
              onChange={(e) => setStart(e.target.value)}
              className={fieldInputClass}
            />
          </div>
          <div>
            <label htmlFor="goal-end" className={fieldLabelClass}>
              {t('goals.form.endLabel')}
            </label>
            <input
              id="goal-end"
              type="month"
              value={end}
              onChange={(e) => setEnd(e.target.value)}
              className={fieldInputClass}
            />
          </div>
        </div>
        <div>
          <label htmlFor="goal-category" className={fieldLabelClass}>
            {t('goals.form.categoryLabel')}
          </label>
          <select
            id="goal-category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className={fieldInputClass}
          >
            <option value="">{t('goals.form.categoryPlaceholder')}</option>
            {(categoryNames ?? []).map((name) => (
              <option key={name} value={name}>
                {categoryDisplayName(name)}
              </option>
            ))}
          </select>
          <p className={`mt-1 ${mutedTextClass}`}>
            {t('goals.form.trackedHint')}
          </p>
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={onClose}
            className={neutralButtonClass}
          >
            {t('goals.form.cancel')}
          </button>
          <button
            type="submit"
            disabled={mutation.isPending}
            className={`inline-flex items-center gap-2 ${primaryButtonClass}`}
          >
            {goal ? t('goals.form.save') : t('goals.form.create')}
          </button>
        </div>
      </form>
    </Modal>
  );
}

// ── Yearly goal card ─────────────────────────

interface YearlyGoalCardProps {
  goal: YearlyGoal;
  progress: YearlyProgress;
  onEdit: () => void;
  onDelete: () => void;
}

function YearlyGoalCard({
  goal,
  progress,
  onEdit,
  onDelete,
}: YearlyGoalCardProps) {
  const { t } = useTranslation();

  const reached = progress.progress >= 1;
  // The window is the year; the pace deadline is its December.
  const months = monthsUntil(`${progress.year}-12-01`);

  const pace = (() => {
    if (reached) return null;
    if (months < 0) return t('goals.card.deadlinePassed');
    const needed = toNumber(progress.remaining) / Math.max(months, 1);
    const by = t('goals.card.deadline', {
      date: formatMonthOf(`${progress.year}-12-01`),
    });
    if (months === 0)
      return `${t('goals.card.needed', {
        amount: formatCurrency(needed),
      })} · ${by}`;
    return `${t('goals.card.perMonth', {
      amount: formatCurrency(needed),
    })} · ${by}`;
  })();

  return (
    <section
      className={`rounded-2xl border bg-white p-5 shadow-sm dark:bg-gray-800 ${
        reached
          ? 'border-teal-500/50 dark:border-teal-500/40'
          : 'border-gray-200 dark:border-gray-700'
      }`}
    >
      {/* ── Header: name + year pill ──────────── */}
      <div className="flex items-start justify-between gap-3">
        <h2 className={cardTitleClass}>{goal.name}</h2>
        <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-600 dark:bg-gray-700 dark:text-gray-300">
          <CalendarDaysIcon size={12} />
          {progress.year}
        </span>
      </div>

      {/* ── Progress ──────────────────────────── */}
      <div className="mt-3 flex items-baseline justify-between">
        <span className="text-xl font-semibold text-gray-900 dark:text-white">
          {formatCurrency(progress.current_amount)}{' '}
          <span className="text-sm font-normal text-gray-500 dark:text-gray-400">
            {t('goals.card.of')} {formatCurrency(goal.target_amount)}
          </span>
        </span>
        <span
          className={`text-sm font-semibold ${balanceColor(
            toNumber(progress.progress),
          )}`}
        >
          {Math.round(progress.progress * 100)}%
        </span>
      </div>
      <div className="mt-2 h-2 w-full rounded-full bg-gray-100 dark:bg-gray-700">
        <div
          className={`h-2 rounded-full transition-all ${
            reached
              ? 'bg-teal-600 dark:bg-teal-500'
              : 'bg-brand-600 dark:bg-brand-500'
          }`}
          style={{
            width: `${Math.min(Math.max(progress.progress, 0), 1) * 100}%`,
          }}
        />
      </div>

      {/* ── Status line ───────────────────────── */}
      <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
        {reached ? (
          toNumber(progress.remaining) < 0 ? (
            <span className="font-medium text-teal-600 dark:text-teal-400">
              🎉 {t('goals.card.reached')} ·{' '}
              {t('goals.card.overfilled', {
                amount: formatCurrency(Math.abs(toNumber(progress.remaining))),
              })}
            </span>
          ) : (
            <span className="font-medium text-teal-600 dark:text-teal-400">
              🎉 {t('goals.card.reached')}
            </span>
          )
        ) : (
          <>
            {t('goals.card.trackedFrom', {
              category: categoryDisplayName(goal.category_name),
            })}
            {` · ${t('goals.card.remaining', {
              amount: formatCurrency(progress.remaining),
            })}`}
            {pace && ` · ${pace}`}
          </>
        )}
      </p>

      {/* ── Actions ───────────────────────────── */}
      <div className="mt-4 flex items-center justify-end gap-1">
        <button
          type="button"
          onClick={onEdit}
          title={t('goals.yearly.editTitle')}
          className="rounded-lg px-2 py-1.5 text-sm font-medium text-gray-600 hover:bg-gray-100 dark:text-gray-300 dark:hover:bg-gray-700"
        >
          {t('common.actions.edit')}
        </button>
        <button
          type="button"
          onClick={onDelete}
          title={t('goals.delete.goalTitle')}
          className={iconDeleteButtonClass}
        >
          <Trash2Icon size={14} />
        </button>
      </div>
    </section>
  );
}

// ── Yearly goal create / edit form ───────────

interface YearlyGoalFormModalProps {
  /** Present = edit mode; absent = create. */
  goal?: YearlyGoal;
  onClose: () => void;
}

function YearlyGoalFormModal({ goal, onClose }: YearlyGoalFormModalProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [name, setName] = useState(goal?.name ?? '');
  const [target, setTarget] = useState(goal?.target_amount ?? '');
  const [category, setCategory] = useState(goal?.category_name ?? '');
  const [error, setError] = useState<string | null>(null);

  const { data: categoryNames } = useQuery({
    queryKey: queryKeys.goalCategoryNames,
    queryFn: goalsApi.categoryNames,
  });

  const mutation = useMutation({
    mutationFn: (values: {
      name: string;
      target_amount: string;
      category_name: string;
    }) =>
      goal
        ? goalsApi.updateYearly(goal.id, values)
        : goalsApi.createYearly(values),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.yearlyGoals });
      onClose();
    },
    onError: (err) => setError(apiErrorMessage(err)),
  });

  const submit = () => {
    if (!name.trim() || !target) {
      setError(t('goals.form.errorRequired'));
      return;
    }
    if (toNumber(target) <= 0) {
      setError(t('goals.form.errorTarget'));
      return;
    }
    if (!category) {
      setError(t('goals.form.errorCategory'));
      return;
    }
    mutation.mutate({
      name: name.trim(),
      target_amount: target,
      category_name: category,
    });
  };

  return (
    <Modal
      title={goal ? t('goals.yearly.editTitle') : t('goals.yearly.createTitle')}
      onClose={onClose}
    >
      <ErrorBanner message={error} className="mb-4" />
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
        className="space-y-4"
      >
        <div>
          <label htmlFor="yearly-name" className={fieldLabelClass}>
            {t('goals.form.nameLabel')}
          </label>
          <input
            id="yearly-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={t('goals.form.namePlaceholder')}
            maxLength={100}
            className={fieldInputClass}
            autoFocus
          />
        </div>
        <div>
          <label htmlFor="yearly-target" className={fieldLabelClass}>
            {t('goals.form.targetLabel')}
          </label>
          <input
            id="yearly-target"
            type="number"
            step="0.01"
            min="0.01"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            className={fieldInputClass}
          />
          <p className={`mt-1 ${mutedTextClass}`}>
            {t('goals.yearly.targetHint')}
          </p>
        </div>
        <div>
          <label htmlFor="yearly-category" className={fieldLabelClass}>
            {t('goals.form.categoryLabel')}
          </label>
          <select
            id="yearly-category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className={fieldInputClass}
          >
            <option value="">{t('goals.form.categoryPlaceholder')}</option>
            {(categoryNames ?? []).map((name) => (
              <option key={name} value={name}>
                {categoryDisplayName(name)}
              </option>
            ))}
          </select>
          <p className={`mt-1 ${mutedTextClass}`}>
            {t('goals.form.trackedHint')}
          </p>
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={onClose}
            className={neutralButtonClass}
          >
            {t('goals.form.cancel')}
          </button>
          <button
            type="submit"
            disabled={mutation.isPending}
            className={`inline-flex items-center gap-2 ${primaryButtonClass}`}
          >
            {goal ? t('goals.form.save') : t('goals.form.create')}
          </button>
        </div>
      </form>
    </Modal>
  );
}
