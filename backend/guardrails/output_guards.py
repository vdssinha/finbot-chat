import re

# Matches patterns like "Source: doc.pdf, page 3" or "[source: report.pdf p.5]"
_CITATION_RE = re.compile(
    r"(source|document|reference|cited from|from document|see also)"
    r".{0,60}"
    r"(page|pg|p\.|p\s*\d|\bpp\b)",
    re.IGNORECASE,
)

# Fallback: any filename-like reference (.pdf, .md, .docx) in the response
_FILENAME_RE = re.compile(r"\b\w[\w\s\-]*\.(pdf|md|docx)\b", re.IGNORECASE)

# Matches numeric values (figures, percentages, currencies) in the response
_NUMBER_RE = re.compile(r"\b[\$€£₹]?\d[\d,\.]*\s*(%|million|billion|thousand|crore|lakh)?\b")


def _has_citation(response: str) -> bool:
    return bool(_CITATION_RE.search(response) or _FILENAME_RE.search(response))


def _grounding_check(response: str, chunks: list[dict]) -> str | None:
    """
    Flags if the response contains numeric figures not traceable to any retrieved chunk.
    Returns a warning string or None.
    """
    response_numbers = {m.group().strip() for m in _NUMBER_RE.finditer(response)}
    if not response_numbers:
        return None

    chunk_text = " ".join(c.get("text", "") for c in chunks)
    ungrounded = [n for n in response_numbers if n not in chunk_text]

    if len(ungrounded) > len(response_numbers) * 0.5:
        return "Some figures in this response could not be verified against retrieved documents. Please cross-check with source materials."
    return None


def check_output(response: str, chunks: list[dict]) -> dict:
    """
    Run all output guardrails.
    Returns {"flagged": bool, "warnings": list[str]}
    """
    warnings: list[str] = []

    if not _has_citation(response):
        warnings.append(
            "Warning: No source citation detected in this response. "
            "Please verify the information against the original documents."
        )

    grounding_warning = _grounding_check(response, chunks)
    if grounding_warning:
        warnings.append(grounding_warning)

    return {"flagged": bool(warnings), "warnings": warnings}
