# SPEC: Robert Half Work Record (MVP for a 30-second demo video)

## 1. Goal
AI now writes nearly every résumé, so résumés no longer separate strong candidates from weak ones. Robert Half's own placement record still can. That record holds client ratings, tenure, contract extensions and rehire requests. The demo compares what a résumé says against that record and shows the ranking flip when the record is taken into account.

It is a one-screen web app, recorded as a 30-second video. The logic is real, deterministic Python on synthetic data. **No LLM calls.**

## 2. What the video shows ("the rank flip")
| Time | On screen |
|---|---|
| 0–5s | The job order. Two candidates whose résumés read almost the same: Jessica Thornton (more polished) and Danielle Okafor (plainer). The opening view, "Ranked by résumé", puts Jessica #1 and Danielle #2. |
| 5–15s | The user turns on the **Work record** toggle. The rows animate into the new order: Danielle #1, Jessica #2. |
| 15–22s | Evidence under each score. **Jessica:** 2 early exits and no rehire requests. Her résumé says "Led month-end close at Brightline Logistics"; the record says "left after 3 of 6 months · rated 2.9/5 · not extended · no rehire request". **Danielle:** rated 4.8/5, 2 extensions, 2 clients asked for her back. |
| 22–30s | The recruiter clicks **Certify** on Danielle, and a "Robert Half Certified" badge appears. The video ends here. |

Marcus Delgado sits below the ranking in a separate, unranked group called **"New to Robert Half"**. He gets no score. He gets only the nearest-3 estimate, labelled "Estimate from similar placements".

## 3. Scope
**In:**
- A Flask server and one plain HTML/CSS/JS page. The page fits on one screen at 1440x900 with no scrolling.
- The work record, claims vs. record, both rankings, the "New to Robert Half" estimate, and Certify.

**Out (do NOT build):**
- License-registry checks and software-adoption-date checks. Background checks already sell these. `cert_registry.csv`, `company_facts.csv` and their checks are removed.
- LLM extraction or any other LLM step.
- Login, a database, PDF parsing, live web lookups.

## 4. Data (synthetic, in `data/`)
- **`job_order.txt`:**
  - Line 1: the role and terms.
  - Line 2: `Must know:` followed by the 6 job-order terms, separated by commas.
- **`resumes/<candidate_id>.txt`:** Jessica's and Danielle's read almost alike.
  - Jessica's is more polished and matches 2 more job-order terms than Danielle's.
  - Jessica's contains the Brightline month-end-close claim.
- **`claims/<candidate_id>.json`:** the hand-written structured résumé.
  - The JSON holds `candidate_id`, `name` and `jobs[]`.
  - Each job has `company`, `title`, `start_year`, `end_year`, `is_current`, `claim` (the résumé's headline statement for that job) and `skills_used`.
- **`placements.csv`:** one row per past placement, with these columns:
  `candidate_id, client, role, years_experience, start_year, contract_months, months_worked, client_rating, extended, rehire_request`.
  - `ended_early` is computed as `months_worked < contract_months` and is not stored.
  - **Jessica:** 2 rows. Both ended early, and neither has a rehire request. One is Brightline Logistics: contract 6, worked 3, rating 2.9, not extended.
  - **Danielle:** 2 rows. Average rating 4.8, 2 extensions, 2 rehire requests, none ended early.
  - **Marcus:** no rows.
  - **Anonymous history rows** (ids `H-…`) feed the nearest-3 estimate.

## 5. Logic (plain Python)
- **`skills.py`:** the explicit skill alias table, carried over from the old `checks.py`.
- **`record.py`:**
  - `work_record(candidate_id)` returns a summary (average rating, placement count, extensions, rehire requests, early exits) plus the evidence rows, or `None` when there are no rows.
  - `claims_vs_record(claims, rows)` labels each résumé job claim:
    - "weaker than claimed" if that candidate's placement at that client was rated below 3.5 **or** ended early
    - "matches record" otherwise
    - "no record" if they had no placement at that client
- **`ranking.py`:**
  - **Pool:** only candidates with a work record are ranked. Candidates without one go into a separate `new_to_rh` list and are never scored or ranked.
  - **`rank_by_resume()`:** the count of job-order terms matched, using the alias table.
  - **`rank_with_record()`:** `score = avg_rating + 0.5·extensions + 0.5·rehire_requests − 1.0·early_exits`. The weights are named constants.
  - **Tie-breaks:** alphabetical by `candidate_id`, for both rankings.
- **`predict.py`:** the nearest-3 estimate for `new_to_rh` candidates.
  - It uses placements in the job order's role with the closest years of experience, ties broken by row order, and averages `months_worked`.
  - 12 months or more is High, 6 to under 12 is Medium, and under 6 is Low.
- **Certify:** allowed only for a candidate with a work record and no "weaker than claimed" claims.

## 6. Endpoints (`app.py`)
- `GET /`: the page.
- `GET /rank?record=0|1` returns `{ranked: [...with reasons], new_to_rh: [...]}`.
- `GET /candidate/<id>` returns the work record, evidence rows and claims vs. record. For a new candidate it returns the estimate instead.
- `POST /certify/<id>` marks the candidate certified (in memory) and returns the badge state. It refuses anyone who isn't eligible.

## 7. Tests (`pytest`, all must pass)
- The résumé ranking puts Jessica first, and the record ranking puts Danielle first.
- **Swap test:** swap Jessica's and Danielle's placement rows while keeping the names, and the record ranking flips. This proves nothing depends on names.
- Marcus is never scored or ranked. He appears in `new_to_rh` with the estimate label.
- The Brightline claim comes back "weaker than claimed", and a strong Danielle claim comes back "matches record".
- Certify refuses Jessica and accepts Danielle.
- The same input gives the same order every time.

## 8. Build order and stop points
1. **Back end:** this spec, the data, `record.py`, the ranking, the endpoints and the tests. Run pytest, then **stop** for review.
2. **The page, after a go-ahead:**
   - A candidate list with the "Work record" toggle on top. The rows animate into the new order.
   - Evidence rows under every score.
   - The "New to Robert Half" group below the ranking.
   - Certify turns into a "Robert Half Certified" badge.
   - The opening view is the résumé ranking.

## 9. Constraints
- Python, `flask`, `pandas`, `pytest`. No LLM SDK.
- Don't change the deploy files: `pyproject.toml`, `.python-version`, `.vercelignore`, `requirements.txt`.
- **Design:** warm light base, custom SVG icons, no emoji, large readable text, realistic names and companies.
- Every score shows its evidence. Footer: "Demo: sample data."
- Commit locally only. Never push.
