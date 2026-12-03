# One Skill Away (class demo)

A class project concept for TECH UB 01 (NYU Stern, Fall 2026). Not affiliated with Robert Half. All data is synthetic.

A staffing firm can already match candidates on past performance. It can't fill an order when no proven contractor has every skill the client now asks for. "One Skill Away" finds proven contractors who are one skill short of an open order, tests that skill with an AI-generated work sample, sends them to the one course that closes the gap, retests what they missed, and certifies them.

The 30-second demo, at 1440x900:

1. The order: 6 must-know skills, no proven match, "order at risk".
2. Turn on "One skill away": Danielle Okafor (rated 4.8/5, 0 early exits) has 5 of 6 skills. The readiness model and the evidence count come from `data/transitions.csv`.
3. "Test the gap": the work sample's table marks the three errors she found and the one she missed (intercompany, week 1 of the course).
4. "Demo: skip ahead two weeks": course complete, retest passed, Certify. The order is filled.

## How the AI parts work

- **Readiness model:** a logistic regression trained on 400 synthetic transitions by `scripts/train.py` (scikit-learn, dev only). The app scores it in plain Python from `data/model.json`.
- **LLM outputs:** skill extraction, the work sample, Danielle's grade and her retest were each generated once by `scripts/make_cache.py` (Groq, JSON mode) and saved to `data/cache/`. The LLM judges each item and quotes the answer; code verifies each quote and counts the score.
- **The site only replays the cache.** It makes no LLM calls and needs no API key.

## Run locally

```
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5050.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest -v
```

The tests never call the network.

## Files

- `app.py`: Flask server (stateless; replays the cache)
- `matching.py`: proven match, one skill away, not proven, new to Robert Half; the certify rule
- `record.py`: work record and the record bar
- `predict.py`: readiness score and evidence line, in plain Python
- `grading.py`: checks on LLM output, quote verification and scoring
- `skills.py`: the skill alias table and the gap table
- `scripts/`: `make_transitions.py`, `train.py`, `make_cache.py` (dev only)
- `data/`: order, résumés, placements, transitions, courses, model, cache, Danielle's answers
- `templates/`, `public/static/`: the page
- `SPEC.md`: what the demo shows and why
