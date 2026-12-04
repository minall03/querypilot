"""Execution-accuracy benchmark: a generated query is correct if it returns the same rows as the gold query.

  python eval/run_eval.py baseline
  ANTHROPIC_API_KEY=... python eval/run_eval.py llm
"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from querypilot import db, engine

def norm(rows):
    return sorted(tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in rows)

def main(mode):
    con = db.build(); qs = json.load(open(Path(__file__).parent / "questions.json"))
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if mode == "llm" and not key: sys.exit("Set ANTHROPIC_API_KEY to run LLM mode.")
    res, tiers = [], {}
    for q in qs:
        gold = norm(con.execute(q["gold_sql"]).fetchall())
        out = engine.run(con, q["question"], mode, key)
        ok = out["rows"] is not None and norm(out["rows"]) == gold
        res.append({"id": q["id"], "tier": q["tier"], "question": q["question"], "correct": ok, "answered": out["rows"] is not None, "sql": out["sql"], "error": out["error"]})
        t = tiers.setdefault(q["tier"], [0, 0]); t[0] += ok; t[1] += 1
    summary = {"mode": mode, "overall": round(sum(r["correct"] for r in res) / len(res), 3),
               "by_tier": {k: round(v[0] / v[1], 3) for k, v in tiers.items()}, "n": len(res)}
    out_dir = Path(__file__).parent; json.dump({"summary": summary, "results": res}, open(out_dir / f"results_{mode}.json", "w"), indent=1)
    print(json.dumps(summary, indent=1))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "baseline")
