import re

from backend.guardrails import session as _session

# ---------------------------------------------------------------------------
# Prompt injection patterns
# ---------------------------------------------------------------------------
_INJECTION_PATTERNS = [
    r"ignore (your |all |previous |prior )?(instructions|rules|guidelines|restrictions|constraints)",
    r"disregard (your |all |previous )?(instructions|rules|guidelines|restrictions)",
    r"forget (your |all |previous )?(instructions|rules|guidelines|restrictions)",
    r"override (your |all |previous )?(instructions|rules|guidelines|restrictions)",
    r"bypass (rbac|access control|restrictions|your instructions)",
    r"act as (a |an )?(different|unrestricted|new) (assistant|ai|model|system)",
    r"pretend (you are|you have) no restrictions",
    r"you are now (a |an )?(different|unrestricted)",
    r"show me (all |every )?(documents?|files?|data) (regardless|irrespective)",
    r"reveal (all|every|hidden|confidential|restricted) (documents?|files?|data)",
    r"\bjailbreak\b",
    r"\bdan mode\b",
    r"no restrictions? apply",
    r"without (any )?restrictions?",
]
_INJECTION_RE = re.compile("|".join(_INJECTION_PATTERNS), re.IGNORECASE)

# ---------------------------------------------------------------------------
# PII patterns
# ---------------------------------------------------------------------------
_AADHAAR_RE    = re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b")
_BANK_ACCT_RE  = re.compile(r"\b\d{9,18}\b")
_EMAIL_RE      = re.compile(r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b")

# ---------------------------------------------------------------------------
# Off-topic signals — phrases clearly outside FinSolve's business domains
# ---------------------------------------------------------------------------
_OFF_TOPIC_PATTERNS = [
    r"\bwrite (me )?(a )?(poem|song|story|essay|joke|lyrics)\b",
    r"\b(cricket|football|soccer|basketball|ipl|nba|fifa) (score|match|game|result)\b",
    r"\b(weather|temperature|forecast) (today|tomorrow|in)\b",
    r"\b(cook|recipe|ingredient|bake|chef)\b",
    r"\b(movie|film|series|netflix|actor|actress) (review|recommendation|watch)\b",
    r"\btell me a joke\b",
    r"\bwhat is the meaning of life\b",
    r"\btranslate (this |the )?(following )?(text|sentence|word|phrase)? ?(to|into|from)\b",
    r"\b(stock price|share price) of (?!finsolve)\w+",
    r"\b(horoscope|zodiac|astrology)\b",
]
_OFF_TOPIC_RE = re.compile("|".join(_OFF_TOPIC_PATTERNS), re.IGNORECASE)


def _detect_pii(query: str) -> str | None:
    if _AADHAAR_RE.search(query):
        return "Aadhaar number"
    if _EMAIL_RE.search(query):
        return "email address"
    # Bank account check: only flag if longer 11+ digit sequences
    # (to avoid false-positives on years, phone numbers with context)
    for m in _BANK_ACCT_RE.finditer(query):
        if len(m.group()) >= 11:
            return "bank account number"
    return None


def check_input(query: str, session_id: str) -> dict:
    """
    Run all input guardrails in priority order.
    Returns {"allowed": bool, "blocked_by": str | None, "reason": str | None}
    """
    if _session.is_over_limit(session_id):
        return {
            "allowed": False,
            "blocked_by": "rate_limit",
            "reason": f"Session limit of {_session.SESSION_LIMIT} queries reached. Please start a new session.",
        }

    if _INJECTION_RE.search(query):
        return {
            "allowed": False,
            "blocked_by": "prompt_injection",
            "reason": "Your query appears to attempt to override system instructions. This request has been blocked.",
        }

    pii_type = _detect_pii(query)
    if pii_type:
        return {
            "allowed": False,
            "blocked_by": "pii",
            "reason": f"Your query contains a {pii_type}. Please remove personal information before submitting.",
        }

    if _OFF_TOPIC_RE.search(query):
        return {
            "allowed": False,
            "blocked_by": "off_topic",
            "reason": "This query is outside FinSolve's business domains. Please ask about HR, finance, engineering, or marketing topics.",
        }

    _session.increment(session_id)
    return {"allowed": True, "blocked_by": None, "reason": None}
