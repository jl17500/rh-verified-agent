import copy

from checks import (FLAG, PASS, WARN, check_certs, check_skills, verify)

FACTS = [{"company": "Acme Corp", "software": "SAP", "adopted_year": 2024}]
REGISTRY = [{"license_type": "CPA", "license_number": "118452",
             "holder_name": "Danielle Okafor", "state": "NY"}]


def job(start, end, current=False, skills=("SAP S/4HANA",), company="Acme Corp"):
    return {"company": company, "title": "Senior Accountant", "start_year": start,
            "end_year": end, "is_current": current, "skills_used": list(skills)}


def person(*jobs, certs=()):
    return {"name": "Test Person", "jobs": list(jobs), "certifications": list(certs)}


def flags(verdicts):
    return [v for v in verdicts if v["status"] == FLAG]


# --- Date check -------------------------------------------------------------

def test_flags_job_that_ended_before_adoption():
    [v] = check_skills(person(job(2019, 2022)), FACTS)
    assert v["status"] == FLAG
    assert "2024" in v["reason"] and "Acme Corp" in v["reason"]
    assert v["source"] == "company_facts: Acme Corp, SAP, 2024"


def test_passes_job_that_started_after_adoption():
    [v] = check_skills(person(job(2025, None, current=True)), FACTS)
    assert v["status"] == PASS


def test_job_spanning_adoption_year_is_not_flagged():
    [v] = check_skills(person(job(2022, 2025)), FACTS)
    assert v["status"] == PASS


def test_job_ending_in_adoption_year_is_not_flagged():
    [v] = check_skills(person(job(2019, 2024)), FACTS)
    assert v["status"] == PASS


def test_current_job_runs_to_reference_year():
    [v] = check_skills(person(job(2019, None, current=True)), FACTS)
    assert v["status"] == PASS


def test_missing_end_year_returns_dates_missing():
    [v] = check_skills(person(job(2019, None, current=False)), FACTS)
    assert v["status"] == WARN
    assert "dates missing" in v["reason"].lower()


def test_skill_without_record_returns_no_record_warning():
    [v] = check_skills(person(job(2019, 2022, skills=["month-end close"])), FACTS)
    assert v["status"] == WARN
    assert "no record to check" in v["reason"].lower()
    assert v["source"] is None


def test_alias_table_is_explicit_not_prefix():
    verdicts = check_skills(person(job(2019, 2022, skills=["SAP", "sap s/4hana", "SAP Concur"])),
                            FACTS)
    assert [v["status"] for v in verdicts] == [FLAG, FLAG, WARN]


def test_company_suffix_is_ignored():
    [v] = check_skills(person(job(2019, 2022, company="ACME Corporation")), FACTS)
    assert v["status"] == FLAG


# --- Registry check ---------------------------------------------------------

def test_registry_flags_unknown_number():
    [v] = check_certs(person(certs=[{"type": "CPA", "number": "127790", "state": "NY"}]), REGISTRY)
    assert v["status"] == FLAG
    assert v["source"] == "cert_registry: no match"


def test_registry_passes_known_number():
    [v] = check_certs(person(certs=[{"type": "CPA", "number": "118-452", "state": "NY"}]), REGISTRY)
    assert v["status"] == PASS
    assert v["source"] == "cert_registry: CPA 118452, NY"


# --- Every verdict carries its source ---------------------------------------

def test_every_verdict_has_source_field(claims):
    for key in "abc":
        for v in verify(claims(key)):
            assert set(v) == {"status", "claim", "reason", "source"}
            if v["status"] in (PASS, FLAG):
                assert v["source"], v


# --- Sample data acceptance --------------------------------------------------

def test_candidate_c_has_exactly_two_flags_and_a_b_have_none(claims):
    assert flags(verify(claims("a"))) == []
    assert flags(verify(claims("b"))) == []
    c_flags = flags(verify(claims("c")))
    assert len(c_flags) == 2
    assert any("SAP" in v["reason"] and "Acme Corp" in v["reason"] for v in c_flags)
    assert any("CPA" in v["reason"] for v in c_flags)


def test_b_edit_ending_before_adoption_is_flagged(claims):
    b = claims("b")
    pinecrest = next(j for j in b["jobs"] if j["company"].startswith("Pinecrest"))
    pinecrest["end_year"] = 2021
    b_flags = flags(verify(b))
    assert len(b_flags) == 1
    assert "Pinecrest" in b_flags[0]["reason"] and "2022" in b_flags[0]["reason"]


# --- Mutation test: verdicts depend on claims, not names --------------------

def test_mutation_inserting_c_lie_into_a_raises_flag(claims):
    a, c = claims("a"), claims("c")
    a["name"] = "Jordan Ellis"
    acme_job = next(j for j in c["jobs"] if j["company"] == "Acme Corp")
    a["jobs"].append(copy.deepcopy(acme_job))
    a_flags = flags(verify(a))
    assert len(a_flags) == 1
    assert "Acme Corp" in a_flags[0]["reason"] and "SAP" in a_flags[0]["reason"]


def test_mutation_removing_both_lies_from_c_clears_flags(claims):
    c = claims("c")
    acme_job = next(j for j in c["jobs"] if j["company"] == "Acme Corp")
    acme_job["end_year"] = 2024
    c["certifications"][0]["number"] = "118452"  # a number that is in the registry
    assert flags(verify(c)) == []
