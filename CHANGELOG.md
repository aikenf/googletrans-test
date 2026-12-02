# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-02

### Changed
- **Consolidated Hourly CSV Telemetry (`data/history.csv` + `data/latest_run.json`):** Migrated from the 30 MB pretty-printed `data/history.json` (which duplicated full per-test stack traces on every run) to a compact append-only hourly CSV (~54 KB for 1,245 hours, >99.8% reduction) retaining at most one worst-run summary row per `(date, hour)`. Detailed per-test results are stored only for the latest run in `data/latest_run.json`.
- **Streamlined Shared-Client Async Test Suite (`tests/test_googletrans.py`):** Replaced the duplicate 20-test `pytest` + `unittest` subprocess runners with a single 5-check in-process async suite that reuses one `Translator` / `httpx.AsyncClient`, runs checks concurrently via `asyncio.gather()`, and fails fast immediately on HTTP 429 or timeout.
- **Orphan `data` Branch Storage:** Moved telemetry data (`history.csv`, `latest_run.json`, and 4 dark/light SVG heatmaps) out of `main` onto a single-commit orphan `data` branch updated via CI. Updated `README.md` to reference SVGs directly from the `data` branch and updated both GitHub Actions workflows to pull telemetry from `data`.
- **Lighter CI & Dependencies:** Removed unnecessary `pip install --upgrade pip` and dropped `pytest`/`pytest-asyncio` from runtime `requirements.txt` (moved to optional `[dev]` extras in `pyproject.toml`). Dropped the 2 duplicate default SVG files (`heatmap.svg`, `hourly_heatmap.svg`).

## [1.0.5] - 2026-10-10

### Added
- **Light Theme & Interactive UI Theme Switch:** Introduced a polished light theme alongside the default dark theme in the web test dashboard (`public/index.html` via `generate_report.py`).
- **Header Theme Toggle Button:** Added a header toggle button featuring SVG sun/moon icons and current mode indicator to switch smoothly between Dark and Light modes.
- **Theme Persistence & Auto Detection:** Implemented `localStorage` theme preference caching and an inline anti-flicker script in the document `<head>` that automatically honors system `prefers-color-scheme` settings while persisting manual user choices across sessions.
- **Dedicated Dark and Light SVG Heatmaps:** Generated distinct dark- and light-mode SVG files (`data/heatmap_dark.svg`, `data/heatmap_light.svg`, `data/hourly_heatmap_dark.svg`, `data/hourly_heatmap_light.svg`) with theme-tailored palettes, completely avoiding CSS/media query collisions and ensuring SVG heatmaps seamlessly switch between dark and light modes when toggling themes.
- **GitHub README Picture Adaptation:** Updated `README.md` to use GitHub `<picture>` tags with `(prefers-color-scheme)` media queries for both daily and hourly heatmaps.

## [1.0.4] - 2026-10-10

### Added
- **Hourly Test Execution Heatmap:** Added `generate_hourly_svg_heatmap()` and `generate_hourly_heatmap_data()` in `generate_heatmap.py` to generate a 53-column (past 53 days) by 24-row (hours 00:00–23:00) execution matrix (`data/hourly_heatmap.svg`) in the exact visual style and color scheme of the yearly heatmap.
- **Interactive Hourly Cell Selection:** Updated the test report dashboard (`public/index.html` via `generate_report.py`) so clicking on any cell in the hourly heatmap dynamically selects the test run executed during that specific date and hour.
- **Dual Heatmap Dashboard Display:** Embedded the hourly heatmap container directly below the yearly heatmap in the web dashboard and updated `README.md` with both visualizations.

### Changed
- **Hourly Scheduled Test Execution in CI:** Updated `.github/workflows/run-tests.yml` cron schedule from daily (`13 3 * * *`) to hourly (`13 * * * *`) to continuously detect temporal variations and peak demand hours where HTTP 429 rate limits occur.
- **Multi-Heatmap Artifact Persistence:** Updated `.github/workflows/run-tests.yml` to track, commit, and deploy `data/hourly_heatmap.svg` alongside `data/heatmap.svg`.
- **Fast Dashboard Generation (`--skip-tests`):** Updated `generate_report.py --skip-tests` to generate both `data/heatmap.svg` and `data/hourly_heatmap.svg`.

## [1.0.3] - 2026-10-10

### Fixed
- **CI Rebase with Unstaged Artifacts (Exit Code 128):** Fixed failure in `.github/workflows/run-tests.yml` where unstaged or modified files generated during the build run (such as `public/index.html`) blocked `git pull --rebase`. Added automatic stashing (`git stash --include-untracked` before rebase, followed by `git stash pop`) to guarantee clean rebases.
- **Upgraded GitHub Actions to Latest Versions:** Replaced deprecated Node.js actions with their latest releases across both `.github/workflows/run-tests.yml` and `.github/workflows/deploy-pages.yml`:
  - `actions/checkout@v7` (upgraded from `v4`)
  - `actions/setup-python@v7` (upgraded from `v5`)
  - `actions/configure-pages@v6` (upgraded from `v5`)
  - `actions/upload-pages-artifact@v5` (upgraded from `v3`)
  - `actions/deploy-pages@v5` (upgraded from `v4`)

## [1.0.2] - 2026-10-10

### Changed
- **Decoupled CI/CD Workflows:** Separated automated test execution from push deployment to prevent slow builds and timeouts on pushes to `main`:
  - `.github/workflows/deploy-pages.yml`: Runs on `push` to `main`/`master` and quickly builds and publishes GitHub Pages using committed historical data via `python generate_report.py --skip-tests` without executing network test suites.
  - `.github/workflows/run-tests.yml`: Dedicated workflow for executing test suites, appending new results to `data/history.json`, updating `data/heatmap.svg`, and triggering deployments via daily schedule (`03:13 UTC`) or manual `workflow_dispatch`.
- **Fast Dashboard Generation Option:** Added `--skip-tests` CLI option to `generate_report.py` to allow rendering `public/index.html` and `data/heatmap.svg` directly from existing history data in milliseconds.

## [1.0.1] - 2026-10-10

### Fixed
- **Pytest Report Metadata Retention:** Pre-assigned `tested` and `expected` user properties prior to executing async requests so test details and expectations are preserved in the HTML report and `data/history.json` even when network or rate-limit errors occur.
- **Accurate Unittest Execution Timers:** Replaced hardcoded execution duration constants in `CustomResult` with high-resolution `time.perf_counter()` timers.
- **Cross-Language Fallback & Rate-Limit Detection:** Enhanced silent as-is fallback detection in both `test_pytest_suite.py` and `test_unittest_suite.py` to compare source and destination languages accurately across all pairings.
- **CI Push Reliability:** Updated `.github/workflows/deploy-pages.yml` with `git pull --rebase origin ${{ github.ref_name }}` before pushing to protect against concurrent push conflicts.

### Changed
- **Appending History File Format:** Converted `data/history.json` to a growing JSON list of execution records instead of overwriting history on each test run.
- **Trigger Type Classification:** Added explicit `trigger` attribute ("scheduled" vs "manually triggered") to history run records.
- **Heatmap Multi-Run Selection Logic:** Updated `generate_heatmap.py` to process list-based history records and select the worst result (highest failure count / lowest pass count) for dates with multiple test executions.
- **Documentation Alignment:** Updated directory tree in `README.md` to document `data/`, `public/`, and `generate_heatmap.py`.
- **Restored Historical Runs:** Restored historical contribution test execution records in `data/history.json`.

## [1.0.0] - 2026-10-07

### Added
- **Initial 1.0 Release:** Production-ready release of test suites and test dashboard for `googletrans` 4.0.2.
- **Test Suites:** Created comprehensive test cases for `googletrans` 4.0.2 covering:
  - Simple single-word and sentence translations.
  - Specific target/source language selections and language auto-detection (`detect`).
  - Batch string translations.
  - Complex scenarios including special characters, HTML tags, punctuation, long texts, and invalid language code handling.
- **Independent Test Frameworks:** Supported both `pytest` (`tests/test_pytest_suite.py`) and standard library `unittest` (`tests/test_unittest_suite.py`).
- **Custom HTML Test Report Generator:** Added `generate_report.py` to aggregate results from both `pytest` and `unittest` into an interactive `public/index.html` report with collapsible test run details and status badges ("passed", "failed", "Error 429 - rate limit").
- **GitHub Pages CI/CD Workflow:** Added `.github/workflows/deploy-pages.yml` utilizing modern GitHub Actions (`actions/upload-pages-artifact@v3` and `actions/deploy-pages@v4`) avoiding Node 20 deprecation warnings.
- **Documentation:** Added `AGENTS.md`, updated `README.md` with historical background/fixes, and created `pyproject.toml`, `requirements.txt`, and `pytest.ini`.

### Historical Issues & Fix Tracking
- **Async API Migration:** In `googletrans` v3.x, `Translator.translate` was synchronous. In v4.0.0rc1/v4.0.2, methods became async (`httpx` backend). Fixed by adding `async/await` and `pytest-asyncio` support.
- **AttributeError 'coroutine' object has no attribute 'text':** Occurred when calling `t.translate(...)` without `await` in v4.0.2. Documented and tested in both test runners.
- **Rate Limit (HTTP 429) & Token Generation Errors:** Historical issues with Google's web API blocking frequent requests without API keys. Added explicit status classification in report generator.
