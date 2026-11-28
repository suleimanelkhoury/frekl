/**
 * useHistoryDrillDown — shared state for the ExpenseHistoryModal
 * drill-down ("show every recorded entry for this row label").
 *
 * Used by ChartsPage, InvestmentsPage, RecurringItemsModal, and
 * GlobalSearch: `openFor(label)` mounts the modal, `close()` unmounts
 * it. The hook renders the modal for you — put `{history.modal}` at the
 * end of the page/modal body instead of re-declaring the conditional
 * mount in every caller.
 */

import { useState } from 'react';
import { ExpenseHistoryModal } from '../components/ExpenseHistoryModal';

export function useHistoryDrillDown() {
  const [historyLabel, setHistoryLabel] = useState<string | null>(null);
  return {
    /** The open drill-down's row label, or null when closed. */
    label: historyLabel,
    /** Open the drill-down for a row label. */
    openFor: setHistoryLabel,
    /** Close the drill-down. */
    close: () => setHistoryLabel(null),
    /** The mounted drill-down modal (renders nothing when closed). */
    modal: historyLabel ? (
      <ExpenseHistoryModal
        label={historyLabel}
        onClose={() => setHistoryLabel(null)}
      />
    ) : null,
  };
}
