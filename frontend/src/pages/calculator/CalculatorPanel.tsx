/**
 * CalculatorPanel — the calculator (right column): display, keypad,
 * and the commit path that applies the result to the selected row.
 *
 * All calculator state lives here, so keystrokes re-render only this
 * panel — never the budget overview tree.
 */

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { expenseItemsApi, incomeApi } from '../../api';
import { ErrorBanner } from '../../components/ErrorBanner';
import { evaluateExpression, isOperatorChar } from '../../utils/calculator';
import { apiErrorMessage } from '../../utils/apiError';
import { formatCurrency, toNumber } from '../../utils/format';
import { invalidateBudgetData } from '../../utils/queryKeys';
import type { BudgetDetail } from '../../types';
import {
  OP_SYMBOL,
  decimalString,
  resolveRoundUp,
  type RoundUpTarget,
  round2,
} from './shared';
import type { Op, Target } from './shared';

interface CalculatorPanelProps {
  budget: BudgetDetail;
  selectedRow: string;
  /** The user's configured round-up target (Settings → Round-up);
   * null/undefined = the built-in MSCI World default. */
  roundUpTarget?: RoundUpTarget | null;
  onDeselectRow: () => void;
}

export function CalculatorPanel({
  budget,
  selectedRow,
  roundUpTarget,
  onDeselectRow,
}: CalculatorPanelProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const categories = budget.categories ?? [];

  // Which value of the selected row the calculator edits — toggled by
  // clicking the IST/SOLL tag inside the display
  const [field, setField] = useState<'ist' | 'soll'>('ist');
  // Round up: committed amounts are rounded up to the next full euro
  // (14.51 → 15.00; 3.00 → 4.00, i.e. the round-up is a full euro)
  const [roundUp, setRoundUp] = useState(false);

  // The selected row: either an expense item (item:<id>) or an income
  // row (income:<id>) — both work as the calculator's first argument.
  const target: Target | null = ((): Target | null => {
    if (!selectedRow) return null;
    if (selectedRow.startsWith('income:')) {
      const income = budget.incomes.find(
        (i) => `income:${i.id}` === selectedRow,
      );
      return income ? { kind: 'income', income } : null;
    }
    const item = categories
      .flatMap((c) => c.items)
      .find((i) => `item:${i.id}` === selectedRow);
    return item ? { kind: 'item', item } : null;
  })();

  // The row's currently edited value (IST or SOLL) — the calculator's
  // first argument. Read live from the query data, so it updates after
  // every commit.
  const seedValue = (() => {
    if (target === null) return null;
    if (target.kind === 'item') {
      return field === 'ist'
        ? toNumber(target.item.actual_cost)
        : toNumber(target.item.projected_cost);
    }
    return field === 'ist'
      ? toNumber(target.income.actual_amount)
      : toNumber(target.income.projected_amount);
  })();
  const seedString = seedValue !== null ? decimalString(seedValue) : '';
  // ── Calculator state ─────────────────────────
  // input: the typed number; op: the operation pending against the
  // row value ("23.40 + 5" = seed 23.40, op '+', input "5"). With no
  // op, committing input replaces the row value outright.
  const [input, setInput] = useState('');
  const [op, setOp] = useState<Op | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [flash, setFlash] = useState<string | null>(null);

  // The amount Enter would apply with the current display contents
  const pendingAmount = (() => {
    const expr = op && seedValue !== null ? `${seedValue}${op}${input}` : input;
    return expr ? evaluateExpression(expr) : null;
  })();

  // ── Input helpers ────────────────────────────
  const appendChar = (ch: string) => {
    setError(null);
    setFlash(null);
    if (isOperatorChar(ch)) return; // operators go through pressOperator
    setInput((prev) => {
      if (ch === '.') {
        // One dot per number; the trailing number (after the last
        // operator) decides — an empty one starts "0."
        const trailing = /[0-9.]*$/.exec(prev)?.[0] ?? '';
        if (trailing.includes('.')) return prev;
        return prev + (trailing === '' ? '0.' : '.');
      }
      return prev + ch;
    });
  };

  const pressOperator = (next: Op) => {
    // Operations anchor on the row value — no row, no operation
    if (seedValue === null) return;
    setError(null);
    setFlash(null);
    if (!op) {
      // Start an operation on the row value (discards a typed
      // set-value)
      setInput('');
      setOp(next);
    } else if (input === '') {
      // Nothing typed yet — just switch the pending operation
      setOp(next);
    } else {
      // Chain: fold the typed number into the expression, e.g.
      // "59.85 + 1" then "+" → "59.85 + 1+"; a trailing operator is
      // replaced (fixes a double-tap)
      setInput((prev) => {
        const last = prev[prev.length - 1];
        if (isOperatorChar(last)) return prev.slice(0, -1) + next;
        return prev + next;
      });
    }
  };

  const backspace = () => {
    setError(null);
    setInput((prev) => {
      if (prev) return prev.slice(0, -1);
      return prev;
    });
    if (!input && op) setOp(null);
  };

  const clear = () => {
    setInput('');
    setOp(null);
    setError(null);
  };

  /** Escape: clear the calculator first; if it's already empty,
   * deselect the row. */
  const escapeAction = () => {
    if (input || op) {
      clear();
    } else {
      setError(null);
      setFlash(null);
      onDeselectRow();
    }
  };

  /** Evaluate the pending expression in place (the "=" button/key). */
  const evaluate = () => {
    const expr = op && seedValue !== null ? `${seedValue}${op}${input}` : input;
    if (!expr) return;
    const value = evaluateExpression(expr);
    if (value === null) {
      setError(t('calculator.messages.incompleteExpression'));
      return;
    }
    setInput(decimalString(value));
    setOp(null);
    setError(null);
  };

  // ── Commit (apply the result to the row) ─────
  const onError = (err: unknown) => setError(apiErrorMessage(err));

  // One mutation for both row kinds: `value` replaces the row's IST or
  // SOLL amount (whichever the display's tag has selected).
  const updateTargetMutation = useMutation<
    void,
    unknown,
    { target: Target; value: number }
  >({
    mutationFn: async ({ target, value }) => {
      const decimal = decimalString(value);
      if (target.kind === 'item') {
        await expenseItemsApi.update(
          target.item.id,
          field === 'ist'
            ? { actual_cost: decimal }
            : { projected_cost: decimal },
        );
        return;
      }
      await incomeApi.update(
        target.income.id,
        field === 'ist'
          ? { actual_amount: decimal }
          : { projected_amount: decimal },
      );
    },
    onSuccess: () => invalidateBudgetData(queryClient, budget.id),
    onError,
  });

  const commit = () => {
    if (!selectedRow) {
      setError(t('calculator.messages.chooseRowFirst'));
      return;
    }
    if (pendingAmount === null) {
      setError(t('calculator.messages.amountRequired'));
      return;
    }
    if (!target) return;
    const raw = round2(pendingAmount);
    const previous = toNumber(seedValue ?? 0);
    const label =
      target.kind === 'item' ? target.item.label : target.income.label;

    // Round up: the working row gets the exact amount; the round-ups
    // of every typed number go to the MSCI World row (see
    // resolveRoundUp). The preview shows the same outcome.
    const outcome = resolveRoundUp(
      budget,
      target,
      field,
      op,
      input,
      roundUp,
      raw,
      roundUpTarget,
    );
    const amount = round2(outcome.applied);

    updateTargetMutation.mutate({ target, value: amount });
    if (outcome.msci && outcome.extraAmount !== null) {
      updateTargetMutation.mutate({
        target: { kind: 'item', item: outcome.msci },
        value: outcome.extraAmount,
      });
    }

    let roundNote = '';
    if (outcome.msci && outcome.roundDiff !== null) {
      roundNote =
        outcome.direction > 0
          ? t('calculator.flash.toMsci', {
              amount: formatCurrency(outcome.roundDiff),
              label: outcome.msci.label,
            })
          : t('calculator.flash.fromMsci', {
              amount: formatCurrency(outcome.roundDiff),
              label: outcome.msci.label,
            });
    } else if (outcome.roundedUp) {
      roundNote = t('calculator.flash.roundedUp');
    }

    setFlash(
      t('calculator.flash.set', {
        label,
        field: field === 'ist' ? 'IST' : 'SOLL',
        amount: formatCurrency(amount),
        previous: formatCurrency(previous),
      }) + roundNote,
    );

    setInput('');
    setOp(null);
  };

  // The window keydown handler must always see the latest commit and
  // input helpers, so keep them in a ref (updated after each render).
  const handlersRef = useRef({
    commit,
    evaluate,
    appendChar,
    pressOperator,
    backspace,
    escapeAction,
  });
  useEffect(() => {
    handlersRef.current = {
      commit,
      evaluate,
      appendChar,
      pressOperator,
      backspace,
      escapeAction,
    };
  });

  // ── Keyboard input (ignored while typing in a form field) ──
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === 'INPUT' ||
          target.tagName === 'SELECT' ||
          target.tagName === 'TEXTAREA' ||
          target.isContentEditable)
      ) {
        return;
      }
      if (e.ctrlKey || e.metaKey || e.altKey) return;

      const {
        commit: doCommit,
        evaluate: doEvaluate,
        appendChar: doAppend,
        pressOperator: doPressOperator,
        backspace: doBackspace,
        escapeAction: doEscapeAction,
      } = handlersRef.current;

      if (/^[0-9]$/.test(e.key)) {
        doAppend(e.key);
      } else if (e.key === '.' || e.key === ',') {
        doAppend('.');
      } else if (e.key === '+') {
        doPressOperator('+');
      } else if (e.key === '-') {
        doPressOperator('-');
      } else if (e.key === '*') {
        doPressOperator('*');
      } else if (e.key === '/') {
        e.preventDefault(); // avoid Firefox quick-find
        doPressOperator('/');
      } else if (e.key === '=') {
        e.preventDefault();
        doEvaluate();
      } else if (e.key === 'Enter') {
        e.preventDefault();
        doCommit();
      } else if (e.key === 'Backspace') {
        e.preventDefault();
        doBackspace();
      } else if (e.key === 'Escape') {
        doEscapeAction();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const canCommit =
    !!selectedRow && pendingAmount !== null && !updateTargetMutation.isPending;

  // ── Preview line: what the commit will produce ──
  const preview = (() => {
    if (pendingAmount === null || !target) return null;
    // Same resolver as the commit — the preview can never disagree
    // with what Enter will actually do.
    const outcome = resolveRoundUp(
      budget,
      target,
      field,
      op,
      input,
      roundUp,
      round2(pendingAmount),
      roundUpTarget,
    );
    let note = '';
    if (outcome.msci && outcome.roundDiff !== null) {
      note =
        outcome.direction > 0
          ? t('calculator.preview.toMsci', {
              amount: formatCurrency(outcome.roundDiff),
              label: outcome.msci.label,
            })
          : t('calculator.preview.fromMsci', {
              amount: formatCurrency(outcome.roundDiff),
              label: outcome.msci.label,
            });
    } else if (outcome.roundedUp) {
      note = t('calculator.preview.roundedUp');
    }
    const amount = round2(outcome.applied);
    const current = toNumber(seedValue ?? 0);
    if (op) {
      const typed = evaluateExpression(input);
      if (typed !== null) {
        return (
          t('calculator.preview.operation', {
            current: formatCurrency(current),
            op: OP_SYMBOL[op],
            typed: formatCurrency(round2(typed)),
            amount: formatCurrency(amount),
          }) + note
        );
      }
    }
    return (
      t('calculator.preview.set', {
        current: formatCurrency(current),
        amount: formatCurrency(amount),
      }) + note
    );
  })();

  // ── Calculator display ───────────────────────
  const display = op
    ? `${seedString} ${OP_SYMBOL[op]} ${input}`
    : input || seedString || '0';

  // Slightly taller keys on phones (thumb targets), standard on sm+
  const keyBase =
    'rounded-xl py-3.5 text-lg font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 disabled:opacity-40 disabled:cursor-not-allowed sm:py-3';

  const calcButtonClass = (variant: 'num' | 'op' | 'clear' | 'equals') => {
    const base = keyBase;
    switch (variant) {
      case 'op':
        return `${base} bg-gray-100 text-brand-700 hover:bg-gray-200 dark:bg-gray-700 dark:text-brand-300 dark:hover:bg-gray-600`;
      case 'clear':
        return `${base} bg-red-50 text-red-600 hover:bg-red-100 dark:bg-red-900/30 dark:text-red-300 dark:hover:bg-red-900/50`;
      case 'equals':
        return `${base} bg-brand-600 text-white hover:bg-brand-700`;
      default:
        return `${base} bg-white text-gray-900 border border-gray-300 hover:bg-gray-100 dark:bg-gray-800 dark:text-gray-100 dark:border-gray-700 dark:hover:bg-gray-700`;
    }
  };

  return (
    <div className="rounded-2xl border border-gray-200 bg-white p-4 dark:border-gray-700 dark:bg-gray-800">
      {/* ── Calculator display ────────────────── */}
      <div className="rounded-2xl bg-gray-900 px-3 py-2.5 text-right dark:bg-gray-950">
        <div className="flex items-center justify-between">
          {/* IST/SOLL tag — click to toggle which value is edited */}
          <button
            type="button"
            onClick={() => {
              setError(null);
              setFlash(null);
              setField((f) => (f === 'ist' ? 'soll' : 'ist'));
            }}
            title={
              field === 'ist'
                ? t('calculator.tooltips.istTag')
                : t('calculator.tooltips.sollTag')
            }
            className="break-all font-mono text-xl text-white/40 transition-colors hover:text-white/80"
          >
            {field}
          </button>
          <div
            className="min-h-7 min-w-0 flex-1 break-all text-right font-mono text-xl text-white"
            data-testid="calculator-display"
          >
            {display}
          </div>
        </div>
        <div className="mt-1 min-h-4 text-xs text-gray-400">
          {preview ??
            (pendingAmount !== null
              ? `= ${formatCurrency(round2(pendingAmount))}`
              : '')}
        </div>
      </div>

      {/* ── Error / success feedback ──────────── */}
      <ErrorBanner message={error} className="mt-3" />
      {flash && !error && (
        <p className="mt-3 rounded-lg bg-green-50 px-3 py-2 text-xs text-green-700 dark:bg-green-900/30 dark:text-green-300">
          {flash}
        </p>
      )}

      {/* ── Calculator buttons ────────────────── */}
      {/* Right column, top to bottom: ÷ × − + = */}
      <div className="mt-3 grid grid-cols-4 gap-2">
        <button
          type="button"
          className={calcButtonClass('clear')}
          onClick={clear}
        >
          C
        </button>
        <button
          type="button"
          className={calcButtonClass('num')}
          onClick={backspace}
        >
          ⌫
        </button>
        <button
          type="button"
          onClick={() => {
            setRoundUp((r) => !r);
            setError(null);
          }}
          title={t('calculator.tooltips.roundUp')}
          className={`${keyBase} ${
            roundUp
              ? 'bg-emerald-600 text-white hover:bg-emerald-700'
              : 'bg-gray-100 text-gray-700 hover:bg-gray-200 dark:bg-gray-700 dark:text-gray-300 dark:hover:bg-gray-600'
          }`}
        >
          €↑
        </button>
        <button
          type="button"
          className={calcButtonClass('op')}
          onClick={() => pressOperator('/')}
          disabled={seedValue === null}
          title={t('calculator.tooltips.divide')}
        >
          ÷
        </button>

        {['7', '8', '9'].map((d) => (
          <button
            key={d}
            type="button"
            className={calcButtonClass('num')}
            onClick={() => appendChar(d)}
          >
            {d}
          </button>
        ))}
        <button
          type="button"
          className={calcButtonClass('op')}
          onClick={() => pressOperator('*')}
          disabled={seedValue === null}
          title={t('calculator.tooltips.multiply')}
        >
          ×
        </button>

        {['4', '5', '6'].map((d) => (
          <button
            key={d}
            type="button"
            className={calcButtonClass('num')}
            onClick={() => appendChar(d)}
          >
            {d}
          </button>
        ))}
        <button
          type="button"
          className={calcButtonClass('op')}
          onClick={() => pressOperator('-')}
          disabled={seedValue === null}
          title={t('calculator.tooltips.subtract')}
        >
          −
        </button>

        {['1', '2', '3'].map((d) => (
          <button
            key={d}
            type="button"
            className={calcButtonClass('num')}
            onClick={() => appendChar(d)}
          >
            {d}
          </button>
        ))}
        <button
          type="button"
          className={calcButtonClass('op')}
          onClick={() => pressOperator('+')}
          disabled={seedValue === null}
          title={t('calculator.tooltips.add')}
        >
          +
        </button>

        <button
          type="button"
          className={`${calcButtonClass('num')} col-span-2`}
          onClick={() => appendChar('0')}
        >
          0
        </button>
        <button
          type="button"
          className={calcButtonClass('equals')}
          onClick={commit}
          disabled={!canCommit}
          title={t('calculator.tooltips.apply')}
        >
          ⏎
        </button>
        <button
          type="button"
          className={calcButtonClass('op')}
          onClick={evaluate}
          disabled={!input && !op}
          title={t('calculator.tooltips.evaluate')}
        >
          =
        </button>
      </div>
    </div>
  );
}
