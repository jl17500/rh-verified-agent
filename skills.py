"""Shared constants and the explicit skill alias table. Plain Python, no LLM."""

import re
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

# Stands in for "Present" on current jobs. Pinned so results don't change with the calendar.
REFERENCE_YEAR = 2026

# Explicit alias table: résumé wording (lowercased) -> canonical term.
# Anything not listed is compared as written; there is no prefix or fuzzy matching.
SKILL_ALIASES = {
    # software
    "sap": "SAP",
    "sap s/4hana": "SAP",
    "s/4hana": "SAP",
    "sap ecc": "SAP",
    "netsuite": "NetSuite",
    "oracle netsuite": "NetSuite",
    "quickbooks": "QuickBooks",
    "quickbooks online": "QuickBooks",
    "sage intacct": "Sage Intacct",
    "oracle ebs": "Oracle EBS",
    "oracle e-business suite": "Oracle EBS",
    "caseware": "CaseWare",
    # accounting work
    "month-end close": "month-end close",
    "month end close": "month-end close",
    "account reconciliation": "account reconciliation",
    "balance sheet reconciliation": "account reconciliation",
    "intercompany accounting": "intercompany accounting",
    "intercompany reconciliation": "intercompany accounting",
    "asc 842": "ASC 842",
    "lease accounting": "ASC 842",
    "variance analysis": "variance analysis",
    "flux analysis": "variance analysis",
}

_COMPANY_SUFFIXES = {"inc", "corp", "corporation", "llc", "llp", "co", "company", "ltd"}


def canonical_skill(skill: str) -> str:
    key = " ".join((skill or "").lower().split())
    return SKILL_ALIASES.get(key, (skill or "").strip())


def normalize_company(name: str) -> str:
    words = re.sub(r"[.,]", " ", (name or "").lower()).split()
    while words and words[-1] in _COMPANY_SUFFIXES:
        words.pop()
    return " ".join(words)
