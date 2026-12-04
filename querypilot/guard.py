"""Safety guard: only a single read-only SELECT over allow-listed tables is ever executed."""
import sqlglot
from sqlglot import exp
from .db import TABLES

FORBIDDEN = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter, exp.Command, exp.Pragma, exp.Attach, exp.Merge, exp.TruncateTable)


def validate(sql: str, limit: int = 100):
    """Return (ok, reason, safe_sql)."""
    try:
        stmts = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
    except Exception as e:
        return False, f"Could not parse SQL: {e}", ""
    if len(stmts) != 1:
        return False, "Exactly one statement is allowed.", ""
    tree = stmts[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.Subquery)):
        return False, "Only SELECT queries are allowed.", ""
    if any(tree.find(f) for f in FORBIDDEN):
        return False, "Write or schema-changing statements are blocked.", ""
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    used = {t.name.lower() for t in tree.find_all(exp.Table)}
    bad = used - TABLES - ctes
    if bad:
        return False, f"Unknown or disallowed table(s): {', '.join(sorted(bad))}", ""
    if not tree.args.get("limit") and isinstance(tree, exp.Select):
        tree = tree.limit(limit)
    return True, "ok", tree.sql(dialect="sqlite")
