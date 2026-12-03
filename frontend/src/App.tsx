import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { lazy, Suspense } from 'react';
import type { ReactNode } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Spinner } from './components/Spinner';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';

// ── Route-level code splitting ────────────────
// Each page loads as its own chunk on first visit, so the initial
// bundle stays small (Recharts alone is ~400 kB and only the Charts
// page needs it). Layout stays eager — it renders on every route.
const DashboardPage = lazy(() =>
  import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })),
);
const BudgetDetailPage = lazy(() =>
  import('./pages/BudgetDetailPage').then((m) => ({
    default: m.BudgetDetailPage,
  })),
);
const ChartsPage = lazy(() =>
  import('./pages/ChartsPage').then((m) => ({ default: m.ChartsPage })),
);
const InvestmentsPage = lazy(() =>
  import('./pages/InvestmentsPage').then((m) => ({
    default: m.InvestmentsPage,
  })),
);
const SettingsRoundUpPage = lazy(() =>
  import('./pages/settings/RoundUpPage').then((m) => ({
    default: m.SettingsRoundUpPage,
  })),
);
const GoalsPage = lazy(() =>
  import('./pages/GoalsPage').then((m) => ({ default: m.GoalsPage })),
);
const CalculatorPage = lazy(() =>
  import('./pages/calculator/CalculatorPage').then((m) => ({
    default: m.CalculatorPage,
  })),
);
const SettingsLayout = lazy(() =>
  import('./pages/settings/SettingsLayout').then((m) => ({
    default: m.SettingsLayout,
  })),
);
const SettingsAccountPage = lazy(() =>
  import('./pages/settings/AccountPage').then((m) => ({
    default: m.SettingsAccountPage,
  })),
);
const SettingsAppearancePage = lazy(() =>
  import('./pages/settings/AppearancePage').then((m) => ({
    default: m.SettingsAppearancePage,
  })),
);
const SettingsToolsPage = lazy(() =>
  import('./pages/settings/ToolsPage').then((m) => ({
    default: m.SettingsToolsPage,
  })),
);
const SettingsDataPage = lazy(() =>
  import('./pages/settings/DataPage').then((m) => ({
    default: m.SettingsDataPage,
  })),
);
const SettingsAboutPage = lazy(() =>
  import('./pages/settings/AboutPage').then((m) => ({
    default: m.SettingsAboutPage,
  })),
);
const LoginPage = lazy(() =>
  import('./pages/LoginPage').then((m) => ({ default: m.LoginPage })),
);
const RegisterPage = lazy(() =>
  import('./pages/RegisterPage').then((m) => ({ default: m.RegisterPage })),
);

/** Full-page fallback shown while a route chunk loads. */
function PageFallback() {
  return (
    <div className="flex min-h-[60vh] items-center justify-center">
      <Spinner />
    </div>
  );
}

/** Wrap a lazy page so navigation keeps the sidebar mounted while the
 * chunk loads (fallback only replaces the routed content). */
function page(element: ReactNode) {
  return <Suspense fallback={<PageFallback />}>{element}</Suspense>;
}

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 30_000,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              {/* ── Public routes ─────────────────── */}
              <Route path="/login" element={page(<LoginPage />)} />
              <Route path="/register" element={page(<RegisterPage />)} />

              {/* ── Protected routes ─────────────── */}
              <Route element={<ProtectedRoute />}>
                <Route element={<Layout />}>
                  <Route path="/" element={page(<DashboardPage />)} />
                  <Route
                    path="/budgets/:id"
                    element={page(<BudgetDetailPage />)}
                  />
                  <Route path="/charts" element={page(<ChartsPage />)} />
                  <Route
                    path="/investments"
                    element={page(<InvestmentsPage />)}
                  />
                  <Route path="/goals" element={page(<GoalsPage />)} />
                  <Route
                    path="/calculator"
                    element={page(<CalculatorPage />)}
                  />
                  {/* Settings — one focused section per view */}
                  <Route path="/settings" element={page(<SettingsLayout />)}>
                    <Route index element={<Navigate to="account" replace />} />
                    <Route
                      path="account"
                      element={page(<SettingsAccountPage />)}
                    />
                    <Route
                      path="appearance"
                      element={page(<SettingsAppearancePage />)}
                    />
                    <Route path="tools" element={page(<SettingsToolsPage />)} />
                    <Route
                      path="round-up"
                      element={page(<SettingsRoundUpPage />)}
                    />
                    <Route path="data" element={page(<SettingsDataPage />)} />
                    <Route path="about" element={page(<SettingsAboutPage />)} />
                  </Route>
                </Route>
              </Route>

              {/* ── Fallback ─────────────────────── */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;
