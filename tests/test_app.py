from conftest import DANIELLE, JESSICA, MARCUS


def test_rank_endpoint_flips_with_the_record_toggle(client):
    by_resume = client.get("/rank?record=0").get_json()
    by_record = client.get("/rank?record=1").get_json()
    assert [e["candidate_id"] for e in by_resume["ranked"]] == [JESSICA, DANIELLE]
    assert [e["candidate_id"] for e in by_record["ranked"]] == [DANIELLE, JESSICA]
    for result in (by_resume, by_record):
        assert all(e["reasons"] for e in result["ranked"])
        assert [c["candidate_id"] for c in result["new_to_rh"]] == [MARCUS]


def test_candidate_endpoint(client):
    jessica = client.get(f"/candidate/{JESSICA}").get_json()
    assert jessica["work_record"]["summary"]["early_exits"] == 2
    assert any(c["status"] == "weaker than claimed" for c in jessica["claims_vs_record"])
    assert jessica["estimate"] is None and jessica["certifiable"] is False

    marcus = client.get(f"/candidate/{MARCUS}").get_json()
    assert marcus["work_record"] is None and marcus["claims_vs_record"] == []
    assert marcus["estimate"]["label"] == "Estimate from similar placements"

    assert client.get("/candidate/C-9999").status_code == 404


def test_certify_refuses_jessica_and_accepts_danielle(client):
    refused = client.post(f"/certify/{JESSICA}")
    assert refused.status_code == 409 and refused.get_json()["certified"] is False

    accepted = client.post(f"/certify/{DANIELLE}")
    assert accepted.status_code == 200
    assert accepted.get_json() == {"candidate_id": DANIELLE, "certified": True,
                                   "badge": "Robert Half Certified",
                                   "reason": "Work record supports the résumé"}
    assert client.get(f"/candidate/{DANIELLE}").get_json()["certified"] is True


def test_certify_refuses_candidates_new_to_robert_half(client):
    assert client.post(f"/certify/{MARCUS}").status_code == 409
