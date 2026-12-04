import subprocess
import sys

import pytest

import app as server
from conftest import DANIELLE, JESSICA, MARCUS
from predict import readiness
from skills import DATA_DIR


@pytest.fixture
def client():
    server.app.config["TESTING"] = True
    with server.app.test_client() as c:
        yield c


def test_order_has_no_proven_match_and_is_at_risk(client):
    body = client.get("/order").get_json()
    assert body["proven"] == [] and body["status"] == "Proven matches: 0 · order at risk"
    assert len(body["order"]["must_know"]) == 6


def test_one_skill_away_endpoint(client):
    body = client.get("/one-skill-away").get_json()
    [danielle] = body["one_skill_away"]
    assert danielle["candidate_id"] == DANIELLE
    assert danielle["readiness"] == readiness(danielle["features"])
    assert danielle["readiness_reason"] == ("Rated 4.8, already does manual close in SAP, "
                                            "and the course takes 2 weeks.")
    assert danielle["evidence"]["line"].startswith("In the sample data, ")
    assert [e["candidate_id"] for e in body["not_proven"]] == [JESSICA]
    [marcus] = body["new_to_rh"]
    assert marcus["candidate_id"] == MARCUS and "readiness" not in marcus


def test_candidate_endpoint(client):
    body = client.get(f"/candidate/{DANIELLE}").get_json()
    assert body["work_record"]["summary"]["avg_rating"] == 4.8
    assert all(s["line"] for s in body["skills"]) and body["resume"].startswith("DANIELLE")
    assert client.get("/candidate/C-9999").status_code == 404


def test_worksample_hides_the_answer_key(client):
    body = client.get(f"/worksample/{DANIELLE}").get_json()
    assert len(body["rows"]) == 8 and "answer_key" not in body
    assert client.get(f"/worksample/{JESSICA}").status_code == 404  # nothing missing


def test_grade_marks_three_found_rows_and_one_missed(client):
    body = client.get(f"/grade/{DANIELLE}").get_json()
    assert (body["result"]["score"], body["result"]["out_of"]) == (3, 4)
    marks = {m["line"]: m["status"] for m in body["marks"]}
    assert sorted(marks.values()) == ["found", "found", "found", "missed"]
    [missed] = [m for m in body["marks"] if m["status"] == "missed"]
    assert missed["kind"] == "intercompany mismatch" and missed["week"] == 1
    assert client.get(f"/grade/{MARCUS}").status_code == 404  # replay only: no saved answer


def test_retest_replays_the_pass(client):
    body = client.get(f"/retest/{DANIELLE}").get_json()
    assert body["passed"] is True and len(body["task"]["rows"]) == 4


def test_certify_refuses_without_the_course(client):
    r = client.post(f"/certify/{DANIELLE}", json={"course_completed": False})
    assert r.status_code == 409 and r.get_json()["reason"] == "Course not completed"
    assert client.post(f"/certify/{DANIELLE}").status_code == 409  # no body: no course


def test_certify_refuses_jessica_and_marcus(client):
    jessica = client.post(f"/certify/{JESSICA}", json={"course_completed": True})
    assert jessica.status_code == 409 and "3.1/5" in jessica.get_json()["reason"]
    marcus = client.post(f"/certify/{MARCUS}", json={"course_completed": True})
    assert marcus.status_code == 409 and "first Robert Half placement" in marcus.get_json()["reason"]


def test_certify_refuses_a_failing_score(client, monkeypatch):
    import grading
    real = grading.load_cached

    def two_of_four(name):
        data = real(name)
        if name == f"grade_{DANIELLE}.json":
            data = {**data, "result": {**data["result"], "score": 2}}
        return data
    monkeypatch.setattr(server, "load_cached", two_of_four)
    r = client.post(f"/certify/{DANIELLE}", json={"course_completed": True})
    assert r.status_code == 409 and r.get_json()["reason"].startswith("Work sample scored 2 of 4")


def test_certify_accepts_danielle_with_the_course_done(client):
    r = client.post(f"/certify/{DANIELLE}", json={"course_completed": True})
    assert r.status_code == 200
    assert r.get_json() == {"candidate_id": DANIELLE, "certified": True, "badge": "Robert Half Certified",
                            "reason": "Record, work sample, course and retest all check out",
                            "order_status": "Filled"}


def test_a_fresh_get_never_shows_certified(client):
    client.post(f"/certify/{DANIELLE}", json={"course_completed": True})
    assert client.get(f"/candidate/{DANIELLE}").get_json()["certified"] is False
    assert client.get("/order").get_json()["status"] == "Proven matches: 0 · order at risk"
    page = client.get("/").get_data(as_text=True)
    assert "Robert Half Certified" not in page.split('id="page-data"')[0]


def test_header_says_class_project_and_not_affiliated(client):
    page = client.get("/").get_data(as_text=True)
    header = page.split('<header class="top">')[1].split("</header>")[0]
    assert "Class project" in header and "not affiliated with Robert Half" in header


def test_the_site_never_loads_the_llm_script_or_scikit_learn():
    code = "import sys, app; print([m for m in ('scripts.make_cache', 'sklearn') if m in sys.modules])"
    out = subprocess.run([sys.executable, "-c", code], cwd=DATA_DIR.parent, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "[]"
