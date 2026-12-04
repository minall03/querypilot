"""LLM mode: schema-aware prompt, SQL extraction and one self-repair attempt. The API key is supplied by the user at runtime and never stored."""
import re
from .db import SCHEMA, BUSINESS_RULES

SYSTEM = f"""You translate questions into a single SQLite SELECT query.
Schema:
{SCHEMA}
Business rules:
{BUSINESS_RULES}
Rules: output only one SQL query inside a ```sql block. SELECT only. Use only the tables above. If the question cannot be answered from this schema, output exactly: CANNOT_ANSWER"""

MODEL = "claude-sonnet-5-5"


def extract_sql(text: str):
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.S | re.I)
    s = (m.group(1) if m else text).strip()
    return None if "CANNOT_ANSWER" in s else s.rstrip(";")


def generate(question: str, api_key: str, error: str = "", previous_sql: str = "", client=None):
    if client is None:
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
    content = question if not error else f"{question}\n\nYour previous query:\n{previous_sql}\nfailed with: {error}\nReturn a corrected query."
    msg = client.messages.create(model=MODEL, max_tokens=600, system=SYSTEM, messages=[{"role": "user", "content": content}])
    return extract_sql("".join(b.text for b in msg.content if getattr(b, "text", None)))
