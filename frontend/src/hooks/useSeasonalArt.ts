/**
 * useSeasonalArt — tiny external-store hook for the seasonal card
 * art preference (Settings → Appearance). Persisted in localStorage,
 * default ON; every mounted consumer re-renders the moment it flips,
 * so toggling updates the dashboard cards instantly.
 *
 * Deliberately not a context: a boolean with two readers (the cards
 * and the settings row) doesn't need a provider — useSyncExternalStore
 * gives the same instant cross-component sync with none of the setup.
 */

import { useSyncExternalStore } from 'react';

const KEY = 'seasonal-art';
const listeners = new Set<() => void>();

/** Read the preference; anything but 'off' means enabled. */
function getSnapshot(): boolean {
  return localStorage.getItem(KEY) !== 'off';
}

function setEnabled(on: boolean) {
  localStorage.setItem(KEY, on ? 'on' : 'off');
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function useSeasonalArt(): [boolean, (on: boolean) => void] {
  return [useSyncExternalStore(subscribe, getSnapshot), setEnabled];
}
