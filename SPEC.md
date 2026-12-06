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

1. 0-6s. A thin app bar runs across the top of every screen: the product name "TalentNext" with
   a small step mark, the breadcrumb ("Open jobs", then "/ O-001" inside the job) and, at the
   right, "Class project · not affiliated with Robert Half". The page opens on "Open jobs"
   (sentence case, like every label on the page; in the data and code these are open orders):
   the title, its pill and, at the right of the same row, a search box ("Search by title, city
   or skill"); then one table of the 20 rows in open_orders.csv in file order, with column
   headers (ID, Title, Location, Opened, Skills needed, Proven matches). The pill reads "19 of 20 have
   no proven match". Proven matches per order are counted on the server with the same rule as
   find() (every must-know skill of that order and the record bar). O-001 is the order this
   demo opens (same title, location and must-know skills as job_order.json): its row is peach
   with "Open ›"; the other rows are not clickable. After she is certified, going back shows
   O-001 at 1 and the pill at 18 of 20.
   Clicking O-001 opens the job ("Open jobs" in the app bar goes back): "6-month contract · NYC hybrid · $55/hr
   bill rate", the title "Contract Senior Accountant". Must know: SAP, month-end close, account
   reconciliation, intercompany accounting, variance analysis, AI-assisted reconciliation
   (reviewing auto-matched output). Beside the title a pill reads "0 proven matches · $57K
   at risk" (bill rate × 40 h × 52 / 12 × months, from job_order.json; computed once on the
   server); at the end it turns green: "1 proven match · $57K job filled".
   Under the title, one quiet line: "Must know" and the 6 skills as plain text; only the missing
   skill is coloured (amber). The line shows only while nobody is open below: once a person or
   résumé is open, it hides so the detail band has the room.
   The page is full-width bands stacked top to bottom, never two boxes side by side: the order,
   then the candidates band, then (only once someone is opened) one detail band. The candidates
   band ("Candidates") lists the 3 résumés, one row each with "N of 6 skills on résumé", each one
   click from the submitted résumé. A search box ("Search by name or skill") sits on the band's
   title line and filters the rows by name, verdict, reason or a skill the résumé names ("No
   candidates match." when none do). Under the rows, the one action as a full-width bar: "Find who's one skill
   short".
   Opening anyone (a résumé before matching, a person after) folds the candidates band to one
   line (names only, the open one in bold; "Show all") and the detail band opens below it; a round × at the
   detail band's top right (labelled "Close") hides it and the full list comes back.
2. 6-16s. The recruiter clicks "Find who's one skill short". A detail band shows the analysis
   for about 3 s: a progress bar (no step counter, no Skip), one strip of four counters (résumés read,
   past placements checked, contractors who learned a new skill, similar contractors found) and four
   steps, titles only; each candidate's status appears in their own row of the candidates band
   above: "Reading P résumés", "Checking Robert Half placement records", "Finding who's one
   skill short", "Predicting who can learn it (from N contractors who learned a new skill)". P = résumé files
   (3), N = transitions.csv rows (= model.json training_rows); the counters also show the
   placements.csv rows and her evidence total.
   Then each row reads: name, verdict chip, one plain reason. Danielle: "One skill away ·
   Finished 9 of 9 contracts · missing AI-assisted reconciliation". Jessica: "Not a proven match
   · Rated 3.1★ · left 2 of 2 contracts early". Marcus: "New to Robert Half · No Robert Half
   placements yet". The numbers behind each reason are in Looks back. The search box stays.
   The analysis band then closes; nobody is opened until clicked. Danielle's row turns peach
   (the same "open this" colour as O-001 on the first screen). The recruiter clicks Danielle:
   the list folds to one line and the detail band shows her name and verdict chip, three tabs
   beside them (Looks back, Looks forward, Looks ahead), then a round document icon for her
   résumé (labelled "Résumé"; dark while open, pressed again it returns to the tab she was on)
   and the ×. Each tab opens with one plain question, then the answer:
   - Looks back, "Has Danielle done this work?": one line, "9 of 9 contracts finished · 4.8★
     average client rating · 4 extensions · 4 rehire requests", then one row per placement
     (year, client, role, outcome, rating) from placements.csv.
   - Looks forward, "Will Danielle do well here?": two bars, each with a dark line at the average
     for similar contractors. "Rated 4+ by the client after learning the new skill: 73% likely.
     Average 63% (27 of 43) · 10 points above" (readiness) and "Finishes the 6-month contract:
     94% likely. Average 90% (43 of 48) · 4 points above" (completion). Her numbers and labels
     are whatever the models return; each average is counted from the file the model learned
     from (transitions.csv rows with had_adjacent_skill = 1 and rating >= 4.5;
     placement_history.csv 6-month rows with rating >= 4.5). One line of fine print: "Line =
     average for contractors rated 4.5+ · sample data · no name, age or address used".
   - Looks ahead, "What should Danielle learn next?": one peach band, "Recommended next step":
     "AI-assisted reconciliation in SAP · 2 weeks · $450 · paid by Robert Half"; two bars, "Open jobs that need"
     the skill, in June (3) and now (14), counted from open_orders.csv by date
     (no forecast); "Once certified, she qualifies for all 14, this one included."; and the button
     "Test the gap" (the three steps show next, as the stepper).
   - The résumé icon: the submitted résumé (summary, highlights, must-know skills named, experience).
   In the video the recruiter clicks Looks forward, then Looks ahead (about 2 s each), then
   "Test the gap".
   It counts every transitions.csv row, all skill moves (the data the model learned from), with
   had_adjacent_skill = 1 and avg_rating_before >= 4.5; N and M are read from the file (not set
   by hand).
3. 16-22s. "Test the gap". An AI-generated work sample appears: an auto-matched
   reconciliation with 4 planted errors, "find what the matching got wrong". Her answer is
   already filled in: "Sent to Danielle · completed in 18 min". Columns: #, Description, Amount,
   AI match, Status (ledger refs are in each row's tooltip). In a flagged row the AI's wrong value
   (12,500, CAD) is in the row's colour.
   Each flagged row says why in a few words, read from the row: "Off by $100", "Duplicate
   invoice", "Wrong vendor", "Missed: USD matched to CAD". Graded result: "3 of 4. Missed the
   intercompany mismatch, covered in week 1 of the course." Course card: "Next step: AI-assisted
   reconciliation in SAP · 2 weeks · $450 · paid by Robert Half".
4. 22-30s. Caption "Two weeks later". Three ticks: "Work sample / Scored 3 of 4", "Course /
   Finished the 2-week course" and "Live retest with recruiter / Passed: caught the intercompany
   error she missed"; "Show live retest" opens it (gone once she is certified). Recruiter clicks Certify. A third of a second apart: the badge "Robert Half
   Certified" appears, dated two weeks after today (where "skip ahead two weeks" lands); then the
   count goes 0 to 1, her verdict to "Certified"; then the pill reads "· $57K job filled". Under the badge, one lime band:
   N−1 "more open jobs need this skill" and K−1 "contractors one course away" (K from
   bench.csv, which includes her, so both drop by one: 13 and 9). The badge and band are the
   closing frame. The candidates band stays folded to one line (names only, "Show
   all") while she is open, so the work sample has the room.

Not in the video: clicking Jessica or Marcus in the list opens them in the panel beside
Danielle's flow, without resetting it (clicking Danielle returns to where her flow stands).
They get only Looks back and the résumé icon. Jessica claims all 6 skills on her résumé but is not a
proven match ("Not a proven match"), then her two placements. Marcus is new to Robert Half:
"No Robert Half placements yet." and the button "Send work sample" (on click: "Work sample
sent", his chip "Sample sent", his reason "Work sample sent"; nothing is stored). If his sample
was sent, "skip ahead two weeks" shows his graded result as his first record entry: chip "First
record: 3 of 4", reason "Work sample scored 3 of 4". He gets no rating or completion (no record) and still cannot be certified (no
placement).

Card style: chips for labels and statuses, in the job's skill-chip shape. The one headline number
(★ rating, readiness %) stays plain text. Grey = fact, amber = open item (missing skill, not yet
tested), green = passed (Certified, 9 of 9 completed, Closed, Retest passed).

## 3. Core rules

- **Proven match:** has every must-know skill AND a work record with average rating >= 4.0
  and 0 early exits.
- **One skill away:** missing exactly one must-know skill, the same record bar, and the
  missing skill has a course in courses.csv.
- **New to Robert Half:** no placements. Never scored or ranked. If one skill short (with a
  course), they take the same work sample; a pass (>= 3 of 4) becomes their first record entry.
  The demo shows this path on Marcus's card but does not grade him. Not certifiable until a
  first Robert Half placement.
- **Certify** needs all four: record bar met, work sample score >= 3 of 4, course
  completed, and a retest passed on the item the work sample missed. The server rechecks all
  four on every request (see section 6).
- Skills come from the résumé text (LLM extraction, cached; section 5) mapped through the
  existing alias table in skills.py. Tests use the cached extraction.

## 4. Data (all synthetic; keep the files small and readable)

- data/job_order.json: title, terms, location, rate, must_know list (6 skills above).
- data/resumes/C-1042.txt (Danielle), C-1077.txt (Jessica), C-1103.txt (Marcus).
  Danielle's résumé dates must agree with her placement rows (contract jobs via Robert Half
  marked as such; nine contracts from 2017 to 2026, the last ended in 2026, so she is available
  now). Jessica's claims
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
- data/open_orders.csv: order_id, title, location, must_know (";"-separated), opened
  (YYYY-MM-DD, synthetic, written by hand once). O-001 is the demo order. N = orders whose
  must_know includes the missing skill (14). P = those of them opened on or before six months
  before AS_OF (skills.py, a fixed 2026-12-01, never the clock): 3, in June.
- data/bench.csv: contractor_id, avg_rating, early_exits, skills (";"-separated). K =
  contractors who meet the record bar, have the order's other 5 skills and lack the missing
  one (10, Danielle included; her row matches her record). Tests recount N and K from the files.
- data/courses.csv: skill, course, weeks, cost_usd, week_topics (week 1 covers
  intercompany matching). One row for AI-assisted reconciliation: 2 weeks.
- data/placement_history.csv (new, 600 rows, generated once by
  scripts/make_placement_history.py with a fixed seed; every outcome is drawn from one fixed
  rule, none set by hand): contractor_id, avg_rating_before, early_exits_before,
  extensions_before, years_experience, contract_months (3, 6 or 12), finished (0/1). Each row
  is the contractor's record before that placement. No client, name, age, address, fit or
  personality column. (placements.csv is not used for training: each row is one placement
  whose own extended flag gives the outcome away.)
- data/cache/: saved LLM outputs for the demo (section 5). data/answers/: Danielle's
  hand-written work-sample and retest answers, and Marcus's work-sample answer (he catches
  the intercompany mismatch and misses the wrong vendor, so he does not mirror Danielle).

## 5. AI pieces

1. **Readiness model (learned).** scripts/train.py fits a logistic regression (scikit-learn,
   dev-only dependency) on transitions.csv and writes model.json (coefficients, feature
   names, training row count). The app loads model.json and scores in plain Python, so
   scikit-learn is never deployed. The page shows a label (Likely / Possible / Unlikely)
   and the evidence count from similar rows, which says it comes from the sample data.
   Never show an accuracy figure.
1b. **Completion model (learned).** scripts/train_completion.py fits a logistic regression on
   the 6-month rows of placement_history.csv (the order's length) with four features only:
   average rating, prior early exits, extensions, years of experience. It writes
   completion_model.json (coefficients, mean, std, row count, seed). The app scores it in
   plain Python with the same fixed thresholds as readiness (0.70 Likely, 0.40 Possible).
   Every candidate with a record gets p, label and a reason counted from their own placement
   rows ("Finished 9 of 9 contracts"). No client, fit or personality inputs; nothing tuned to
   Danielle; no accuracy figure.
2. **LLM: skill extraction.** Résumé text + order -> JSON list of skills with the line that
   supports each (copied word for word from the résumé). One run per résumé, cached.
3. **LLM: work sample.** Order + missing skill -> a short task: an auto-matched
   reconciliation table (8 lines) with exactly 4 planted errors of different kinds, each
   visible from the table, and an answer key. One of the 4 is an intercompany mismatch. Cached.
4. **LLM: grading.** For each answer-key item the LLM says found or not and quotes the
   answer. Code decides: a judgement counts only if the quote is in the answer word for word
   and names that error's line or evidence; the score is the count, and each missed item maps
   to its course week from the key. Danielle's pre-written answer must grade 3 of 4, missing
   the intercompany mismatch. Marcus's answer is graded the same way, once
   (make_cache.py grade C-1103). Cached.
5. **LLM: retest.** A one-item task on the kind she missed, plus her pre-written retest
   answer graded the same way. Cached.

LLM rules (the demo is a 30-second recording, so the LLM runs once and the site replays):
- The LLM runs once per output, from scripts/make_cache.py on a dev machine: Groq's
  OpenAI-compatible endpoint with JSON mode, model "openai/gpt-oss-120b", the standard library
  (urllib), and GROQ_API_KEY read from the local, gitignored .env (never printed or logged).
- Every output is validated before it is saved; invalid output is retried (up to 3 times)
  and never saved. Generated files are read by a person before they are committed.
- The site only replays data/cache. It makes no LLM calls, takes no visitor answers, and needs
  no API key. There are no live grades, caps or rate limits.
- Grading uses temperature 0.
- Tests never call the network.

## 6. Endpoints (stateless: the server stores nothing between requests)

- GET /order -> order, proven matches (empty), status.
- GET /one-skill-away -> candidates one skill short (with missing skill, record summary,
  readiness label, evidence line, completion, demand and trend), not_proven (Jessica, with the
  reason and completion), new_to_rh (Marcus, no completion).
- GET /candidate/<id> -> record rows, extracted skills with supporting lines, résumé text.
- GET /worksample/<candidate_id> -> the task for that candidate's missing skill (cached).
- GET /grade/<candidate_id> -> the cached grade of the candidate's saved answer (one skill
  away only; 404 for someone new).
- GET /first-record/<candidate_id> -> for someone new to Robert Half: their cached grade and the
  first record entry it makes if it passed (returned, not stored).
- GET /retest/<candidate_id> -> the cached retest and its grade.
- POST /certify/<candidate_id> {course_completed: true} -> the server rechecks the record bar,
  the cached work-sample score, the course flag and the cached retest, and returns the badge
  or the reason it refused. The page data carries skip_ahead_to (today + 14 days), which
  dates the badge. "Two weeks later" is a demo control on the page that sets course_completed; label
  it "Demo: skip ahead two weeks".
- A page reload always starts from the beginning. Nothing is certified on load.
- The page data also carries resumes (per candidate: name, title, years, summary paragraph,
  first two bullets, must-know skills named on the résumé, jobs; all read from the résumé
  files) and scan (résumé files, placements.csv rows, both models' training rows) for the
  analysis and the Looks forward note. Looks back reads GET /candidate/<id>.
- The page data also carries orders (matching.open_orders_board()): each open_orders.csv row with
  its must-know skills, its proven-match count and whether it is the demo order.

## 7. Page

- Same visual style as now: warm light base, SVG icons, no emoji, fits 1440x900 with no scroll
  during the 4 beats.
- Bands stacked top to bottom, each the full width; never two boxes side by side.
- App bar: "TalentNext", the breadcrumb, the class-project note; light, one hairline under it.
- First screen: "Open jobs", the pill and the search on one row, then one table band (headers,
  20 rows). One click opens O-001; "Open jobs" in the app bar goes back without resetting
  anything.
- Top: "6-month contract · NYC hybrid · $55/hr bill rate", the title with the
  proven-matches pill beside it, then one quiet "Must know" line (plain text; only the missing
  skill coloured).
- Candidates band: a search box on its title line; one row per person (name, chip, one line),
  the résumés before matching and name · verdict · reason after; "Find who's one skill short"
  under the rows until it runs; folded to one line whenever someone is open below.
- Detail band (hidden until someone is opened): the analysis -> the selected
  person: name, verdict, three tabs (Looks back / Looks forward / Looks ahead), the round
  résumé icon and the ×, one question per tab. Looks ahead ends in the recommended next step and "Test the gap" -> work
  sample table (one line per row) + graded result with the course and "Demo: skip ahead two
  weeks" in one band -> Certify -> badge and the closing band. From beat 3 on, the same résumé icon
  sits beside her name and toggles between her résumé and the flow.
- People get it in 30 seconds: the story reads top to bottom (many orders, this one stuck ->
  who is one skill short -> why we trust it -> next step -> filled).
- Plain over clever: every section says what it answers in words; no number depends on a
  tooltip or hover to make sense.
- Type: Figtree, body 16px at weight 450, display sizes at 500. Read from the back of a room:
  nothing under 14px except the fine print. No outlines on cards or tiles.
- Alignment: text is left-aligned; items in a row are centred on each other. In the panel, a
  numbered stepper (1 Test the gap, 2 Close the gap, 3 Certify) runs across the top from beat 3
  on, her name sits under it, and each beat's
  content starts right under the name.
- Under 768px: the same bands, narrower; each candidate row stacks name, chip and reason, and
  the search box takes the full width.
  Check at 375x812.

## 8. Tests (pytest, one command, all pass, no network)

- The proven-match finder returns 0 for the demo order.
- Open orders: every open_orders.csv row in file order; each proven-match count equals what
  find() returns for that order; exactly one demo order, O-001, with 0.
- One-skill-away returns Danielle; Jessica is in not_proven with the reason; Marcus is in
  new_to_rh and is never scored.
- Swap test: swap Danielle's and Jessica's placement rows and the result follows the rows,
  not the names.
- model.json is reproducible from transitions.csv (same seed, same coefficients to 4
  decimals); the demo case is not "Unlikely" and scores above a weak profile; the page shows
  whatever label the model gives.
- placement_history.csv is reproducible from its script and completion_model.json from it (4
  decimals). The model's features are exactly the four; the file has no client, name, age or
  address column; the JSON has no accuracy figure. A weak record scores lower than a strong
  one. Danielle's and Jessica's labels from find() and /one-skill-away equal completion() run
  on their own rows recounted from placements.csv; the reason counts from the same file;
  Marcus has none.
- The trend counts recounted from open_orders.csv match demand_trend(). The order value is
  57,200. The page data's skip_ahead_to is today + 14 days. Marcus's first record matches
  first_record_entry() on his cached score, he misses a different error than Danielle, and
  certify still refuses him.
- Each résumé card's summary, highlights, skills and jobs match the résumé file. The scan counts
  equal the résumé files (3), placements.csv rows and transitions.csv rows (= model.json
  training_rows). Both averages are recounted from their CSVs: 27 of 43 and 43 of 48. The page
  says "Class project · not affiliated with Robert Half" and never "verified". The page data's
  past_contracts equals the 6-month rows in placement_history.csv. For Danielle and Jessica the
  list's Rating and Finished agree with their placements.csv rows and the Looks back rows;
  Marcus has neither.
- Cached work sample has exactly 4 planted errors, one intercompany; the cached grade for
  Danielle's answer is 3 of 4 with intercompany missed and mapped to week 1.
- Invalid LLM output is rejected and never saved; a made-up quote, or one that does not name
  the error's line or evidence, does not count; the score recomputed from the cached
  judgements equals the saved score; the retest passed.
- Certify refuses: no course, score 2 of 4, retest not passed, Jessica, Marcus. Certify accepts Danielle with
  the course done. A fresh GET never shows certified.

## 9. Build order (stop after each step and report pytest output)

1. Data, transitions script, train script, model.json, matching rules, tests for them.
2. LLM outputs: run the LLM once each for extraction, the work sample, Danielle's grade and
   her retest; validate; save to data/cache; tests with no network. Read the outputs before
   committing.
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

Per order: the demo order bills $57,200 ($55/hr bill rate × 40 h × 52 / 12 × 6 months). At the
39.3% contract gross margin that is about $22,500 gross margin per order, so a $2.0M build pays
back after about 89 orders that would otherwise go unfilled.
