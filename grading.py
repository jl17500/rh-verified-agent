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
                        required_kind: str | None = None, kinds: dict[str, int] | None = None) -> dict:
    """A table of auto-matched lines with exactly n_errors planted errors and an answer key.
    kinds, when given: the exact error kinds the task must plant, each with its course week."""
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
    if kinds:
        got = {normalize(k["kind"]): k["week"] for k in key}
        _need(got == {normalize(k): w for k, w in kinds.items()}, f"kinds/weeks {got} are not {kinds}")
        _check_party(ws)
        _check_distinct_terms(ws)
        _check_refs(ws)
    _check_currency(ws)
    return ws


PARTY_KINDS = ("vendor", "customer", "counterparty")


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", normalize(text)))


def _check_party(ws: dict) -> None:
    """A wrong party must show: the party error's matched_to names a party (a word from the
    table's descriptions) that its own description does not. Every other matched_to names only
    its own description's party, so no other row looks like a party error."""
    names = set().union(*(_words(r["description"]) for r in ws["rows"]))
    party = {k["line"] for k in ws["answer_key"] if any(p in normalize(k["kind"]) for p in PARTY_KINDS)}
    for r in ws["rows"]:
        tags = _words(str(r["matched_to"])) & names
        own = _words(r["description"])
        if r["line"] in party:
            _need(tags - own, f"party error row {r['line']}: {r['matched_to']!r} names no other party")
        else:
            _need(tags <= own, f"row {r['line']}: {r['matched_to']!r} names a party its description does not")


def _check_refs(ws: dict) -> None:
    """A matched_to repeats only on the duplicate error's pair, so no other row reads as one."""
    pair = set()
    for k in ws["answer_key"]:
        if "duplicate" in normalize(k["kind"]):
            pair = {r["line"] for r in accepted_rows(k, ws["rows"])}
            _need(len(pair) == 2, f"the duplicate must be a pair of rows, got lines {sorted(pair)}")
    seen = {}
    for r in ws["rows"]:
        seen.setdefault(normalize(str(r["matched_to"])), []).append(r["line"])
    for ref, lines in seen.items():
        _need(len(lines) == 1 or set(lines) == pair, f"{ref!r} is matched on lines {lines}")


def _check_distinct_terms(ws: dict) -> None:
    """Each evidence term is on its error's row only (a duplicate: its pair), so a quote about one
    error cannot be credited to another."""
    for k in ws["answer_key"]:
        ok = {r["line"] for r in accepted_rows(k, ws["rows"])}
        for t in k["evidence_terms"]:
            other = [r["line"] for r in ws["rows"]
                     if r["line"] not in ok and normalize(str(t)) in normalize(_cells(r))]
            _need(not other, f"evidence term {t!r} of {k['id']} is also on line(s) {other}")


def _amount(text) -> str:
    return re.sub(r"[^0-9.\-]", "", str(text))


def _is_currency_kind(kind: str) -> bool:
    """The errors that show as a currency mismatch: the intercompany mismatch (AI-assisted
    reconciliation) and the currency mismatch of the other skills."""
    k = normalize(kind)
    return "intercompany" in k or "currency" in k


def _check_currency(ws: dict) -> None:
    """A currency error must be visible: equal-looking amounts in different currencies.
    Every other row keeps one currency on both sides, so the mismatch points at one row only."""
    _need({"gl_currency", "matched_currency"} <= set(ws["columns"]), "currency columns missing")
    ic_lines = {k["line"] for k in ws["answer_key"] if _is_currency_kind(k["kind"])}
    for r in ws["rows"]:
        differs = normalize(r["gl_currency"]) != normalize(r["matched_currency"])
        if r["line"] in ic_lines:
            _need(differs, f"currency error row {r['line']} has one currency on both sides")
            _need(_amount(r["gl_amount"]) == _amount(r["matched_amount"]),
                  f"currency error row {r['line']} amounts differ; the mismatch must be the currency")
        else:
            _need(not differs, f"row {r['line']} changes currency but is not the currency error")


def _ic_row(task: dict) -> dict:
    [k] = [k for k in task["answer_key"] if "intercompany" in normalize(k["kind"])]
    return next(r for r in task["rows"] if r["line"] == k["line"])


def _entities(text: str) -> set[str]:
    return set(re.findall(r"halvorsen [a-z]{2}\b", normalize(text)))


def validate_retest_differs(retest: dict, worksample: dict) -> dict:
    """The retest is a new intercompany case, not the work sample's row again: other entities,
    another amount and another currency pair."""
    new, old = _ic_row(retest), _ic_row(worksample)
    new_ent, old_ent = _entities(new["description"]), _entities(old["description"])
    _need(len(new_ent) == 2, f"retest intercompany row must name two entities: {new['description']!r}")
    _need(new_ent != old_ent, f"retest uses the same entities as the work sample: {sorted(new_ent)}")
    _need(_amount(new["gl_amount"]) != _amount(old["gl_amount"]), "retest reuses the work sample amount")
    pair = lambda r: {normalize(r["gl_currency"]), normalize(r["matched_currency"])}  # noqa: E731
    _need(pair(new) != pair(old), f"retest reuses the currency pair {sorted(pair(old))}")
    return retest


def _kind_row(task: dict, kind: str) -> dict:
    [k] = [k for k in task["answer_key"] if normalize(k["kind"]) == normalize(kind)]
    return next(r for r in task["rows"] if r["line"] == k["line"])


def validate_retest_new_case(retest: dict, worksample: dict, kind: str) -> dict:
    """For the other skills: the retest's one error is the kind that was missed, on a new row
    (another description and amount; for a currency error, another currency pair)."""
    _need([normalize(k["kind"]) for k in retest["answer_key"]] == [normalize(kind)],
          f"retest must test {kind!r}")
    new, old = _kind_row(retest, kind), _kind_row(worksample, kind)
    _need(normalize(new["description"]) != normalize(old["description"]), "retest reuses the row's description")
    _need(_amount(new["gl_amount"]) != _amount(old["gl_amount"]), "retest reuses the work sample amount")
    if _is_currency_kind(kind):
        pair = lambda r: {normalize(r["gl_currency"]), normalize(r["matched_currency"])}  # noqa: E731
        _need(pair(new) != pair(old), f"retest reuses the currency pair {sorted(pair(old))}")
    return retest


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

def accepted_rows(key_item: dict, rows: list[dict] | None) -> list[dict]:
    """The rows an answer may name for this error. A duplicate match has two sides: every row
    sharing the keyed row's matched_to counts. Any other error has only its own row."""
    rows = rows or []
    keyed = next((r for r in rows if r.get("line") == key_item["line"]), None)
    if keyed is None or "duplicate" not in normalize(key_item["kind"]):
        return [keyed] if keyed else []
    ref = normalize(str(keyed.get("matched_to", "")))
    return [r for r in rows if normalize(str(r.get("matched_to", ""))) == ref]


def quote_line(quote: str, answer: str, key_item: dict, rows: list[dict] | None = None) -> int | None:
    """The table line this quote proves, or None. The quote must appear in the answer word for
    word and name an accepted line ("line 6") or an evidence term (the key's, or the gl_entry
    of the other side of a duplicate)."""
    q = normalize(quote)
    if len(q) < MIN_QUOTE or q not in normalize(answer):
        return None
    sides = [r for r in accepted_rows(key_item, rows) if r["line"] != key_item["line"]]
    for r in sides:  # the other side of a duplicate, named by line or by its own GL entry
        if re.search(rf"\bline {r['line']}\b", q) or normalize(str(r.get("gl_entry", ""))) in q:
            if not re.search(rf"\bline {key_item['line']}\b", q):
                return r["line"]
    terms = [f"line {key_item['line']}", *map(str, key_item["evidence_terms"])]
    if any(normalize(t) in q for t in terms):
        return key_item["line"]
    return None


def quote_holds(quote: str, answer: str, key_item: dict, rows: list[dict] | None = None) -> bool:
    return quote_line(quote, answer, key_item, rows) is not None


def score(judgements: list[dict], key: list[dict], answer: str, rows: list[dict] | None = None) -> dict:
    """rows: the task's table, so a duplicate can be found from either side."""
    by_id = {k["id"]: k for k in key}
    found, missed = [], []
    for j in judgements:
        k = by_id[j["id"]]
        item = {"id": k["id"], "line": k["line"], "kind": k["kind"], "week": k["week"]}
        line = quote_line(j["quote"], answer, k, rows) if j["found"] else None
        if line is not None:
            found.append({**item, "line": line, "quote": j["quote"]})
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


FIRST_SKILL = "AI-assisted reconciliation"  # its tasks keep their original names: worksample.json, retest.json


def task_file(kind: str, skill: str) -> str:
    """The cached task for one missing skill: kind is "worksample" or "retest"."""
    return f"{kind}.json" if skill == FIRST_SKILL else f"{kind}_{slug(skill)}.json"
