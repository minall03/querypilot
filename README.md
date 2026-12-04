# QueryPilot: safe text-to-SQL with a benchmark

**Question:** can you let people ask a database questions in plain English without letting them (or a model) break it, and how do you *measure* whether the answers are right?

**Live app:** https://querypilot-sql.streamlit.app

## What it does
- Chat interface over a synthetic shop database (customers, products, orders, order items).
- Two ways to write the SQL: a **rule-based baseline** (works for everyone, no key) and an **LLM mode** where the visitor pastes their own Anthropic key (used for the session only, never stored).
- Every query, from either mode, passes a **safety guard** before it runs: one statement, SELECT only, tables from an allow-list, automatic `LIMIT`, no writes, no `PRAGMA`/`ATTACH`/system tables. Built on `sqlglot` parsing, not string matching.
- LLM mode gets one **self-repair** attempt if the SQL errors.

## Results
Execution accuracy on a 24-question benchmark (a query is correct only if it returns the same rows as the gold query):

| | overall | easy | medium | hard |
|---|---|---|---|---|
| Rule-based baseline | **58%** | 88% | 75% | 13% |

The baseline gave **zero wrong answers**: it refuses what it does not understand. An earlier version confidently answered "how many customers signed up in March?" with the total customer count; the benchmark caught it and the baseline now refuses unsupported qualifiers.

LLM mode uses the same harness (`ANTHROPIC_API_KEY=... python eval/run_eval.py llm`). **It has not been scored here**: the public demo holds no key and I did not run it. The LLM code path is covered by tests with a mocked client (extraction, self-repair, unsafe output blocked, "cannot answer"), but its real accuracy is not claimed.

## Design choices
- **Business rules in the prompt:** "revenue" means completed orders only. Without it, models and humans disagree on the number.
- **Guard is independent of the model:** even a jailbroken or mistaken model cannot delete data. Tests assert the table is untouched after an attempted `DELETE`.
- **Refuse over guess:** a wrong answer that looks right is worse than no answer.

## Structure
```
querypilot/  db.py (seeded data) | guard.py | baseline.py | llm.py | engine.py
eval/        questions.json (24 gold queries) | run_eval.py | results_baseline.json
tests/       16 tests: guard, baseline never wrong, mocked LLM path
app.py       Streamlit chat app
.github/workflows/ci.yml
```
Run: `pip install -r requirements.txt && pytest -q && streamlit run app.py`

## Limits
Synthetic data and one small schema; 24 questions is a small benchmark; the baseline covers a handful of question shapes; LLM accuracy is unmeasured; no multi-turn memory.
