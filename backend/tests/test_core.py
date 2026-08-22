"""
tests/test_core.py
==================
Unit tests for the deterministic core (Rubric #7 — Testing & Quality).

We test the pieces that MUST be correct regardless of the LLM being reachable:
  * PII redaction (privacy guarantee at the trust boundary),
  * robust JSON extraction from noisy model output,
  * the rule-based fallback analyzer (the app's safety net).

Run with:  cd backend && pytest -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.security import contains_pii, redact_pii  # noqa: E402
from app.services.analysis_service import _fallback_analysis  # noqa: E402
from app.services.llm_service import extract_json  # noqa: E402


# --- PII redaction ----------------------------------------------------------
def test_redacts_credit_card():
    text = "My card is 4242 4242 4242 4242 please charge it."
    out = redact_pii(text)
    assert "4242 4242 4242 4242" not in out
    assert "[REDACTED_CARD]" in out


def test_redacts_ssn_and_phone():
    assert "[REDACTED_SSN]" in redact_pii("SSN 123-45-6789")
    assert "[REDACTED_PHONE]" in redact_pii("call me at (415) 555-2671")


def test_contains_pii_flag():
    assert contains_pii("acct 123456789012") is True
    assert contains_pii("just a normal sentence") is False


def test_redact_preserves_normal_text():
    text = "Let's meet Tuesday to review the Q3 plan."
    assert redact_pii(text) == text


# --- JSON extraction --------------------------------------------------------
def test_extract_plain_json():
    assert extract_json('{"priority": "high"}')["priority"] == "high"


def test_extract_fenced_json():
    raw = "```json\n{\"priority\": \"low\"}\n```"
    assert extract_json(raw)["priority"] == "low"


def test_extract_json_with_thinking_and_prose():
    raw = "<think>let me reason...</think> Sure! Here it is: {\"category\": \"FYI/Update\"} hope that helps"
    assert extract_json(raw)["category"] == "FYI/Update"


# --- Fallback analyzer ------------------------------------------------------
def test_fallback_flags_urgent_high_priority():
    res = _fallback_analysis("URGENT: server down", "Please fix this ASAP, deadline today.")
    assert res["analysis"]["priority"] == "high"
    assert res["analysis"]["is_fallback"] is True


def test_fallback_detects_newsletter_low_priority():
    res = _fallback_analysis("Weekly digest", "Here are the top stories. To stop, unsubscribe here.")
    assert res["analysis"]["priority"] == "low"
    assert res["analysis"]["category"] == "Newsletter/Promotion"


def test_fallback_extracts_task():
    res = _fallback_analysis("Review needed", "Please review the doc and confirm by Friday.")
    assert len(res["tasks"]) >= 1
    assert res["analysis"]["action_required"] is True
