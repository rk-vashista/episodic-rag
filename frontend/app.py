"""
EpisodicRAG — Streamlit Frontend
Dark-mode research memory interface.
"""

import streamlit as st

st.set_page_config(
    page_title="EpisodicRAG",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Root ── */
:root {
    --bg-primary:    #0d0f14;
    --bg-secondary:  #13161e;
    --bg-card:       #1a1d27;
    --bg-hover:      #20243380;
    --border:        #2a2d3e;
    --border-light:  #363a52;
    --accent:        #7c6af5;
    --accent-glow:   #7c6af540;
    --accent-2:      #50e3c2;
    --accent-3:      #f5a623;
    --text-primary:  #e8eaf6;
    --text-secondary:#8b8fa8;
    --text-muted:    #565870;
    --success:       #4caf50;
    --warning:       #ff9800;
    --danger:        #f44336;
}

html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--bg-primary) !important;
    font-family: 'Inter', sans-serif;
    color: var(--text-primary);
}

[data-testid="stSidebar"] {
    background: var(--bg-secondary) !important;
    border-right: 1px solid var(--border) !important;
}

[data-testid="stSidebar"] * { color: var(--text-primary) !important; }

/* Cards */
.memory-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 16px;
    transition: border-color 0.2s, box-shadow 0.2s;
}
.memory-card:hover {
    border-color: var(--accent);
    box-shadow: 0 0 20px var(--accent-glow);
}

/* Score bar */
.score-bar-wrap { margin: 4px 0; }
.score-label {
    font-size: 11px;
    color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
    display: inline-block;
    width: 80px;
}
.score-track {
    display: inline-block;
    background: #1e2130;
    border-radius: 4px;
    width: 160px;
    height: 8px;
    vertical-align: middle;
    overflow: hidden;
}
.score-fill-semantic  { background: var(--accent); height: 100%; border-radius: 4px; }
.score-fill-temporal  { background: var(--accent-2); height: 100%; border-radius: 4px; }
.score-fill-continuity{ background: var(--accent-3); height: 100%; border-radius: 4px; }
.score-fill-final     { background: linear-gradient(90deg, var(--accent), var(--accent-2)); height: 100%; border-radius: 4px; }
.score-val {
    font-size: 11px;
    color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
    display: inline-block;
    margin-left: 8px;
}

/* Badges */
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
    margin-right: 6px;
}
.badge-doc  { background: #1e2a4a; color: #6b9cf4; border: 1px solid #2a3d6a; }
.badge-date { background: #1e2e2a; color: var(--accent-2); border: 1px solid #1e3d36; }
.badge-score{ background: #2a1e3d; color: var(--accent); border: 1px solid #3d2a5a; }

/* LLM response box */
.llm-box {
    background: linear-gradient(135deg, #12182b, #1a1230);
    border: 1px solid var(--accent);
    border-radius: 12px;
    padding: 24px;
    margin: 16px 0;
    box-shadow: 0 0 30px var(--accent-glow);
}
.llm-box p { color: var(--text-primary); line-height: 1.7; }

/* Section headers */
.section-header {
    font-size: 13px;
    font-weight: 600;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 1.5px;
    margin: 24px 0 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border);
}

/* Hero */
.hero {
    text-align: center;
    padding: 40px 0 24px;
}
.hero h1 {
    font-size: 42px;
    font-weight: 700;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 8px;
}
.hero p {
    color: var(--text-secondary);
    font-size: 16px;
    max-width: 600px;
    margin: 0 auto;
}

/* Inputs */
.stTextInput input, .stTextArea textarea {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-primary) !important;
    border-radius: 8px !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px var(--accent-glow) !important;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, var(--accent), #5b4de0) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 10px 24px !important;
    transition: opacity 0.2s, transform 0.1s !important;
}
.stButton > button:hover {
    opacity: 0.9 !important;
    transform: translateY(-1px) !important;
}

/* Sliders */
.stSlider > div > div > div { background: var(--accent) !important; }

/* Expander */
.streamlit-expanderHeader {
    background: var(--bg-card) !important;
    color: var(--text-primary) !important;
    border-radius: 8px !important;
}

/* Metrics */
[data-testid="metric-container"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    padding: 16px !important;
}

/* Related memory tag */
.related-tag {
    display: inline-block;
    background: #1e2a1e;
    color: var(--accent-2);
    border: 1px solid #2a4a2a;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 10px;
    font-weight: 600;
    margin-bottom: 8px;
}

/* Divider */
hr { border-color: var(--border) !important; }

/* Upload zone */
[data-testid="stFileUploader"] {
    background: var(--bg-card) !important;
    border: 2px dashed var(--border-light) !important;
    border-radius: 12px !important;
}

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: var(--bg-secondary); }
::-webkit-scrollbar-thumb { background: var(--border-light); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 8px 0 20px;">
        <div style="font-size:26px; font-weight:700; background: linear-gradient(135deg, #7c6af5, #50e3c2);
             -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            🧠 EpisodicRAG
        </div>
        <div style="font-size:11px; color:#565870; margin-top:4px; letter-spacing:1px;">
            TEMPORAL SEMANTIC MEMORY
        </div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navigate",
        ["🔍 Search", "📤 Upload", "🗂️ Knowledge Base"],
        label_visibility="collapsed",
    )

    st.markdown("---")

    # Live knowledge base stats
    api_url = st.text_input(
        "Backend URL",
        value="http://localhost:8000",
        key="api_url",
        label_visibility="collapsed",
    )

    try:
        import httpx as _httpx
        docs_r = _httpx.get(f"{api_url}/documents", timeout=3)
        if docs_r.status_code == 200:
            _docs = docs_r.json()
            _total_chunks = sum(d["chunk_count"] for d in _docs)
            st.markdown(f"""
            <div style="background:#13161e; border:1px solid #2a2d3e; border-radius:8px; padding:12px; margin:8px 0;">
                <div style="font-size:10px; color:#565870; letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;">Knowledge Base</div>
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                    <span style="color:#8b8fa8; font-size:12px;">Documents</span>
                    <span style="color:#7c6af5; font-weight:700; font-size:13px;">{len(_docs)}</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                    <span style="color:#8b8fa8; font-size:12px;">Memory chunks</span>
                    <span style="color:#50e3c2; font-weight:700; font-size:13px;">{_total_chunks:,}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
    except Exception:
        pass

    # Recent queries
    try:
        hist_r = _httpx.get(f"{api_url}/history?limit=5", timeout=3)
        if hist_r.status_code == 200:
            _hist = hist_r.json()
            if _hist:
                st.markdown("""
                <div style="font-size:10px; color:#565870; letter-spacing:1px; text-transform:uppercase;
                            margin: 12px 0 6px; padding-top:8px; border-top:1px solid #2a2d3e;">
                    Recent Searches
                </div>
                """, unsafe_allow_html=True)
                for h in _hist:
                    q = h["query"]
                    label = q if len(q) <= 28 else q[:26] + "…"
                    color = "#c8cce8" if h["result_count"] > 0 else "#565870"
                    st.markdown(
                        f'<div style="padding:4px 0; font-size:12px; color:{color}; '
                        f'border-bottom:1px solid #1e2130; cursor:default;" title="{q}">'
                        f'💬 {label}</div>',
                        unsafe_allow_html=True,
                    )
    except Exception:
        pass

    st.markdown("""
    <div style="font-size:10px; color:#565870; margin-top:16px; padding-top:8px;
                border-top:1px solid #1e2130; letter-spacing:0.5px;">
        Backend: <code style="color:#7c6af5;">localhost:8000</code>
    </div>
    """, unsafe_allow_html=True)


# ── Page Routing ──────────────────────────────────────────────────────────────
if page == "🔍 Search":
    from pages import search as search_page
    search_page.render(api_url)
elif page == "📤 Upload":
    from pages import upload as upload_page
    upload_page.render(api_url)
elif page == "🗂️ Knowledge Base":
    from pages import memory_browser as memory_page
    memory_page.render(api_url)
