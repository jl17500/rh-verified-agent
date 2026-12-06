"""Shared constants and the explicit skill alias table. Plain Python, no LLM."""

from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

# Stands in for "Present" on current jobs. Pinned so results don't change with the calendar.
REFERENCE_YEAR = 2026
AS_OF = "2026-12-01"  # the demo's "now" for dated data; never the system clock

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
    "bank reconciliation": "account reconciliation",
    "ai-assisted reconciliation": "AI-assisted reconciliation",
    "reviewing auto-matched reconciliations": "AI-assisted reconciliation",
    "microsoft excel": "Excel",
    "three-way match": "3-way match",
    "3-way matching": "3-way match",
    "foreign currency translation": "FX translation",
    "consolidations": "consolidation",
    "cash forecast": "cash forecasting",
    "accounts payable (ap)": "accounts payable",
    # Deliberately NOT an alias: "sap automation". It is the transitions.csv name for the
    # skill gained (see GAPS), so a résumé that mentions it does not close the gap by itself.
}

# Missing must-know skill -> how it shows up in transitions.csv.
# A candidate has the adjacent skill when they have every skill in "requires".
GAPS = {
    "AI-assisted reconciliation": {
        "from_skill": "manual close in SAP",
        "added_skill": "SAP automation",
        "from_label": "manual close",
        "requires": ["SAP", "month-end close"],
    },
    # The other jobs' AI skills. transitions.csv has no rows for them (evidence() does not
    # depend on the skill); "requires" is what makes had_adjacent_skill 1.
    "AI bank-feed matching": {
        "from_skill": "bank reconciliation in NetSuite",
        "from_label": "bank reconciliation",
        "requires": ["NetSuite", "bank reconciliation"],
    },
    "AI-assisted intercompany matching": {
        "from_skill": "intercompany matching in SAP",
        "from_label": "intercompany matching",
        "requires": ["SAP", "intercompany accounting"],
    },
    "AI cash application review": {
        "from_skill": "cash application in Kyriba",
        "from_label": "cash application",
        "requires": ["Kyriba", "cash application"],
    },
    "AI invoice capture review": {
        "from_skill": "invoice entry in Coupa",
        "from_label": "invoice entry",
        "requires": ["Coupa", "accounts payable"],
    },
}


def canonical_skill(skill: str) -> str:
    key = " ".join((skill or "").lower().split())
    return SKILL_ALIASES.get(key, (skill or "").strip())

