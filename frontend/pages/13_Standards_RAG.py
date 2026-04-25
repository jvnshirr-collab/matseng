"""Standards RAG — semantic search and Q&A across 403 clauses."""
from __future__ import annotations
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_FRONTEND = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_FRONTEND)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st
import pandas as pd

from core.rag_standards import (
    STANDARDS_KB, search_standards, ask,
)

st.title("Standards RAG (ASME / API / NACE / BS / ISO)")

tabs = st.tabs(["Search", "Ask (QA)", "Browse by standard", "Browse by category"])

# ── Search ───────────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Semantic search")
    q = st.text_input("Query", "minimum thickness shell")
    k = st.slider("Top-K", 1, 20, 5)
    if st.button("Search"):
        try:
            res = search_standards(q, top_k=k)
            for hit in res:
                with st.expander(f"{hit.get('score', 0):.3f} — {hit.get('standard')} {hit.get('clause')} — {hit.get('title')}"):
                    st.write(hit.get("text", ""))
                    if hit.get("formula"):
                        st.code(hit["formula"])
                    st.caption(f"Keywords: {', '.join(hit.get('keywords', []))}")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Ask ──────────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Ask a question")
    q = st.text_input("Question",
                      "What is the minimum allowable thickness for a pressure vessel shell?",
                      key="qa_q")
    if st.button("Ask", key="qa_btn"):
        try:
            r = ask(q)
            st.markdown("### Answer")
            st.write(r.get("answer", "—"))
            st.markdown("### Sources")
            for s in r.get("sources", []):
                with st.expander(f"{s.get('standard')} {s.get('clause')} — {s.get('title')}"):
                    st.write(s.get("text", ""))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Browse by standard ───────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Browse by standard")
    standards = sorted({c.standard for c in STANDARDS_KB})
    sel = st.multiselect("Standards", standards, default=standards[:1])
    rows = []
    for c in STANDARDS_KB:
        if sel and c.standard not in sel:
            continue
        rows.append({
            "Standard": c.standard, "Clause": c.clause, "Title": c.title,
            "Category": c.category,
            "Keywords": ", ".join(c.keywords),
            "Text": c.text,
        })
    st.caption(f"{len(rows)} of {len(STANDARDS_KB)} chunks")
    st.dataframe(pd.DataFrame(rows), use_container_width=True, height=500)

# ── Browse by category ───────────────────────────────────────────────────
with tabs[3]:
    st.subheader("Browse by category")
    cats = sorted({c.category for c in STANDARDS_KB if c.category})
    cat = st.selectbox("Category", cats)
    rows = []
    for c in STANDARDS_KB:
        if c.category != cat:
            continue
        rows.append({
            "Standard": c.standard, "Clause": c.clause, "Title": c.title,
            "Text": c.text,
        })
    st.caption(f"{len(rows)} chunks in '{cat}'")
    st.dataframe(pd.DataFrame(rows), use_container_width=True, height=500)
