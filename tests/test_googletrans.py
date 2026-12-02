#!/usr/bin/env python3
"""
Streamlined, fast asynchronous test suite for googletrans (v4.0.2).

Key optimizations over the legacy 20-test dual runner:
- Single shared Translator / httpx.AsyncClient (reuses TCP/TLS connections).
- Runs a fast canary check first and fails fast on HTTP 429 / rate limits
  so bad hours terminate in ~1-2 seconds instead of timing out across 20 tests.
- Runs remaining network checks concurrently via asyncio.gather().
- Works both directly in-process (no pytest required in CI) and via `pytest`.
"""

import asyncio
import time
from typing import Any

import httpx
from googletrans import Translator


class RateLimitError(RuntimeError):
    """Raised when Google Translate returns HTTP 429 or an unchanged as-is fallback."""


def _is_rate_limit_error(exc: BaseException) -> bool:
    if isinstance(exc, RateLimitError):
        return True
    msg = str(exc).lower()
    return (
        "429" in msg
        or "too many requests" in msg
        or "rate limit" in msg
        or "as-is" in msg
    )


def _format_error(exc: BaseException, max_len: int = 400) -> str:
    msg = f"{type(exc).__name__}: {exc}".strip()
    if len(msg) > max_len:
        return msg[: max_len - 3] + "..."
    return msg


async def _translate_checked(
    translator: Translator,
    text: str,
    src: str = "auto",
    dest: str = "en",
    expect_change: bool = True,
):
    try:
        if src == "auto":
            result = await translator.translate(text, dest=dest)
        else:
            result = await translator.translate(text, src=src, dest=dest)
    except Exception as exc:
        if _is_rate_limit_error(exc):
            raise RateLimitError(f"HTTP 429 Rate Limit encountered: {exc}") from exc
        raise

    returned_text = result.text if hasattr(result, "text") else str(result)
    detected_src = getattr(result, "src", src)
    different_langs = expect_change or (
        dest.lower() != "auto" and str(detected_src).lower() != dest.lower()
    )
    if different_langs and returned_text.strip() == text.strip():
        raise RateLimitError(
            f"Translation returned text as-is ('{returned_text}'). HTTP 429 / rate limit suspected."
        )
    return returned_text, result


async def _check_basic_translation(translator: Translator) -> dict[str, str]:
    tested = "Translate '안녕하세요.' -> en (auto-detect)"
    expected = "Non-empty English translation"
    returned_text, result = await _translate_checked(translator, "안녕하세요.", dest="en")
    assert returned_text and len(returned_text) > 0, "Empty translation returned"
    return {
        "tested": tested,
        "expected": expected,
        "returned": f"'{returned_text}' (src={result.src}, dest={result.dest})",
    }


async def _check_language_pair(translator: Translator) -> dict[str, str]:
    src_text = "The quick brown fox jumps over the lazy dog."
    tested = f"Translate '{src_text}' (src='en', dest='de')"
    expected = "German translation distinct from source"
    returned_text, result = await _translate_checked(
        translator, src_text, src="en", dest="de"
    )
    assert result.dest == "de", f"Expected dest='de', got '{result.dest}'"
    assert returned_text.strip() != src_text.strip(), "Returned unchanged text"
    low = returned_text.lower()
    assert any(w in low for w in ("fuchs", "schnelle", "springt", "hund")), (
        f"Unexpected German output: '{returned_text}'"
    )
    return {
        "tested": tested,
        "expected": expected,
        "returned": f"'{returned_text}'",
    }


async def _check_language_detection(translator: Translator) -> dict[str, str]:
    sample = "This is a test sentence in English."
    tested = f"Detect language for '{sample}'"
    expected = "lang='en'"
    try:
        detection = await translator.detect(sample)
    except Exception as exc:
        if _is_rate_limit_error(exc):
            raise RateLimitError(f"HTTP 429 Rate Limit encountered: {exc}") from exc
        raise
    lang = detection.lang if hasattr(detection, "lang") else str(detection)
    assert lang == "en", f"Expected 'en', got '{lang}'"
    conf = getattr(detection, "confidence", "N/A")
    return {
        "tested": tested,
        "expected": expected,
        "returned": f"lang='{lang}', confidence={conf}",
    }


async def _check_batch_and_formatting(translator: Translator) -> dict[str, str]:
    texts = ["Hello <b>world</b>! 1234", "Good morning"]
    tested = f"Batch translate {texts} -> es"
    expected = "2 Spanish translations preserving '1234' and not returned as-is"
    try:
        results = await translator.translate(texts, dest="es")
    except Exception as exc:
        if _is_rate_limit_error(exc):
            raise RateLimitError(f"HTTP 429 Rate Limit encountered: {exc}") from exc
        raise

    assert isinstance(results, list) and len(results) == 2, f"Expected 2 results, got {results}"
    returned_list = [r.text for r in results]
    for orig, trans in zip(texts, returned_list):
        if orig.strip() == trans.strip():
            raise RateLimitError(
                f"Batch item '{orig}' returned as-is. HTTP 429 / rate limit suspected."
            )
    assert all(r.dest == "es" for r in results), "Not all batch items have dest='es'"
    assert "1234" in returned_list[0], f"Missing '1234' in '{returned_list[0]}'"
    return {
        "tested": tested,
        "expected": expected,
        "returned": str(returned_list),
    }


async def _check_invalid_language_code(translator: Translator) -> dict[str, str]:
    tested = "Translate 'Hello' with invalid dest='invalid_lang_12345'"
    expected = "Raises ValueError"
    try:
        await translator.translate("Hello", dest="invalid_lang_12345")
    except ValueError as exc:
        return {
            "tested": tested,
            "expected": expected,
            "returned": f"ValueError: {exc}",
        }
    raise AssertionError("Expected ValueError for invalid language code, but none was raised")


CHECKS = [
    (
        "test_basic_translation",
        _check_basic_translation,
        True,
        "Translate '안녕하세요.' -> en (auto-detect)",
        "Non-empty English translation",
    ),
    (
        "test_language_pair_en_to_de",
        _check_language_pair,
        True,
        "Translate 'The quick brown fox jumps over the lazy dog.' (src='en', dest='de')",
        "German translation distinct from source",
    ),
    (
        "test_language_detection",
        _check_language_detection,
        True,
        "Detect language for 'This is a test sentence in English.'",
        "lang='en'",
    ),
    (
        "test_batch_and_formatting",
        _check_batch_and_formatting,
        True,
        "Batch translate ['Hello <b>world</b>! 1234', 'Good morning'] -> es",
        "2 Spanish translations preserving '1234' and not returned as-is",
    ),
    (
        "test_invalid_language_code",
        _check_invalid_language_code,
        False,
        "Translate 'Hello' with invalid dest='invalid_lang_12345'",
        "Raises ValueError",
    ),
]


async def _run_one(
    name: str,
    fn,
    translator: Translator,
    default_tested: str = "",
    default_expected: str = "",
) -> dict[str, Any]:
    start = time.perf_counter()
    try:
        meta = await fn(translator)
        elapsed = time.perf_counter() - start
        return {
            "suite": "async",
            "name": name,
            "status": "passed",
            "duration": f"{elapsed:.3f}s",
            "tested": meta.get("tested", default_tested or "N/A"),
            "expected": meta.get("expected", default_expected or "N/A"),
            "returned": meta.get("returned", "N/A"),
            "details": "Test completed successfully.",
        }
    except Exception as exc:
        elapsed = time.perf_counter() - start
        status = "Error 429 - rate limit" if _is_rate_limit_error(exc) else "failed"
        return {
            "suite": "async",
            "name": name,
            "status": status,
            "duration": f"{elapsed:.3f}s",
            "tested": default_tested or name,
            "expected": default_expected or "Pass without error",
            "returned": "N/A",
            "details": _format_error(exc),
        }


async def run_all_checks(timeout_seconds: float = 8.0) -> list[dict[str, Any]]:
    """
    Execute the streamlined suite using a single shared Translator client.
    Runs the canary check first; if it hits a rate limit (HTTP 429 / as-is)
    or network timeout, short-circuits remaining network checks immediately
    to save time and avoid aggravating IP throttling.
    """
    timeout = httpx.Timeout(timeout_seconds)
    translator = Translator(timeout=timeout)
    try:
        # 1. Run canary check first (also warms up HTTP/2 / TLS connection)
        canary_name, canary_fn, _, canary_tested, canary_expected = CHECKS[0]
        canary_result = await _run_one(
            canary_name, canary_fn, translator, canary_tested, canary_expected
        )
        results = [canary_result]

        rate_limited = canary_result["status"] == "Error 429 - rate limit"
        timed_out = (
            canary_result["status"] != "passed"
            and "timeout" in canary_result.get("details", "").lower()
        )
        short_circuit = rate_limited or timed_out

        # 2. Fail fast on HTTP 429 / timeout for remaining network checks; otherwise run concurrently
        remaining_network = [c for c in CHECKS[1:] if c[2]]
        remaining_local = [c for c in CHECKS[1:] if not c[2]]

        if short_circuit:
            fail_status = "Error 429 - rate limit" if rate_limited else "failed"
            reason = (
                "Short-circuited immediately after canary hit HTTP 429 / rate limit."
                if rate_limited
                else "Short-circuited immediately after canary timed out."
            )
            for name, _, _, tested_desc, expected_desc in remaining_network:
                results.append(
                    {
                        "suite": "async",
                        "name": name,
                        "status": fail_status,
                        "duration": "0.000s",
                        "tested": tested_desc,
                        "expected": expected_desc,
                        "returned": "N/A",
                        "details": reason,
                    }
                )
            for name, fn, _, tested_desc, expected_desc in remaining_local:
                results.append(
                    await _run_one(name, fn, translator, tested_desc, expected_desc)
                )
        else:
            concurrent_tasks = [
                _run_one(name, fn, translator, tested_desc, expected_desc)
                for name, fn, _, tested_desc, expected_desc in (
                    remaining_network + remaining_local
                )
            ]
            results.extend(await asyncio.gather(*concurrent_tasks))

        return results
    finally:
        if hasattr(translator, "client") and translator.client:
            await translator.client.aclose()


def run_suite(timeout_seconds: float = 8.0) -> list[dict[str, Any]]:
    """Synchronous entrypoint for generate_report.py."""
    return asyncio.run(run_all_checks(timeout_seconds=timeout_seconds))


# --- Optional pytest wrappers (for local `pytest` usage) ---
try:
    import pytest
    import pytest_asyncio

    @pytest_asyncio.fixture(scope="module")
    async def shared_translator():
        translator = Translator(timeout=httpx.Timeout(10.0))
        try:
            yield translator
        finally:
            if hasattr(translator, "client") and translator.client:
                await translator.client.aclose()

    @pytest.mark.asyncio
    async def test_basic_translation(shared_translator):
        await _check_basic_translation(shared_translator)

    @pytest.mark.asyncio
    async def test_language_pair_en_to_de(shared_translator):
        await _check_language_pair(shared_translator)

    @pytest.mark.asyncio
    async def test_language_detection(shared_translator):
        await _check_language_detection(shared_translator)

    @pytest.mark.asyncio
    async def test_batch_and_formatting(shared_translator):
        await _check_batch_and_formatting(shared_translator)

    @pytest.mark.asyncio
    async def test_invalid_language_code(shared_translator):
        await _check_invalid_language_code(shared_translator)
except ImportError:
    pass


if __name__ == "__main__":
    import json

    t0 = time.perf_counter()
    res = run_suite()
    total_s = time.perf_counter() - t0
    passed = sum(1 for r in res if r["status"] == "passed")
    print(f"Completed {len(res)} checks in {total_s:.2f}s ({passed}/{len(res)} passed)")
    print(json.dumps(res, indent=2, ensure_ascii=False))
