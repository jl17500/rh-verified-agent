# SPEC: One Skill Away (Robert Half, Group 27)

This replaces the rank-flip spec (kept as SPEC_old_rank_flip.md for reference only).
Where the two disagree, this file wins.

## 1. Goal

A 30-second screen-recorded demo, plus a live site (rh-verified.vercel.app), for this pitch:

Robert Half already matches candidates using past performance. What it can't do is fill an
order when no proven contractor has every skill the client now asks for, and clients
increasingly ask for people who can work alongside AI tools. "One Skill Away" finds proven
contractors who are one skill short of an open order, tests them on that skill with an
AI-generated work sample, sends them to the one course that closes the gap, and certifies them.

"70,000 courses is the problem. Nobody knows which one gets them placed. We pick the one that
fills an open order, and prove it."

Users: a Robert Half recruiter (main screen), and the contractor (the work sample).

## 2. The 30-second video (4 beats)

1. 0-6s. The order: "Contract Senior Accountant, 6 months, NYC hybrid". Must know: SAP,
   month-end close, account reconciliation, intercompany accounting, variance analysis,
   AI-assisted reconciliation (reviewing auto-matched output). Status: "Proven matches: 0 ·
   order at risk".
2. 6-14s. The recruiter turns on "One skill away". Danielle Okafor appears: rated 4.8/5,
   2 extensions, 2 rehire requests, has 5 of 6 skills, missing "AI-assisted reconciliation".
   Evidence line under her: "Of the N contractors rated 4.0+ who moved from manual close to
   SAP automation, M were rated 4.0+ afterwards · trained on sample placements". It counts
   only contractors who met the record bar before the move (avg_rating_before >= 4.0); N and
   M are read from transitions.csv (not set by hand).
3. 14-22s. "Test the gap". An AI-generated work sample appears: an auto-matched
   reconciliation with 4 planted errors, "find what the matching got wrong". Her answer is
   already filled in. Graded result: "3 of 4. Missed the intercompany mismatch, covered in
   week 1 of the course." Recommended: "AI-assisted reconciliation in SAP, 2 weeks".
4. 22-30s. Caption "Two weeks later". Second tick: course complete and retest passed on the
   item she missed. Recruiter clicks
   Certify, and the badge "Robert Half Certified" appears; the order flips to "Filled".
   The badge is the closing frame.

Below the fold (not in the video): Jessica Thornton claims all 6 skills on her résumé but
is not a proven match (rating 3.1, 2 early exits). Marcus Delgado is new to Robert Half and also one
skill away; his card says "Same path: pass a work sample, and it becomes your first record entry."

## 3. Core rules

- **Proven match:** has every must-know skill AND a work record with average rating >= 4.0
  and 0 early exits.
- **One skill away:** missing exactly one must-know skill, the same record bar, and the
  missing skill has a course in courses.csv.
- **New to Robert Half:** no placements. Never scored or ranked. If one skill short (with a
  course), they take the same work sample; a pass (>= 3 of 4) becomes their first record entry,
  returned with the grade (the server stores nothing). Not certifiable until a first Robert
  Half placement.
- **Certify** needs all four: record bar met, work sample score >= 3 of 4, course
  completed, and a retest passed on the item the work sample missed. The server rechecks all
  four on every request (see section 6).
- Skills come from the résumé text (LLM extraction, cached; section 5) mapped through the
  existing alias table in skills.py. Tests use the cached extraction.

## 4. Data (all synthetic; keep the files small and readable)

- data/job_order.json: title, terms, location, rate, must_know list (6 skills above).
- data/resumes/C-1042.txt (Danielle), C-1077.txt (Jessica), C-1103.txt (Marcus).
  Danielle's résumé dates must agree with her placement rows (contract jobs via Robert Half
  marked as such; a current non-Robert Half job fills 2023 to Present). Jessica's claims
  all 6 skills. Marcus has 5 of 6 skills (missing AI-assisted reconciliation) and no Robert Half history.
- data/placements.csv: keep the current schema (candidate_id, client, role,
  years_experience, start_year, contract_months, months_worked, client_rating, extended,
  rehire_request). ended_early stays computed.
- data/transitions.csv (new, 400 rows, generated once by scripts/make_transitions.py with a
  fixed seed and committed; every outcome is drawn from one fixed rule, none set by hand): contractor_id, from_skill, added_skill, avg_rating_before,
  years_experience, had_adjacent_skill, weeks_to_learn, rated_4_plus_after (0/1).
  The adjacent pair used in the demo is "manual close in SAP" -> "SAP automation" (exactly
  14 rows by design; how many met the bar before and were rated 4.0+ afterwards is read from
  the file).
- data/courses.csv: skill, course, weeks, cost_usd, week_topics (week 1 covers
  intercompany matching). One row for AI-assisted reconciliation: 2 weeks.
- data/cache/: saved LLM outputs for the demo (section 5).

## 5. AI pieces

1. **Readiness model (learned).** scripts/train.py fits a logistic regression (scikit-learn,
   dev-only dependency) on transitions.csv and writes model.json (coefficients, feature
   names, training row count). The app loads model.json and scores in plain Python, so
   scikit-learn is never deployed. The page shows a label (Likely / Possible / Unlikely)
   and the evidence count from similar rows, with "trained on sample placements" on the
   same line. Never show an accuracy figure.
2. **LLM: skill extraction.** Résumé text + order -> JSON list of skills with the line that
   supports each. Cached per résumé.
3. **LLM: work sample.** Order + missing skill -> a short task: an auto-matched
   reconciliation table (about 8 lines) with exactly 4 planted errors and an answer key.
   One of the 4 is an intercompany mismatch. Cached.
4. **LLM: grading.** Task + answer key + candidate answer -> JSON {score, found[], missed[],
   each missed item mapped to a course week}. Danielle's pre-written answer must grade 3 of
   4, missing the intercompany mismatch. Cached.

LLM rules:
- Provider: Groq (free tier, no card; over the limit it returns 429, never a bill). Use its
  OpenAI-compatible endpoint https://api.groq.com/openai/v1/chat/completions with JSON mode
  (response_format {"type": "json_object"}). Key in a Vercel environment variable
  (GROQ_API_KEY); model name in LLM_MODEL, default "openai/gpt-oss-120b" (check it is still
  listed at console.groq.com before step 2; any JSON-mode model works). Call it with the
  standard library (urllib), so nothing new is deployed. Treat a 429 like the cap: serve
  the cache and show the paused message.
- Use temperature 0 for grading so the same answer gets the same grade.
- Cached answers are served whenever the input matches the cache. A live call happens only
  when a visitor edits the answer and submits. Cap it: answers up to 1,500 characters,
  3 live grades per IP per hour, 30 per hour in total. Over the cap, or without a key, show
  "Live grading is paused for the demo; showing the saved result."
- Every LLM output is validated against its JSON shape before use; invalid output falls
  back to the cache.
- Tests never call the network (mock the client).

## 6. Endpoints (stateless: the server stores nothing between requests)

- GET /order -> order, proven matches (empty), status.
- GET /one-skill-away -> candidates one skill short (with missing skill, record summary,
  readiness label, evidence line), not_proven (Jessica, with the reason), new_to_rh (Marcus).
- GET /candidate/<id> -> record rows, extracted skills with supporting lines, résumé text.
- GET /worksample/<candidate_id> -> the task for that candidate's missing skill (cached).
- POST /grade/<candidate_id> {answer} -> grading JSON (cache or capped live call).
- POST /certify/<candidate_id> {answer, course_completed: true} -> the server re-grades the
  answer (cache or live), rechecks the record bar, and returns the badge or the reason it
  refused. "Two weeks later" is a demo control on the page that sets course_completed; label
  it "Demo: skip ahead two weeks".
- A page reload always starts from the beginning. Nothing is certified on load.

## 7. Page

- Same visual style as now: warm light base, SVG icons, no emoji, fits 1440x900 with no scroll
  during the 4 beats.
- Top: the order with its 6 must-know chips (one line at 1440) and the status pill.
- Left: "Proven matches: 0", then the "One skill away" toggle (large, labelled), then the list.
  Below: "Not a proven match" (Jessica) and "New to Robert Half" (Marcus).
- Right panel for the selected candidate: record summary, missing skill chip (dashed), evidence
  line, "Test the gap" button -> work sample + answer + graded result -> course card ->
  "Demo: skip ahead two weeks" -> Certify -> badge.
- Under 768px: one column, everything stacks, toggle on its own row. Check at 375x812.
- Footer: "Class project concept · not affiliated with Robert Half · sample data."

## 8. Tests (pytest, one command, all pass, no network)

- The proven-match finder returns 0 for the demo order.
- One-skill-away returns Danielle; Jessica is in not_proven with the reason; Marcus is in
  new_to_rh and is never scored.
- Swap test: swap Danielle's and Jessica's placement rows and the result follows the rows,
  not the names.
- model.json is reproducible from transitions.csv (same seed, same coefficients to 4
  decimals); the demo case is not "Unlikely" and scores above a weak profile; the page shows
  whatever label the model gives.
- Cached work sample has exactly 4 planted errors, one intercompany; the cached grade for
  Danielle's answer is 3 of 4 with intercompany missed and mapped to week 1.
- Invalid LLM JSON falls back to the cache; the rate cap blocks the 4th live call from one
  IP within an hour; the length cap rejects 1,501 characters.
- Certify refuses: no course, score 2 of 4, retest not passed, Jessica, Marcus. Certify accepts Danielle with
  the course done. A fresh GET never shows certified.

## 9. Build order (stop after each step and report pytest output)

1. Data, transitions script, train script, model.json, matching rules, tests for them.
2. LLM layer: client, cache, validation, caps, cached demo outputs, mocked tests. Generate
   the cached outputs once with the Groq key (read from a local .env that is gitignored)
   and commit them; read them before committing.
3. Endpoints and the page; walk the 4 beats by hand at 1440x900 and check 375x812.
4. Deploy check: list what changes for Vercel (env vars, file sizes). Do not deploy.

## 10. Rules

- Reuse existing code where it fits (skills.py, record.py, placements, predict.py's
  nearest-neighbour logic for the evidence count, the Certify flow, the style sheet).
  Delete what the new story doesn't use (keyword ranking, claims-vs-record, rank toggle).
- Don't change pyproject.toml, .python-version, .vercelignore or requirements.txt except
  to add nothing: the deployed app must still need only flask and pandas. scikit-learn
  goes in a dev requirements file used only by scripts/train.py.
- No secrets in the repo. Commit locally if you like; never push.

## 11. Pitch number (for the slide, not the build)

Each 1% more contract orders filled is about $30M a year in revenue, about $12M in gross
margin (Q3 2026 contract revenue of $758.8M x 4, at a 39.3% contract gross margin). Net the
course cost: minus (course cost x extra placements). Only orders that would otherwise go
unfilled count. The size of the lift is our assumption, stated as one.
