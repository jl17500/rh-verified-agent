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
   a small step mark and the breadcrumb ("Open jobs", then "/ O-001" inside the job). No other
   text: no class-project or disclaimer note on the page. The page opens on "Open jobs"
   (sentence case, like every label on the page; in the data and code these are open orders):
   the title, its pill and, at the right of the same row, a search box ("Search by title, city
   or skill"); then one table of the 5 jobs in data/jobs.json, in file order (O-001, O-006,
   O-009, O-012, O-015), with column headers (ID, Title, Location, Opened, Skills needed, Proven
   matches); the opened date comes from the job's open_orders.csv row. Robert Half fills
   contract, contract-to-hire and permanent jobs, so each title is just the role, with a grey
   type chip beside it (here and in the job header): O-001 Senior Accountant, Contract (6
   months, $55/hr); O-006 Reconciliation Specialist, Contract-to-hire (3 months, then
   permanent, $42/hr); O-009 Intercompany Accountant, Permanent ($105K); O-012 Treasury
   Analyst, Permanent ($95K); O-015 AP Specialist, Contract (3 months, $38/hr). Every row opens its job
   ("Open ›"). Proven matches per job are counted on the server by find() on that job's
   applicants (O-001: 1, Rachel; the others 0), and a job's count shows only once "Find the
   talent" has run there, so the pill first reads "5 of 5 have no proven match". A job a
   certification fills counts 1 on the board. Each job keeps its own progress while you switch
   between jobs; a reload starts over.
   Clicking O-001 opens the job ("Open jobs" in the app bar goes back): "6-month contract · NYC hybrid · $55/hr
   bill rate", the title "Senior Accountant" and its "Contract" chip. Must know: SAP, month-end close, account
   reconciliation, intercompany accounting, variance analysis, AI-assisted reconciliation
   (reviewing auto-matched output). Beside the title a pill reads "0 proven matches · $57K
   at risk" (bill rate × 40 h × 52 / 12 × months, from jobs.json; computed once on the
   server; a permanent job's value is its fee, salary × PERM_FEE_RATE = 0.25, a sample
   assumption in matching.py); after "Find the talent" it reads "1 proven match · $57K ready to fill", and once
   Rachel is submitted to the client it turns green: "1 proven match · $57K job filled".
   Under the title, one quiet line: "Must know" and the 6 skills as plain text; only the missing
   skill is coloured (amber). The line shows only while nobody is open below: once a person or
   résumé is open, it hides so the detail band has the room.
   The page is full-width bands stacked top to bottom, never two boxes side by side: the order,
   then the candidates band, then (only once someone is opened) one detail band. The candidates
   band ("Candidates") lists the job's 4 résumés, one row each with "N of 6 skills on résumé", each one
   click from the submitted résumé. A search box ("Search by name or skill") sits on the band's
   title line and filters the rows by name, verdict, reason or a skill the résumé names ("No
   candidates match." when none do). Under the rows, the one action as a full-width bar: "Find the
   talent".
   Opening anyone (a résumé before matching, a person after) folds the candidates band to one
   line (names only, the open one in bold; "Show all") and the detail band opens below it; a round × at the
   detail band's top right (labelled "Close") hides it and the full list comes back.
2. 6-16s. The recruiter clicks "Find the talent". A detail band shows the analysis
   for about 3 s: a progress bar (no step counter, no Skip), one strip of four counters (résumés read,
   past placements checked, contractors who learned a new skill, similar contractors found) and four
   steps, titles only; each candidate's status appears in their own row of the candidates band
   above: "Reading P résumés", "Checking Robert Half placement records", "Finding who's one
   skill short", "Predicting who can learn it (from N contractors who learned a new skill)". P = the
   job's applicants (4), N = transitions.csv rows (= model.json training_rows); the counters also show the
   placements.csv rows and her evidence total.
   Then each row reads: name, verdict chip, one plain reason. Rachel: "Proven match · Finished
   8 of 8 contracts · all 6 skills" (her row green). Danielle: "One skill away ·
   Finished 9 of 9 contracts · missing AI-assisted reconciliation". Jessica: "Not a proven match
   · Rated 3.1★ · left 2 of 2 contracts early". Marcus: "New to Robert Half · No Robert Half
   placements yet". The numbers behind each reason are in Looks back. The search box stays.
   The analysis band then closes; nobody is opened until clicked. Danielle's row turns peach
   (the same "open this" colour as a job row on the first screen).
   The recruiter clicks Rachel first: her three tabs are Looks back ("8 of 8 contracts finished
   · 4.8★ · 4 extensions · 6 rehire requests", a "Submit to client" button with "Has all 6
   must-know skills and a clean record: ready to go, no course needed.", then her eight
   placements), Looks forward (only "Finishes the 6-month contract", 94% against 90%, 43 of 48;
   in a permanent job the bar reads "Stays past the first 6 months" and reuses the 6-month
   completion model and its evidence)
   and Looks ahead ("Does Rachel need a course?": "Optional prep for this job", the 1-day
   "SAP S/4HANA refresher for this client's setup · $150" from the job's courses.csv row, its
   topics and "Start date unchanged"). "Submit to client" turns her chip to "Submitted to
   client" and the pill to "1 proven match · $57K job filled" (this page only; nothing stored).
   Then the recruiter clicks Danielle:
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
   Matched to, AI match, Status. In a flagged row the AI's wrong value (BETA-INV-2026-04,
   12,500, CAD) is in the row's colour.
   Each flagged row says why in a few words, read from the row: "Off by $100", "Matched
   twice", "Wrong vendor", "Missed: USD matched to CAD". Graded result: "3 of 4. Missed the
   intercompany mismatch, covered in week 1 of the course." Course card: "Next step: AI-assisted
   reconciliation in SAP · 2 weeks · $450 · paid by Robert Half".
4. 22-30s. Caption "Two weeks later". Three ticks: "Work sample / Scored 3 of 4", "Course /
   Finished the 2-week course" and "Live retest with recruiter / Passed: caught the intercompany
   error she missed"; "Show live retest" opens it (gone once she is certified). Recruiter clicks Certify. The badge "Robert Half
   Certified" appears, dated two weeks after today (where "skip ahead two weeks" lands), and her
   verdict turns "Certified". Her badge does not fill O-001 (Rachel does), so the header stays
   as it was. Under the badge, one lime band: "Danielle now qualifies for 14 open jobs that need
   AI-assisted reconciliation" (N, returned by POST /certify from open_orders.csv) and K−1
   "contractors one course away" (K from bench.csv, which includes her: 9). The badge and band
   are the closing frame. The candidates band stays folded to one line (names only, "Show
   all") while she is open, so the work sample has the room.
   In a job with no proven match (O-006, O-009, O-012, O-015), the same Certify fills the job:
   the count goes 0 to 1 and, last, the pill reads "job filled"; the board counts it.

The other four jobs work the same way, each with three applicants: one one skill away (Priya,
Marco, Grace, Jamal), one not a proven match (Kevin, Lauren, Ryan, Emily) and one new to Robert
Half (Aisha and Tomás are one skill short and get the work sample; Nadia and Sofia are two
short, so by our rule they get no work sample and no first record).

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

- data/jobs.json: the 5 jobs by order id: title (the role), role, type (Contract,
  Contract-to-hire or Permanent), terms and rate (contract and contract-to-hire) or salary
  (permanent), location, prompt_order (the job as the cached work-sample prompts saw it,
  "Contract Senior Accountant, 6 months, NYC hybrid", kept so retitling never stales the
  cache), must_know (6 skills), skill_notes, extract_note (what the AI skill means, for extraction) and applicants.
  Each candidate applied to exactly one job. Jobs and candidates come from the teammate's
  reference demo (reference/TalentNext-Demo.html, not deployed); every number is ours.
- data/resumes/: C-1015 (Rachel), C-1042 (Danielle), C-1077 (Jessica), C-1103 (Marcus) for
  O-001, and three per other job (C-2061..C-2333), written from the teammate's résumé cards.
  Each résumé's dates give the years on its card, and each "via Robert Half" job is one of the
  candidate's placement rows (tested).
- data/candidates.csv: candidate_id, pronoun. For sentences only; never a model input.
  Danielle's résumé dates must agree with her placement rows (contract jobs via Robert Half
  marked as such; nine contracts from 2017 to 2026, the last ended in 2026, so she is available
  now). Jessica's claims
  all 6 skills. Marcus has 5 of 6 skills (missing AI-assisted reconciliation) and no Robert Half history.
- data/placements.csv: keep the current schema (candidate_id, client, role,
  years_experience, start_year, contract_months, months_worked, client_rating, extended,
  rehire_request). ended_early stays computed. 112 rows: the original 70 plus the teammate's
  42 for nine of the new candidates. The average rating is rounded to one decimal.
- data/transitions.csv (new, 400 rows, generated once by scripts/make_transitions.py with a
  fixed seed and committed; every outcome is drawn from one fixed rule, none set by hand): contractor_id, from_skill, added_skill, avg_rating_before,
  years_experience, had_adjacent_skill, weeks_to_learn, rated_4_plus_after (0/1).
  The adjacent pair used in the demo is "manual close in SAP" -> "SAP automation" (exactly
  14 rows by design; how many met the bar before and were rated 4.0+ afterwards is read from
  the file).
- data/open_orders.csv: order_id, title, location, must_know (";"-separated), opened
  (YYYY-MM-DD, synthetic, written by hand once), 59 rows: the wider market. The five jobs are
  rows here too. N = orders whose must_know includes the missing skill. P = those of them
  opened on or before six months before AS_OF (skills.py, a fixed 2026-12-01, never the
  clock), in June. N / P: 14 / 3 (AI-assisted reconciliation), 11 / 2 (AI bank-feed matching),
  9 / 2 (AI-assisted intercompany matching), 8 / 1 (AI cash application review), 12 / 3 (AI
  invoice capture review).
- data/bench.csv: contractor_id, avg_rating, early_exits, skills (";"-separated). K =
  contractors who meet the record bar, have the order's other 5 skills and lack the missing
  one: 10, 7, 6, 5, 8 for the five skills, each job's one-skill-away person included (their
  row matches their record). Tests recount N and K from the files.
- data/courses.csv: skill, course, weeks, cost_usd, week_topics, order_id, days. A row with an
  order_id is optional prep for that one job (Rachel's 1-day SAP refresher for O-001) and never
  closes a gap; the others are the 2-week courses, one per AI skill (for AI-assisted
  reconciliation, week 1 covers intercompany matching).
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
  For the other four jobs: one work sample and one retest per skill
  (worksample_<skill>.json, retest_<skill>.json), and hand-written answers that each find 3
  of 4. Priya misses the duplicate, Marco the amount, Grace the customer, Jamal the currency;
  each retests on that kind and passes. Aisha misses the vendor, Tomás the currency.

## 5. AI pieces

1. **Readiness model (learned).** scripts/train.py fits a logistic regression (scikit-learn,
   dev-only dependency) on transitions.csv and writes model.json (coefficients, feature
   names, training row count). The app loads model.json and scores in plain Python, so
   scikit-learn is never deployed. The page shows a label (Likely / Possible / Unlikely)
   and the evidence count from similar rows, which says it comes from the sample data.
   Never show an accuracy figure.
1b. **Completion model (learned).** scripts/train_completion.py fits a logistic regression on
   the rows of placement_history.csv with the job's contract length (completion_model.json for
   6 months, completion_model_3m.json for the 3-month jobs O-006 and O-015) with four features only:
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

The other four skills use the same table and columns, with four error kinds each (from
duplicate, amount, currency, vendor, customer, counterparty), each tied to a course week.
Extra checks keep every error readable from the table: a wrong party shows in "Matched to"
(INV-1105-BAYVIEW on a Harlow payment), a correct row never names another party, a
reference repeats only on the duplicate pair, and each evidence term is on its error's row
only, so a quote about one error is never credited to another.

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

- GET /order?job=O-001 -> the job (default O-001), its proven matches, status ("Proven
  matches: 1 · ready to fill", or "· order at risk" when there are none).
- GET /one-skill-away?job= -> candidates one skill short (with missing skill, record summary,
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
  or the reason it refused. On success it also returns order_status ("Filled" only when the
  job has no proven match, else "Open"), the skill and qualifies_for (open jobs that need it,
  from open_orders.csv). Every candidate endpoint works on the job that candidate applied to.
  The page data carries skip_ahead_to (today + 14 days), which
  dates the badge. "Two weeks later" is a demo control on the page that sets course_completed; label
  it "Demo: skip ahead two weeks".
- A page reload always starts from the beginning. Nothing is certified on load.
- The page data carries orders (matching.jobs_board(): each job with its opened date and
  proven-match count), first_job (O-001) and jobs: per job, the order, its value, find()'s
  groups (each entry with its pronoun), resumes (per applicant: name, title, years, summary
  paragraph, first two bullets, must-know skills named on the résumé, jobs; all read from the
  résumé files), scan (applicants, placements.csv rows, both models' training rows for that
  contract length) and prep (the job's optional prep course, or null). Looks back reads
  GET /candidate/<id>.

## 7. Page

- Same visual style as now: warm light base, SVG icons, no emoji, fits 1440x900 with no scroll
  during the 4 beats.
- Bands stacked top to bottom, each the full width; never two boxes side by side.
- App bar: "TalentNext" and the breadcrumb only; light, one hairline under it.
- First screen: "Open jobs", the pill and the search on one row, then one table band (headers,
  5 rows of 56px). One click opens a job; "Open jobs" in the app bar goes back without
  resetting anything.
- Top: the facts line by job type ("6-month contract · NYC hybrid · $55/hr bill rate";
  "3-month contract, then permanent · Remote · $42/hr bill rate"; "Permanent · NYC hybrid ·
  $105K salary"), the title with its type chip and the proven-matches pill beside it, then one quiet "Must know" line (plain text; only the missing
  skill coloured).
- Candidates band: a search box on its title line; one row per person (name, chip, one line),
  the résumés before matching and name · verdict · reason after; "Find the talent"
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

- The proven-match finder returns Rachel for O-001 ("ready to fill") and nobody for the other jobs.
- Jobs (tests/test_jobs.py): the board is the 5 jobs in file order, each matching its
  open_orders.csv row, with find()'s proven count; every résumé applied to exactly one job and
  each job searches only its applicants; each applicant lands in the teammate's group; every
  record summary, order value, N / P, K, course name and price, not-proven reason and years of
  experience is recounted from the files; the 3-month model refits from its rows; pronouns are
  never a model feature; Rachel's prep comes from courses.csv; every extraction cache matches
  its résumé.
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
  equal O-001's applicants (4), placements.csv rows and transitions.csv rows (= model.json
  training_rows). Both averages are recounted from their CSVs: 27 of 43 and 43 of 48. The page
  has no class-project tag and never says "verified". The page data's
  past_contracts equals the 6-month rows in placement_history.csv. For Danielle and Jessica the
  list's Rating and Finished agree with their placements.csv rows and the Looks back rows;
  Marcus has neither.
- Cached work sample has exactly 4 planted errors, one intercompany; the cached grade for
  Danielle's answer is 3 of 4 with intercompany missed and mapped to week 1.
- Invalid LLM output is rejected and never saved; a made-up quote, or one that does not name
  the error's line or evidence, does not count; the score recomputed from the cached
  judgements equals the saved score; the retest passed.
- Certify refuses: no course, score 2 of 4, retest not passed, Jessica, Marcus. Certify accepts Danielle with
  the course done and leaves O-001 open (Rachel fills it), with qualifies_for 14. A fresh GET
  never shows certified.
- The other four jobs (tests/test_other_jobs.py): each cache's hash matches its prompt or
  answer file; each score and retest pass recomputes from the judgements; each one-skill-away
  person's Certify fills the job; Aisha and Tomás get a first record; Nadia and Sofia get none.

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
- Don't change pyproject.toml, .python-version or requirements.txt, and .vercelignore only to
  keep reference/ out of the deploy: the deployed app must still need only flask and pandas. scikit-learn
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
