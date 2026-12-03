# Robert Half Verified Agent (class demo)

A class project concept for TECH UB 01 (NYU Stern, Fall 2026). Not affiliated with Robert Half. All data is synthetic.

The demo shows how a staffing firm could sell trust instead of matches. For each candidate it:

1. Checks résumé claims against the firm's records (company software adoption dates, a license registry) and marks each one verified, no record, or red flag, with the source.
2. Predicts retention from the 3 most similar past placements.
3. Lets a recruiter certify verified candidates. Flagged candidates can't be certified.

All verdicts are made by plain Python (`checks.py`, `predict.py`), not by an LLM.

## Run locally

```
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5050.

## Tests

```
python -m pytest -v
```

Includes mutation tests showing verdicts don't depend on candidate names.

## Files

- `app.py`: Flask server (page + `/verify/<candidate>` endpoint)
- `checks.py`: claim verification
- `predict.py`: retention prediction
- `data/`: synthetic job order, résumés, claims, company facts, license registry, past placements
- `templates/`, `static/`: the page
