"""Checks on LLM output, and the work-sample score. Plain Python, no network.

The LLM only judges: for each answer-key item it says found or not and quotes the answer.
This code decides. A judgement counts only when its quote appears word for word in the
answer AND names that error's line or one of its evidence terms. The score is the count.
"""

import json
import re

from skills import DATA_DIR

CACHE_DIR = DATA_DIR / "cache"
MIN_QUOTE = 8  # characters; stops a one-word "quote" from matching anything


def normalize(text: str) -> str:
    text = (text or "").replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    return " ".join(text.split()).casefold()


def _cells(row: dict) -> str:
    return " ".join(str(v) for v in row.values())


# --- Validation of generated content ---------------------------------------------------------

class InvalidOutput(ValueError):
    pass


def _need(cond: bool, msg: str) -> None:
    if not cond:
        raise InvalidOutput(msg)


def validate_extraction(out: dict, resume: str) -> list[dict]:
    """{"skills": [{"skill", "line"}]}; every line must be on the résumé word for word."""
    _need(isinstance(out, dict) and isinstance(out.get("skills"), list) and out["skills"], "no skills list")
    text = normalize(resume)
    skills = []
    for item in out["skills"]:
        _need(isinstance(item, dict), "skill item is not an object")
        skill, line = str(item.get("skill", "")).strip(), str(item.get("line", "")).strip()
        _need(skill and line, "skill or line missing")
        _need(normalize(line) in text, f"line not on the résumé: {line!r}")
        skills.append({"skill": skill, "line": line})
    return skills


def validate_worksample(ws: dict, n_errors: int, lines: tuple[int, int], weeks: set[int],
                        required_kind: str | None = None) -> dict:
    """A table of auto-matched lines with exactly n_errors planted errors and an answer key."""
    _need(isinstance(ws, dict), "not an object")
    for key in ("title", "instructions", "columns", "rows", "answer_key"):
        _need(key in ws, f"missing {key}")
    rows, key = ws["rows"], ws["answer_key"]
    _need(isinstance(rows, list) and lines[0] <= len(rows) <= lines[1], f"{len(rows)} rows")
    _need(isinstance(ws["columns"], list) and ws["columns"], "no columns")
    numbers = [r.get("line") for r in rows]
    _need(numbers == list(range(1, len(rows) + 1)), f"rows must be numbered 1..n, got {numbers}")
    for r in rows:
        _need(set(ws["columns"]) <= set(r), f"row {r.get('line')} misses a column")
    _need(isinstance(key, list) and len(key) == n_errors, f"{len(key)} errors, need {n_errors}")
    _need(len({k.get("id") for k in key}) == n_errors, "error ids repeat")
    _need(len({k.get("line") for k in key}) == n_errors, "two errors on one line")
    by_line = {r["line"]: r for r in rows}
    for k in key:
        _need(k.get("line") in by_line, f"error {k.get('id')} points at no row")
        _need(str(k.get("kind", "")).strip() and str(k.get("description", "")).strip(), "kind/description missing")
        _need(k.get("week") in weeks, f"error {k.get('id')} week {k.get('week')}")
        terms = k.get("evidence_terms")
        _need(isinstance(terms, list) and terms, f"error {k.get('id')} has no evidence terms")
        row_text = normalize(_cells(by_line[k["line"]]))
        for t in terms:
            _need(normalize(str(t)) in row_text, f"evidence term {t!r} not on line {k['line']}")
    _need(len({normalize(k["kind"]) for k in key}) == n_errors, "two errors share a kind")
    if required_kind:
        hits = [k for k in key if required_kind in normalize(k["kind"])]
        _need(len(hits) == 1, f"need exactly one {required_kind} error, got {len(hits)}")
    _check_currency(ws)
    return ws


def _amount(text) -> str:
    return re.sub(r"[^0-9.\-]", "", str(text))


def _check_currency(ws: dict) -> None:
    """The intercompany error must be visible: equal-looking amounts in different currencies.
    Every other row keeps one currency on both sides, so the mismatch points at one row only."""
    _need({"gl_currency", "matched_currency"} <= set(ws["columns"]), "currency columns missing")
    ic_lines = {k["line"] for k in ws["answer_key"] if "intercompany" in normalize(k["kind"])}
    for r in ws["rows"]:
        differs = normalize(r["gl_currency"]) != normalize(r["matched_currency"])
        if r["line"] in ic_lines:
            _need(differs, f"intercompany row {r['line']} has one currency on both sides")
            _need(_amount(r["gl_amount"]) == _amount(r["matched_amount"]),
                  f"intercompany row {r['line']} amounts differ; the mismatch must be the currency")
        else:
            _need(not differs, f"row {r['line']} changes currency but is not the intercompany error")


def validate_judgements(out: dict, key: list[dict]) -> list[dict]:
    """{"items": [{"id", "found", "quote"}]}, one per answer-key item."""
    _need(isinstance(out, dict) and isinstance(out.get("items"), list), "no items list")
    items = {str(i.get("id")): i for i in out["items"] if isinstance(i, dict)}
    _need(set(items) == {k["id"] for k in key}, f"ids {sorted(items)} do not match the key")
    judged = []
    for k in key:
        i = items[k["id"]]
        _need(isinstance(i.get("found"), bool), f"{k['id']} found is not true/false")
        judged.append({"id": k["id"], "found": i["found"], "quote": str(i.get("quote") or "").strip()})
    return judged


# --- Scoring ---------------------------------------------------------------------------------

def quote_holds(quote: str, answer: str, key_item: dict) -> bool:
    q = normalize(quote)
    if len(q) < MIN_QUOTE or q not in normalize(answer):
        return False
    terms = [f"line {key_item['line']}", *map(str, key_item["evidence_terms"])]
    return any(normalize(t) in q for t in terms)


def score(judgements: list[dict], key: list[dict], answer: str) -> dict:
    by_id = {k["id"]: k for k in key}
    found, missed = [], []
    for j in judgements:
        k = by_id[j["id"]]
        item = {"id": k["id"], "line": k["line"], "kind": k["kind"], "week": k["week"]}
        if j["found"] and quote_holds(j["quote"], answer, k):
            found.append({**item, "quote": j["quote"]})
        else:
            missed.append({**item, "description": k["description"],
                           "unverified": bool(j["found"])})  # LLM said found, quote didn't hold
    n = len(key)
    text = f"{len(found)} of {n}."
    if missed:
        text += " Missed " + "; ".join(f"the {m['kind']}, covered in week {m['week']} of the course"
                                       for m in missed) + "."
    return {"score": len(found), "out_of": n, "found": found, "missed": missed, "summary": text}


# --- Cache (read-only at runtime) ------------------------------------------------------------

def load_cached(name: str) -> dict:
    return json.loads((CACHE_DIR / name).read_text(encoding="utf-8"))


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
