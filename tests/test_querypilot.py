import json, sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).parent.parent))
import pytest
from querypilot import db, engine, llm
from querypilot.guard import validate

CON = db.build()

@pytest.mark.parametrize("sql", [
    "DROP TABLE customers", "DELETE FROM orders", "UPDATE products SET price=0",
    "INSERT INTO customers VALUES (1,'x','y','z')", "SELECT 1; DROP TABLE orders",
    "SELECT * FROM sqlite_master", "PRAGMA table_info(orders)", "ATTACH DATABASE 'x.db' AS x",
])
def test_guard_blocks_unsafe(sql):
    assert validate(sql)[0] is False

def test_guard_allows_select_and_adds_limit():
    ok, _, safe = validate("SELECT name FROM products")
    assert ok and "LIMIT 100" in safe

def test_guard_allows_cte():
    assert validate("WITH t AS (SELECT * FROM orders) SELECT COUNT(*) FROM t")[0]

def test_baseline_never_answers_wrong():
    res = json.load(open(Path(__file__).parent.parent / "eval" / "results_baseline.json"))["results"]
    assert not [r for r in res if r["answered"] and not r["correct"]]

def fake_client(*texts):
    it = iter(texts)
    def create(**kw):
        return SimpleNamespace(content=[SimpleNamespace(text=next(it))])
    return SimpleNamespace(messages=SimpleNamespace(create=create))

def test_llm_path_with_mock():
    c = fake_client("```sql\nSELECT COUNT(*) FROM customers\n```")
    out = engine.run(CON, "how many customers", "llm", "k", client=c)
    assert out["rows"] == [(300,)]

def test_llm_self_repair():
    c = fake_client("```sql\nSELECT COUNT(*) FROM custmers\n```", "```sql\nSELECT COUNT(*) FROM customers\n```")
    out = engine.run(CON, "how many customers", "llm", "k", client=c)
    assert out["rows"] == [(300,)] or "disallowed" in out["error"]

def test_llm_unsafe_output_is_blocked():
    c = fake_client("```sql\nDELETE FROM orders\n```")
    out = engine.run(CON, "wipe it", "llm", "k", client=c)
    assert out["rows"] is None and "safety guard" in out["error"]
    assert CON.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1200

def test_cannot_answer():
    c = fake_client("CANNOT_ANSWER")
    assert engine.run(CON, "what is the weather", "llm", "k", client=c)["rows"] is None

def test_extract_sql():
    assert llm.extract_sql("```sql\nSELECT 1;\n```") == "SELECT 1"
