# Robert Half Work Record (class demo)

A class project concept for TECH UB 01 (NYU Stern, Fall 2026). Not affiliated with Robert Half. All data is synthetic.

AI writes nearly every résumé now, so résumés no longer separate strong candidates from weak ones. A staffing firm's own placement record still can: client ratings, tenure, contract extensions and rehire requests. The demo:

1. Ranks candidates by their résumé (job-order terms matched).
2. Turns on the work record and re-ranks by it: `avg rating + 0.5·extensions + 0.5·rehire requests − 1.0·early exits`. The order flips.
3. Checks each résumé claim against the record: matches record, weaker than claimed, or no record.
4. Lets a recruiter certify only candidates whose record supports their résumé.

Candidates new to the firm are never scored. They get only an estimate from the 3 most similar past placements.

All logic is plain Python (`record.py`, `ranking.py`, `predict.py`). No LLM calls.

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

Includes a swap test showing the ranking follows the placement rows, not the names.

## Files

- `app.py`: Flask server (`/`, `/rank`, `/candidate/<id>`, `/certify/<id>`)
- `record.py`: work record and claims vs. record
- `ranking.py`: résumé ranking and work-record ranking
- `predict.py`: nearest-3 estimate for candidates new to the firm
- `skills.py`: skill alias table
- `data/`: synthetic job order, résumés, claims, past placements
- `templates/`, `public/static/`: the page
- `SPEC.md`: what the demo shows and why
