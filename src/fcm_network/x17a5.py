"""Amounts from the statement of financial condition in a broker-dealer's X-17A-5 report.

Only three lines are read: total assets, liabilities subordinated to the
claims of general creditors, and total equity. Amounts are returned in the
report's own unit; every quantity used downstream is a ratio of two amounts
from the same statement, so the unit cancels.
"""

from __future__ import annotations

import re

NUM = r"\$?\s*\(?\s*(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*\)?"

LABELS = {
    "total_assets": [r"total\s*assets"],
    "subordinated": [
        r"liabilities\s*subordinated\s*to\s*(?:the\s*)?claims\s*of\s*general\s*creditors",
        r"subordinated\s*(?:borrowings|liabilities|loans?|debt|notes?)(?:\s*from\s*[a-z ]{3,40}?)?(?:\s*payable)?",
    ],
    "total_equity": [
        r"total\s*(?:member|stockholder|shareholder|partner|owner)(?:'s|s'|s)?\s*(?:equity|capital)",
        r"total\s*(?:equity|capital)(?!\s*and)",
    ],
}


def _to_float(tok: str) -> float:
    return float(tok.replace(",", ""))


def find_amount(text: str, patterns: list[str], window: int = 160) -> float | None:
    """First amount within ``window`` characters after the first matching label."""
    t = re.sub(r"\s+", " ", text.lower().replace("’", "'"))
    for pat in patterns:
        for m in re.finditer(pat, t):
            tail = t[m.end() : m.end() + window]
            # skip note references such as "(Note 5)" and years
            tail = re.sub(r"\(?note[s]?\s*\d+[a-z]?\)?", " ", tail)
            for n in re.finditer(NUM, tail):
                tok = n.group(1)
                v = _to_float(tok)
                if "," not in tok and (1900 <= v <= 2100 or v < 10):
                    continue
                return v
    return None


def statement_part(text: str) -> str:
    """Text from the first 'statement of financial condition' heading that is followed by 'total assets'."""
    low = text.lower()
    for m in re.finditer(r"statements?\s*of\s*financial\s*condition", low):
        if re.search(r"total\s*assets", low[m.end() : m.end() + 8000]):
            return text[m.start() :]
    return text


def extract(text: str) -> dict:
    part = statement_part(text)
    out = {k: find_amount(part, v) for k, v in LABELS.items()}
    out["has_subordinated_line"] = bool(re.search(r"subordinat", part.lower()))
    return out
