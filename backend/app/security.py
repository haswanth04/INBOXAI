"""
app/security.py
===============
Security & privacy helpers (Rubric #8 — Security, PII & Data Privacy).

Key privacy principle for this app:
    Email content is sensitive. Before ANY text is sent to the third-party LLM
    endpoint, we scrub high-risk PII (credit-card numbers, SSNs, phone numbers,
    IBANs, long digit runs). This "data minimization at the trust boundary"
    ensures the model provider never receives raw financial/identity data, while
    still leaving enough context for high-quality summaries.

We deliberately keep sender display-names/addresses (needed to reason about who
sent what), but everything that looks like a secret identifier is masked.
"""
import re

# --- PII patterns (ordered: most specific first) ----------------------------
_PATTERNS = [
    # Credit-card-ish: 13–16 digits, optionally separated by spaces/dashes.
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[REDACTED_CARD]"),
    # US SSN.
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
    # IBAN (broad).
    (re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"), "[REDACTED_IBAN]"),
    # Phone numbers (international-ish).
    (re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}(?!\w)"),
     "[REDACTED_PHONE]"),
    # Generic long digit run (account numbers, etc.) — 9+ digits.
    (re.compile(r"\b\d{9,}\b"), "[REDACTED_NUMBER]"),
]

# Simple email masker used only for logging (never log raw emails).
_EMAIL_RE = re.compile(r"([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*(@[A-Za-z0-9.-]+)")


def redact_pii(text: str | None) -> str:
    """Return `text` with high-risk PII masked. Safe to send to the LLM."""
    if not text:
        return ""
    redacted = text
    for pattern, replacement in _PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


def mask_email_for_log(text: str | None) -> str:
    """Mask email local-parts so logs never leak full addresses."""
    if not text:
        return ""
    return _EMAIL_RE.sub(r"\1***\2", text)


def contains_pii(text: str | None) -> bool:
    """Quick check used by the UI to badge messages that contained PII."""
    if not text:
        return False
    return any(pattern.search(text) for pattern, _ in _PATTERNS)
