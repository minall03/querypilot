import json
from pathlib import Path
import pandas as pd
import streamlit as st
from querypilot import db, engine

ROOT = Path(__file__).parent
st.set_page_config(page_title="QueryPilot", page_icon="🧭", layout="centered")
st.markdown("""<style>.block-container{max-width:860px;padding-top:2rem}
.pill{display:inline-block;padding:2px 10px;border-radius:99px;background:#1E2A44;color:#2DD4BF;font-size:.78rem;margin-right:6px}
.sub{color:#8B95AD}</style>""", unsafe_allow_html=True)

@st.cache_resource
def get_con():
    return db.build()

con = get_con()
bench = json.load(open(ROOT / "eval" / "results_baseline.json"))["summary"]

with st.sidebar:
    st.header("Mode")
    mode = st.radio("How should SQL be written?", ["Rule-based baseline", "LLM (bring your own key)"], index=0)
    key = ""
    if mode.startswith("LLM"):
        key = st.text_input("Anthropic API key", type="password", help="Used only for this session. Never stored or logged.")
        if not key:
            st.info("Paste a key to enable LLM mode. Baseline mode works without one.")
    st.divider()
    st.subheader("Database")
    st.code(db.SCHEMA.strip(), language="text")
    st.caption("Synthetic shop data: 300 customers, 1,200 orders.")

st.markdown('<span class="pill">Text-to-SQL</span><span class="pill">Safety guard</span><span class="pill">Benchmarked</span>', unsafe_allow_html=True)
st.title("QueryPilot")
st.markdown('<p class="sub">Ask a question about the shop in plain English. Every query passes a read-only safety guard before it runs.</p>', unsafe_allow_html=True)

examples = ["Top 5 products by revenue", "Revenue by category", "Customers by country", "Orders by status", "What is the average order value?"]
cols = st.columns(len(examples))
picked = None
for c, e in zip(cols, examples):
    if c.button(e, use_container_width=False):
        picked = e

if "history" not in st.session_state:
    st.session_state.history = []
q = st.chat_input("Ask about customers, products or orders...") or picked

if q:
    use_llm = mode.startswith("LLM")
    if use_llm and not key:
        out = {"sql": "", "error": "LLM mode needs an API key in the sidebar.", "rows": None, "cols": []}
    else:
        try:
            out = engine.run(con, q, "llm" if use_llm else "baseline", key)
        except Exception as e:
            out = {"sql": "", "error": f"LLM call failed: {type(e).__name__}", "rows": None, "cols": []}
    st.session_state.history.append((q, out))

for q_, out in st.session_state.history[-6:][::-1]:
    with st.chat_message("user"):
        st.write(q_)
    with st.chat_message("assistant"):
        if out["error"]:
            st.warning(out["error"])
        if out["sql"]:
            st.code(out["sql"], language="sql")
        if out["rows"] is not None:
            st.dataframe(pd.DataFrame(out["rows"], columns=out["cols"]), hide_index=True, width="stretch")

with st.expander("How accurate is this? (benchmark on 24 questions)"):
    st.write(f"The rule-based baseline gets **{bench['overall']*100:.0f}%** of questions exactly right "
             f"(easy {bench['by_tier']['easy']*100:.0f}%, medium {bench['by_tier']['medium']*100:.0f}%, hard {bench['by_tier']['hard']*100:.0f}%) "
             "and refuses the rest instead of guessing. A wrong answer would count against it; it gave none.")
    st.write("LLM mode is scored with the same harness: `ANTHROPIC_API_KEY=... python eval/run_eval.py llm`. It was not run for this demo because the public app holds no key.")
