# Changelog

All notable changes to frekl. are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[Semantic Versioning](https://semver.org/).

## [0.5.0] - 2026-12-01

First tagged release.

### Added

- Monthly budgets with projected (SOLL) vs. actual (IST) amounts per
  category and item, with subtotals, differences, and grand totals
- Excel import — a digital twin of a personal budget sheet, guarded by
  upload size caps, decompression limits, and zip-bomb detection
- Income & balance tracking with a dashboard that summarizes budgets per
  year (earned, consumed, invested, monthly averages)
- Charts: income/expenses/balance over time, category spending with
  year-over-year comparison, expense distribution and category breakdowns
- Investments overview: portfolio growth and per-item history derived
  from the ETF savings-plan entries
- Calculator to model income and expense changes and see the projected
  balance before they happen
- PDF export via a headless LibreOffice converter sidecar, plus XLSX
  export per budget
- JWT authentication with server-side token revocation, password and
  email change with session invalidation, and step-up authentication for
  the email change
- Global search across budgets, categories, and items
- German/English UI, light and dark theme

### Changed

- Docker: the API image no longer carries LibreOffice — PDF conversion
  lives in a dedicated converter sidecar (`converter/`), shrinking the
  API image from 1.29 GB to 355 MB; conversion concurrency is capped and
  saturation answers 503 + Retry-After instead of queueing soffice runs
- Containers, compose projects, and CI images renamed to the `frekl-`
  prefix; dev and prod stacks use separate compose projects so they can
  never share a database volume
- Production rate limiting keeps its counters in Redis so limits hold
  globally across all uvicorn workers (per-worker in-memory fallback in
  development)
- Backend and frontend images run as non-root users; the converter is
  internal-only (no published port)

### Fixed

- CI: LibreOffice-dependent tests now run inside the converter/backend
  images instead of installing packages on the runner, and PDF export is
  exercised against a live converter container
- Label-translations modal crashed on open due to colliding query keys
- Docs-visibility tests depended on the pytest launch directory

[0.5.0]: https://github.com/suleimanelkhoury/frekl/releases/tag/v0.5.0
