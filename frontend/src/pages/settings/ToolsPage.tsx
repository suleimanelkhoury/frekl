/**
 * Settings → Tools — launchers for the cross-budget analysis views
 * and the calculator's round-up target. Each row opens its modal; the
 * modals carry their own explanations, so the rows only add a one-line
 * scope hint.
 */

import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { BudgetAnalysisModal } from '../../components/BudgetAnalysisModal';
import { LabelTranslationsModal } from '../../components/LabelTranslationsModal';
import { RecurringItemsModal } from '../../components/RecurringItemsModal';
import { RoundUpTargetModal } from '../../components/RoundUpTargetModal';
import { SettingsActionRow } from '../../components/SettingsRows';
import { rowListCardClass } from '../../utils/ui';

export function SettingsToolsPage() {
  const { t } = useTranslation();
  const [analysisOpen, setAnalysisOpen] = useState(false);
  const [subscriptionsOpen, setSubscriptionsOpen] = useState(false);
  const [translationsOpen, setTranslationsOpen] = useState(false);
  const [roundUpOpen, setRoundUpOpen] = useState(false);

  return (
    <div>
      <div className={rowListCardClass}>
        <SettingsActionRow
          title={t('settings.analysis.title')}
          description={t('settings.analysis.desc')}
          onClick={() => setAnalysisOpen(true)}
        />
        <SettingsActionRow
          title={t('settings.subscriptions.title')}
          description={t('settings.subscriptions.desc')}
          onClick={() => setSubscriptionsOpen(true)}
        />
        <SettingsActionRow
          title={t('settings.translations.title')}
          description={t('settings.translations.desc')}
          onClick={() => setTranslationsOpen(true)}
        />
        <SettingsActionRow
          title={t('settings.roundUp.title')}
          description={t('settings.roundUp.desc')}
          onClick={() => setRoundUpOpen(true)}
        />
      </div>

      {/* ── Budget analysis modal ─────────────── */}
      {analysisOpen && (
        <BudgetAnalysisModal onClose={() => setAnalysisOpen(false)} />
      )}

      {/* ── Subscriptions modal ───────────────── */}
      {subscriptionsOpen && (
        <RecurringItemsModal onClose={() => setSubscriptionsOpen(false)} />
      )}
      {translationsOpen && (
        <LabelTranslationsModal onClose={() => setTranslationsOpen(false)} />
      )}
      {roundUpOpen && (
        <RoundUpTargetModal onClose={() => setRoundUpOpen(false)} />
      )}
    </div>
  );
}
