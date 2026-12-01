/**
 * Settings Layout — the settings navigation with the selected section
 * rendered in an Outlet (the GitHub/GitLab settings pattern: a left
 * nav rail of task destinations, one focused section per view, every
 * section deep-linkable at /settings/<section>).
 *
 * Desktop: vertical nav rail, active item highlighted, the destructive
 * logout separated below a divider at the bottom (NN/g: less-important
 * actions last; destructive actions apart from the rest).
 * Mobile: the same destinations as a horizontally scrollable pill row —
 * same labels, no renaming.
 */

import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../hooks/useAuth';
import { pageTitleClass, pillButtonClass } from '../../utils/ui';

/** Task-named destinations — labels describe the user's job, not the
 * underlying feature (settings. sections.*.title). */
const SECTIONS = [
  { to: 'account', labelKey: 'settings.sections.account.title' },
  { to: 'appearance', labelKey: 'settings.sections.appearance.title' },
  { to: 'tools', labelKey: 'settings.sections.tools.title' },
  { to: 'data', labelKey: 'settings.sections.data.title' },
  { to: 'about', labelKey: 'settings.sections.about.title' },
] as const;

const navItemClass = ({ isActive }: { isActive: boolean }) =>
  `block rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
    isActive
      ? 'bg-gray-100 text-gray-900 dark:bg-gray-800 dark:text-white'
      : 'text-gray-600 hover:bg-gray-50 dark:text-gray-400 dark:hover:bg-gray-800'
  }`;

export function SettingsLayout() {
  const { t } = useTranslation();
  const { logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="max-w-4xl">
      <h1 className={pageTitleClass}>
        {t('settings.title')}
      </h1>

      {/* ── Mobile: pill row with the same destinations ── */}
      <nav
        aria-label={t('settings.title')}
        className="mb-6 flex gap-2 overflow-x-auto pb-1 md:hidden"
      >
        {SECTIONS.map((section) => (
          <NavLink
            key={section.to}
            to={section.to}
            className={({ isActive }) =>
              `${pillButtonClass(isActive)} shrink-0`
            }
          >
            {t(section.labelKey)}
          </NavLink>
        ))}
        <button
          type="button"
          onClick={handleLogout}
          className="shrink-0 rounded-lg px-4 py-2 text-sm font-medium text-red-600 transition-colors hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-900/20"
        >
          {t('settings.logout.title')}
        </button>
      </nav>

      <div className="md:flex md:gap-10">
        {/* ── Desktop: nav rail ──────────────────── */}
        <nav
          aria-label={t('settings.title')}
          className="hidden w-48 shrink-0 md:block"
        >
          <ul className="space-y-1">
            {SECTIONS.map((section) => (
              <li key={section.to}>
                <NavLink to={section.to} className={navItemClass}>
                  {t(section.labelKey)}
                </NavLink>
              </li>
            ))}
          </ul>
          <div className="mt-4 border-t border-gray-200 pt-4 dark:border-gray-700">
            <button
              type="button"
              onClick={handleLogout}
              className="w-full rounded-lg px-3 py-2 text-left text-sm font-medium text-red-600 transition-colors hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-900/20"
            >
              {t('settings.logout.title')}
            </button>
          </div>
        </nav>

        {/* ── Selected section ───────────────────── */}
        <div className="min-w-0 flex-1">
          <Outlet />
        </div>
      </div>
    </div>
  );
}
