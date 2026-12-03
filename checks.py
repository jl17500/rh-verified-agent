"""Verification checks: résumé claims against Robert Half's records. Plain Python, no LLM."""

import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"

# Stands in for "Present" on current jobs. Pinned so results don't change with the calendar.
REFERENCE_YEAR = 2026

PASS, WARN, FLAG = "pass", "warn", "flag"
ICONS = {PASS: "✅", WARN: "⚠️", FLAG: "🚩"}

NO_RECORD = "No record to check"
DATES_MISSING = "Dates missing"

# Explicit alias table: résumé wording (lowercased) -> software name used in company_facts.csv.
# Anything not listed is looked up as written; there is no prefix or fuzzy matching.
SKILL_ALIASES = {
    "sap": "SAP",
    "sap s/4hana": "SAP",
    "s/4hana": "SAP",
    "sap ecc": "SAP",
    "netsuite": "NetSuite",
    "oracle netsuite": "NetSuite",
    "quickbooks": "QuickBooks",
    "quickbooks online": "QuickBooks",
    "quickbooks desktop": "QuickBooks",
    "sage intacct": "Sage Intacct",
    "intacct": "Sage Intacct",
    "oracle ebs": "Oracle EBS",
    "oracle e-business suite": "Oracle EBS",
    "workday": "Workday Financials",
    "workday financials": "Workday Financials",
    "caseware": "CaseWare",
    "caseware working papers": "CaseWare",
}

_COMPANY_SUFFIXES = {"inc", "corp", "corporation", "llc", "llp", "co", "company", "ltd"}


def normalize_company(name: str) -> str:
    words = re.sub(r"[.,]", " ", (name or "").lower()).split()
    while words and words[-1] in _COMPANY_SUFFIXES:
        words.pop()
    return " ".join(words)


def canonical_skill(skill: str) -> str:
    key = " ".join((skill or "").lower().split())
    return SKILL_ALIASES.get(key, (skill or "").strip())


def _norm_license(number) -> str:
    return re.sub(r"[\s\-]", "", str(number or "")).upper()


@lru_cache(maxsize=None)
def _load_csv(path: str, as_str: bool) -> tuple:
    df = pd.read_csv(path, dtype=str if as_str else None)
    return tuple(df.to_dict("records"))


def load_facts(path=DATA_DIR / "company_facts.csv") -> list[dict]:
    return list(_load_csv(str(path), False))


def load_registry(path=DATA_DIR / "cert_registry.csv") -> list[dict]:
    # Read as text so license numbers keep leading zeros.
    return list(_load_csv(str(path), True))


def _verdict(status, claim, reason, source=None) -> dict:
    return {"status": status, "claim": claim, "reason": reason, "source": source}


def _span(job: dict) -> str:
    start = job.get("start_year") or "?"
    if job.get("is_current"):
        return f"{start}–present"
    return f"{start}–{job.get('end_year') or '?'}"


def check_skills(claims: dict, facts: list[dict]) -> list[dict]:
    """Date check: flag a skill only if the job ended before the company adopted that software."""
    index = {(normalize_company(f["company"]), str(f["software"]).lower()): f for f in facts}
    results = []
    for job in claims.get("jobs", []):
        company = job.get("company", "")
        span = _span(job)
        is_current = bool(job.get("is_current"))
        start, end = job.get("start_year"), job.get("end_year")
        dates_missing = start is None or (end is None and not is_current)
        job_end = REFERENCE_YEAR if is_current else end

        for skill in job.get("skills_used", []):
            software = canonical_skill(skill)
            fact = index.get((normalize_company(company), software.lower()))
            source = (
                f"company_facts: {fact['company']}, {fact['software']}, {int(fact['adopted_year'])}"
                if fact else None
            )
            claim = f"{skill} at {company}, {span}"

            if dates_missing:
                results.append(_verdict(WARN, claim, DATES_MISSING, source))
                continue
            if fact is None:
                results.append(_verdict(WARN, claim, NO_RECORD, None))
                continue

            adopted = int(fact["adopted_year"])
            if job_end < adopted:
                reason = (f"Claims {software} at {company} {span}, "
                          f"but {fact['company']} adopted {software} in {adopted}")
                results.append(_verdict(FLAG, claim, reason, source))
            elif adopted <= start:
                reason = f"{software} at {fact['company']}, in use there since {adopted}"
                results.append(_verdict(PASS, claim, reason, source))
            else:
                reason = f"{software} at {fact['company']}, adopted {adopted} during this job"
                results.append(_verdict(PASS, claim, reason, source))
    return results


def check_certs(claims: dict, registry: list[dict]) -> list[dict]:
    """Registry check: license type + number must appear in the registry."""
    index = {(str(r["license_type"]).strip().upper(), _norm_license(r["license_number"])): r
             for r in registry}
    results = []
    for cert in claims.get("certifications", []):
        ctype = (cert.get("type") or "").strip().upper()
        number = cert.get("number")
        state = cert.get("state") or "?"
        claim = f"{ctype} license {number or '(none)'}, {state}"

        if not number:
            results.append(_verdict(WARN, claim, "License number missing", None))
            continue
        rec = index.get((ctype, _norm_license(number)))
        if rec:
            reason = f"{ctype} {rec['license_number']} found in the {rec['state']} registry"
            source = f"cert_registry: {rec['license_type']} {rec['license_number']}, {rec['state']}"
            results.append(_verdict(PASS, claim, reason, source))
        else:
            results.append(_verdict(FLAG, claim, f"{ctype} license {number} not found in registry",
                                    "cert_registry: no match"))
    return results


def verify(claims: dict, facts: list[dict] | None = None,
           registry: list[dict] | None = None) -> list[dict]:
    facts = load_facts() if facts is None else facts
    registry = load_registry() if registry is None else registry
    return check_skills(claims, facts) + check_certs(claims, registry)


def has_flags(verdicts: list[dict]) -> bool:
    return any(v["status"] == FLAG for v in verdicts)
