"""
app/ui.py
---------
Streamlit UI for the News Event Tracker.
Auto-routing uses local heuristics, while GraphRAG uses the provider configured
in settings.yaml for actual query generation.

Run:
    streamlit run app/ui.py
"""

import sys
from pathlib import Path
import streamlit as st

ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app.query import search, auto_route

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="News Event Tracker",
    page_icon="🗞️",
    layout="wide",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=DM+Sans:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'DM Serif Display', serif !important; }

.result-box {
    background: #f8f7f4;
    border-left: 4px solid #1a1a2e;
    border-radius: 0 8px 8px 0;
    padding: 20px 24px;
    margin-top: 12px;
    font-size: 15px;
    line-height: 1.8;
    color: #1a1a2e;
}
.meta-badge {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 500;
    margin-right: 8px;
}
.badge-local  { background: #e8f4fd; color: #1565c0; }
.badge-global { background: #e8f5e9; color: #1b5e20; }
.badge-auto   { background: #f3e5f5; color: #6a1b9a; }
.badge-level  { background: #fff3e0; color: #e65100; }
.tip-box {
    background: #fffbf0;
    border: 1px solid #ffe082;
    border-radius: 8px;
    padding: 10px 16px;
    font-size: 13px;
    color: #5d4037;
    margin-top: 8px;
}
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────

st.markdown("# 🗞️ News Event Tracker")
st.markdown("Powered by **Microsoft GraphRAG** — ask anything about your news knowledge graph.")
st.divider()

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("### ⚙️ Search settings")

    mode_option = st.radio(
        "Search mode",
        options=["auto", "local", "global"],
        format_func=lambda x: {
            "auto":   "🤖 Auto — smart routing",
            "local":  "🔍 Local — specific entities",
            "global": "🌐 Global — broad themes",
        }[x]
    )

    if mode_option != "auto":
        community_level = st.slider(
            "Community level", min_value=0, max_value=4, value=2,
            help="0=broad clusters, 4=fine-grained. Ignored in Auto mode."
        )
    else:
        st.info("Community level is auto-detected in Auto mode.")
        community_level = 2

    st.divider()
    st.markdown("### 💡 Example queries")

    examples = {
        "local": [
            "Who is connected to the Ukraine conflict?",
            "What is Sam Altman linked to?",
            "How are the Fed and inflation related?",
        ],
        "global": [
            "What are the biggest geopolitical themes?",
            "Summarize major AI developments.",
            "Which topics dominated the news?",
        ],
    }

    show = "global" if mode_option == "global" else "local"
    for ex in examples[show]:
        if st.button(ex, key=ex, use_container_width=True):
            st.session_state["prefill"] = ex

    st.divider()
    st.markdown(
        "<div style='font-size:12px;color:#888'>Built with Microsoft GraphRAG</div>",
        unsafe_allow_html=True
    )

# ── Query input ───────────────────────────────────────────────────────────────

col1, col2 = st.columns([4, 1])
with col1:
    query = st.text_input(
        "Your question",
        value=st.session_state.get("prefill", ""),
        placeholder="e.g. What are the biggest themes in the news this week?",
        label_visibility="collapsed",
    )
with col2:
    clicked = st.button("Search →", type="primary", use_container_width=True)

# Tip box
tips = {
    "auto":   "🤖 <b>Auto mode</b>: lightweight local routing picks the best search type + community level.",
    "local":  "🔍 <b>Local</b>: best for specific people, orgs, events, or relationships.",
    "global": "🌐 <b>Global</b>: best for themes, trends, overviews, or patterns across all articles.",
}
st.markdown(f"<div class='tip-box'>{tips[mode_option]}</div>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

# ── Search ────────────────────────────────────────────────────────────────────

if clicked and query.strip():
    st.session_state.pop("prefill", None)

    with st.spinner("Searching the knowledge graph..."):
        try:
            if mode_option == "auto":
                with st.spinner("🤖 Auto-routing..."):
                    detected_mode, detected_level = auto_route(query)
            else:
                detected_mode  = mode_option
                detected_level = community_level

            result = search(query, detected_mode, detected_level)

            # Show result badges
            mode_class = f"badge-{detected_mode}"
            auto_badge = "<span class='meta-badge badge-auto'>🤖 Auto-detected</span>" if mode_option == "auto" else ""
            st.markdown(
                f"{auto_badge}"
                f"<span class='meta-badge {mode_class}'>{'🔍 Local' if detected_mode == 'local' else '🌐 Global'} search</span>"
                f"<span class='meta-badge badge-level'>Level {detected_level}</span>",
                unsafe_allow_html=True
            )

            st.markdown(f"<div class='result-box'>{result}</div>", unsafe_allow_html=True)

            # Save to history
            if "history" not in st.session_state:
                st.session_state["history"] = []
            st.session_state["history"].insert(0, {
                "query": query,
                "mode": detected_mode,
                "level": detected_level,
                "result": result,
                "auto": mode_option == "auto",
            })

        except FileNotFoundError:
            st.error("GraphRAG output not found. Run indexing first:\n```\ngraphrag index --root .\n```")
        except Exception as e:
            st.error(f"Search failed: {e}")

elif clicked:
    st.warning("Please enter a question.")

# ── History ───────────────────────────────────────────────────────────────────

if st.session_state.get("history"):
    st.divider()
    st.markdown("### 📋 Recent queries")
    for item in st.session_state["history"][1:4]:
        label = f"{'🤖 ' if item['auto'] else ''}{'Local' if item['mode'] == 'local' else 'Global'} | Level {item['level']}: {item['query'][:60]}..."
        with st.expander(label):
            st.markdown(f"<div class='result-box'>{item['result']}</div>", unsafe_allow_html=True)
