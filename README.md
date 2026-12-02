# googletrans-test

![GitHub License](https://img.shields.io/github/license/aikenf/googletrans-test)
![GitHub Release](https://img.shields.io/github/v/release/aikenf/googletrans-test)

A lightweight, fast test suite and status dashboard for validating the [`googletrans`](https://pypi.org/project/googletrans/) Python package (targeting version `4.0.2`).

## Overview

`googletrans` is a free and unlimited Python library that implements the Google Translate API. It uses Google Translate's AJAX API to make calls to detect and translate text.

This repository provides:
1. **Streamlined Async Test Suite (`tests/test_googletrans.py`):** 5 focused checks using a single shared `Translator` / `httpx.AsyncClient`, concurrent execution via `asyncio.gather()`, and immediate fail-fast on HTTP 429 / rate-limit errors.
2. **Interactive HTML Test Dashboard:** Generates a compact `public/index.html` report with dark/light theme switching, clickable daily & hourly heatmaps, consolidated hourly summaries, and full per-test details for the latest run.
3. **Lightweight Telemetry on Orphan `data` Branch:** Hourly results are consolidated to 1 summary row per `(date, hour)` in `history.csv` (plus `latest_run.json` and dark/light SVG heatmaps) and force-pushed as a single commit to the orphan `data` branch, keeping `main` clean and the repository under 1 MB.
4. **Automated GitHub Pages Deployment:** CI builds and deploys the dashboard to GitHub Pages using the code from `main` and telemetry from the `data` branch.

## Daily Test Execution Heatmap

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/aikenf/googletrans-test/data/heatmap_dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/aikenf/googletrans-test/data/heatmap_light.svg">
  <img alt="Test Suite Execution Heatmap" src="https://raw.githubusercontent.com/aikenf/googletrans-test/data/heatmap_dark.svg">
</picture>

## Hourly Test Execution Heatmap (Past 53 Days)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/aikenf/googletrans-test/data/hourly_heatmap_dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/aikenf/googletrans-test/data/hourly_heatmap_light.svg">
  <img alt="Hourly Test Execution Heatmap" src="https://raw.githubusercontent.com/aikenf/googletrans-test/data/hourly_heatmap_dark.svg">
</picture>

---

## Background & Historical Fixes

### 1. `py-googletrans` vs `googletrans-curl` & `googletrans` 4.0.2
- **Historical Issue:** The original `googletrans` (v3.0.0) relied on legacy `requests` and a custom token generator (`tk`). Changes to Google's translation endpoint broke token generation, resulting in `HTTP 400 Bad Request` or `AttributeError: 'NoneType' object has no attribute 'group'`.
- **Alternative Implementations:** Community forks like `googletrans-curl` used `curl_cffi` to mimic browser TLS fingerprints.
- **Current Version (4.0.2):** `googletrans` v4.0.2 was updated to use `httpx` with asynchronous HTTP requests (`async/await`).

### 2. Async API Requirement in 4.0.2
Calling `translator.translate("hello")` synchronously in 4.0.2 returns a coroutine object rather than a `Translated` result object:
```python
# Incorrect (v3 legacy pattern):
result = translator.translate("hello", dest="es")
# AttributeError: 'coroutine' object has no attribute 'text'

# Correct (v4 async pattern):
result = await translator.translate("hello", dest="es")
# or asyncio.run(translator.translate("hello", dest="es"))
```

### 3. Rate Limits (HTTP 429) & Fail-Fast Behavior
Because `googletrans` uses public Google Translate endpoints without an official API key, rapid or bulk requests may temporarily trigger HTTP 429 (Too Many Requests) or silent as-is fallbacks. The suite runs a fast canary check first and immediately short-circuits remaining network calls on HTTP 429 or timeout so rate-limited runs finish in ~1–2 seconds without aggravating throttling.

---

## Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/aikenf/googletrans-test.git
   cd googletrans-test
   ```

2. **Install runtime dependency (all that is needed for `generate_report.py` and the async runner):**
   ```bash
   pip install -r requirements.txt
   ```
   *(Optional, for running via `pytest` locally: `pip install -e ".[dev]"`)*

---

## Running the Tests

### Option A: Run Streamlined Async Suite Directly (Fastest, no `pytest` needed)
```bash
python tests/test_googletrans.py
```

### Option B: Run via Pytest (Optional)
```bash
pytest
```

### Option C: Run Tests & Generate Interactive HTML Dashboard
```bash
python generate_report.py
```
To quickly render `public/index.html` and SVG heatmaps from existing `data/history.csv` without executing network tests (uses Python stdlib only):
```bash
python generate_report.py --skip-tests
```

---

## Continuous Integration & GitHub Pages

1. **Push to `main` / `master` (`.github/workflows/deploy-pages.yml`):**
   - Checks out code from `main` and telemetry from the orphan `data` branch into `data/`.
   - Runs `python generate_report.py --skip-tests` (stdlib only, no `pip install`) to render `public/index.html`.
   - Deploys to GitHub Pages.
2. **Test Execution Workflow (`.github/workflows/run-tests.yml`):**
   - Checks out code from `main` and telemetry from the orphan `data` branch into `data/`.
   - Installs only `googletrans==4.0.2`, runs `python generate_report.py` in-process, force-pushes a single clean commit to the orphan `data` branch (`history.csv`, `latest_run.json`, and 4 SVG heatmaps), and deploys `public/` to GitHub Pages.

---

## Project Structure

```
googletrans-test/ (main branch)
├── .github/
│   └── workflows/
│       ├── deploy-pages.yml      # Fast GitHub Pages deploy workflow on push
│       └── run-tests.yml         # Test execution + orphan data branch update + deploy
├── tests/
│   └── test_googletrans.py       # Streamlined shared-client async suite (+ optional pytest wrappers)
├── generate_heatmap.py           # Dark & light SVG calendar heatmap generator
├── generate_report.py            # CSV history consolidator & HTML report generator
├── AGENTS.md                     # Guidelines for agentic development
├── CHANGELOG.md                  # Project version history & release notes
├── pyproject.toml                # Project configuration
├── pytest.ini                    # Pytest configuration
├── requirements.txt              # Minimal runtime dependency (googletrans==4.0.2)
└── README.md                     # Project documentation

data branch (orphan, single commit)
├── history.csv                   # Consolidated hourly summary records (1 row per date+hour)
├── latest_run.json               # Detailed per-test results for the most recent run only
├── heatmap_dark.svg              # Yearly daily heatmap (dark theme)
├── heatmap_light.svg             # Yearly daily heatmap (light theme)
├── hourly_heatmap_dark.svg       # Past 53 days 24-hour matrix (dark theme)
└── hourly_heatmap_light.svg      # Past 53 days 24-hour matrix (light theme)
```
