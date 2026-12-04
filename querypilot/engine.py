"""Ties generation, the safety guard and execution together."""
from . import baseline, llm
from .guard import validate


def run(con, question, mode="baseline", api_key="", client=None):
    sql, note = None, ""
    if mode == "llm":
        sql = llm.generate(question, api_key, client=client)
        if sql is None:
            return {"sql": "", "error": "The model says this cannot be answered from the schema.", "rows": None, "cols": []}
    else:
        sql = baseline.generate(question)
        if sql is None:
            return {"sql": "", "error": "The rule-based baseline does not know this question shape. Try LLM mode.", "rows": None, "cols": []}
    for attempt in range(2):
        ok, why, safe = validate(sql)
        if not ok:
            return {"sql": sql, "error": f"Blocked by safety guard: {why}", "rows": None, "cols": []}
        try:
            cur = con.execute(safe)
            return {"sql": safe, "error": "", "rows": cur.fetchall(), "cols": [d[0] for d in cur.description]}
        except Exception as e:
            if mode == "llm" and attempt == 0:
                sql = llm.generate(question, api_key, error=str(e), previous_sql=safe, client=client) or sql
                continue
            return {"sql": safe, "error": f"SQL error: {e}", "rows": None, "cols": []}
