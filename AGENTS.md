# AGENTS.md

Welcome! This repository contains a streamlined test suite, custom test report generator, and CI/CD automation for validating the Python `googletrans` library (version 4.0.2) - Version 1.1.0.

## Instructions for AI Agents & Developers

### Overview
`googletrans` is a free and unlimited Python library that implements the Google Translate API. Starting with version 4.0.0+, `googletrans` uses `httpx` internally and methods such as `Translator.translate` and `Translator.detect` are **asynchronous coroutines**.

### Code Conventions & Guidelines
- **Asynchronous Execution:** Always call `Translator` methods within an async context (`await translator.translate(...)`) and reuse a single `Translator` / `httpx.AsyncClient` instance per test run to minimize connection overhead.
- **Streamlined Test Runner:** Tests live in `tests/test_googletrans.py`. It exposes `run_suite()` for direct in-process execution (no `pytest` needed in CI) alongside optional `pytest` wrappers for local runs.
- **Fail-Fast Error Handling:** Google Translate endpoints can return HTTP 429 (Too Many Requests) or silently return source text unchanged (as-is fallback). A canary check runs first and immediately short-circuits remaining network checks on HTTP 429 or timeout.

### Commands to Run Tests & Verification
- **Run Streamlined Suite Directly:**
  ```bash
  python tests/test_googletrans.py
  ```
- **Run via Pytest (Optional, requires dev extras):**
  ```bash
  pytest tests/test_googletrans.py
  ```
- **Run Tests & Generate Report:**
  ```bash
  python generate_report.py
  ```
  Executes the streamlined async suite in-process, updates consolidated hourly history in `data/history.csv`, writes latest run details to `data/latest_run.json`, regenerates dark/light SVGs in `data/`, and builds `public/index.html`.
- **Render Dashboard from Existing History (Fast, stdlib only, no tests run):**
  ```bash
  python generate_report.py --skip-tests
  ```

### History Tracking, Orphan `data` Branch & Heatmap Rules
- Telemetry files (`data/history.csv`, `data/latest_run.json`, `data/*.svg`) are ignored on `main` and stored on a **single-commit orphan `data` branch** updated by CI.
- `data/history.csv` stores **at most one consolidated summary row per `(date, hour)`** (`timestamp,total,passed,failed,rate_limit,trigger`), keeping the worst result (highest failure count / lowest pass count) when multiple runs occur in the same hour.
- `data/latest_run.json` retains detailed per-test logs for only the most recent run.
- **Daily Heatmap (`data/heatmap_dark.svg`, `data/heatmap_light.svg`):** Selects the worst result per date across all hourly entries for that day.
- **Hourly Heatmap (`data/hourly_heatmap_dark.svg`, `data/hourly_heatmap_light.svg`):** Visualizes the past 53 days across 24 hourly rows (00:00 to 23:00).

### Verification Checklist
Before committing any changes:
1. Ensure `tests/test_googletrans.py` and `generate_report.py` have no syntax errors.
2. Run `python generate_report.py --skip-tests` (and `python generate_report.py` when `googletrans` is installed) to confirm `public/index.html` and the 4 SVG heatmaps build cleanly.
3. Ensure `data/` and `public/` are not committed to `main`.
4. Check that no sensitive tokens or environment variables are leaked.
