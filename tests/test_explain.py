"""The explanation layer: résumé cards, the analysis counts, the averages, and the header tag.
Every number the page shows here is recounted straight from the data files."""
import csv
import json
import re

import pytest

import app as server
from conftest import DANIELLE, JESSICA, MARCUS
from matching import find, load_candidates, load_order, resume_card
from predict import load_model
from skills import DATA_DIR

IDS = [DANIELLE, JESSICA, MARCUS]


@pytest.fixture
def client():
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c


def _rows(name):
    with (DATA_DIR / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _page_data(client, job="O-001"):
    """One job's part of the page data (the page now carries all five jobs)."""
    page = client.get("/").get_data(as_text=True)
    m = re.search(r'<script id="page-data" type="application/json">(.*?)</script>', page, re.S)
    return json.loads(m.group(1))["jobs"][job]


def _resume_text(candidate_id):
    return (DATA_DIR / "resumes" / f"{candidate_id}.txt").read_text(encoding="utf-8")


# --- Résumé cards ---------------------------------------------------------------------------

@pytest.mark.parametrize("candidate_id", IDS)
def test_resume_card_summary_is_the_summary_paragraph(candidate_id):
    text = _resume_text(candidate_id).replace("\r\n", "\n")
    paragraph = text.split("SUMMARY\n", 1)[1].split("\n\n", 1)[0]
    [cand] = [c for c in load_candidates() if c["candidate_id"] == candidate_id]
    card = resume_card(cand, load_order()["must_know"])
    assert card["summary"] == " ".join(line.strip() for line in paragraph.splitlines())


@pytest.mark.parametrize("candidate_id", IDS)
def test_resume_card_highlights_are_the_first_two_bullets(candidate_id):
    bullets = [line.strip()[2:] for line in _resume_text(candidate_id).splitlines() if line.strip().startswith("- ")]
    [cand] = [c for c in load_candidates() if c["candidate_id"] == candidate_id]
    assert resume_card(cand, load_order()["must_know"])["highlights"] == bullets[:2]


@pytest.mark.parametrize("candidate_id", IDS)
def test_resume_card_skills_are_must_know_skills_in_order(candidate_id):
    must = load_order()["must_know"]
    [cand] = [c for c in load_candidates() if c["candidate_id"] == candidate_id]
    card = resume_card(cand, must)
    assert card["of"] == len(must)
    assert card["skills"] == [s for s in must if s in card["skills"]]
    assert len(card["jobs"]) == len(cand["jobs"])
    for job in card["jobs"]:
        assert job["title"] in _resume_text(candidate_id) and job["company"] in _resume_text(candidate_id)


def test_page_carries_one_resume_per_applicant(client):
    data = _page_data(client)
    assert [r["candidate_id"] for r in data["resumes"]] == load_order()["applicants"]


# --- The analysis counts ----------------------------------------------------------------------

def test_scan_counts_come_from_the_data_files(client):
    scan = _page_data(client)["scan"]
    # Requirement change: O-001's applicants are now four (Rachel added); other résumés belong to other jobs.
    assert scan["contractors"] == len(load_order()["applicants"]) == 4
    assert scan["placement_records"] == len(_rows("placements.csv"))
    assert scan["skill_moves"] == len(_rows("transitions.csv")) == load_model()["training_rows"]


# --- The averages shown beside her two scores -------------------------------------------------

def test_readiness_average_is_recounted_from_transitions_csv():
    [danielle] = find()["one_skill_away"]
    ev = danielle["evidence"]
    min_rating = ev["like_her"]["min_rating"]
    rows = [r for r in _rows("transitions.csv")
            if int(r["had_adjacent_skill"]) == ev["like_her"]["had_adjacent_skill"]
            and float(r["avg_rating_before"]) >= min_rating]
    assert (ev["rated_4_plus"], ev["total"]) == (sum(int(r["rated_4_plus_after"]) for r in rows), len(rows))
    assert (ev["rated_4_plus"], ev["total"]) == (27, 43)


def test_completion_average_is_recounted_from_placement_history_csv():
    [danielle] = find()["one_skill_away"]
    ce = danielle["completion_evidence"]
    assert ce["min_rating"] == round(danielle["summary"]["avg_rating"] - 0.3, 1)
    rows = [r for r in _rows("placement_history.csv")
            if int(r["contract_months"]) == ce["contract_months"] and float(r["avg_rating_before"]) >= ce["min_rating"]]
    assert (ce["finished"], ce["total"]) == (sum(int(r["finished"]) for r in rows), len(rows))
    assert (ce["finished"], ce["total"]) == (43, 48)


def test_endpoint_carries_both_averages(client):
    [danielle] = client.get("/one-skill-away").get_json()["one_skill_away"]
    assert danielle["evidence"]["total"] == 43 and danielle["completion_evidence"]["total"] == 48


# --- Wording ----------------------------------------------------------------------------------

# Requirement change: the header carries no class-project tag (the user asked for no meta text).
def test_header_has_no_class_project_tag(client):
    page = client.get("/").get_data(as_text=True)
    assert "Class project" not in page and "not affiliated" not in page


def test_no_verified_wording_on_the_page():
    root = DATA_DIR.parent
    for rel in ("templates/index.html", "public/static/app.js"):
        assert "verified" not in (root / rel).read_text(encoding="utf-8").lower(), rel


# --- The comparison list and the Looks tabs -----------------------------------------------------

def test_past_contracts_count_is_the_six_month_rows_the_completion_model_learned_from(client):
    scan = _page_data(client)["scan"]
    six = [r for r in _rows("placement_history.csv") if int(r["contract_months"]) == 6]
    assert scan["past_contracts"] == len(six)


@pytest.mark.parametrize("candidate_id", [DANIELLE, JESSICA])
def test_looks_back_rows_agree_with_the_list_numbers(client, candidate_id):
    """The Finished and Rating numbers in the list and the rows in Looks back come from the same placements."""
    rows = client.get(f"/candidate/{candidate_id}").get_json()["work_record"]["rows"]
    csv_rows = [r for r in _rows("placements.csv") if r["candidate_id"] == candidate_id]
    assert len(rows) == len(csv_rows)
    entry = next(e for g in ("one_skill_away", "not_proven") for e in _page_data(client)[g] if e["candidate_id"] == candidate_id)
    s = entry["summary"]
    assert s["placements"] == len(rows)
    assert s["placements"] - s["early_exits"] == sum(not r["ended_early"] for r in rows)
    assert s["avg_rating"] == round(sum(r["client_rating"] for r in rows) / len(rows), 1)


def test_marcus_has_no_rating_or_completion_in_the_list(client):
    [marcus] = _page_data(client)["new_to_rh"]
    assert "summary" not in marcus and "completion" not in marcus
