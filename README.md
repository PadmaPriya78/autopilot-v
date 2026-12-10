# Event Registration Autopilot (Track 1)

Reads messy registration messages -> LLM extracts details -> rules decide
(CONFIRMED / NEEDS_INFO / DUPLICATE / FLAGGED / ERROR) -> writes results.csv
and alerts the organiser on Telegram after human approval. Everything is logged
to audit.jsonl.

## Architecture
registrations.csv -> Shield (injection check) -> LLM extraction (JSON) ->
validation (clean) -> routing rules (decide) -> approval (y/n) ->
actions (results.csv + Telegram) -> audit.jsonl

## Safety
- Shield blocks hidden instructions before the LLM sees them
- LLM output is validated in code; it cannot invent events or emails
- Approval step + --dry-run mode, retries, errors skip the row not crash
- Keys in .env (git-ignored), synthetic data only

## Run
pip install -r requirements.txt
python agent.py --mock --dry-run     # offline check
python agent.py --dry-run            # real LLM, no actions
python agent.py                      # real run with approval
python agent.py --watch --auto       # background mode
pytest                               # tests

## Libraries credited
requests, python-dotenv, pytest, Gemini API / Groq API, Telegram Bot API

## Results (fill in after your run)
- Rows processed: __ ; correct: __/20 ; flagged for review: __
- Manual time: ~20 min ; agent time: ~__ min
