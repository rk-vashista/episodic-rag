"""
EpisodicRAG — Streamlit Frontend
Obsidian-inspired dark research memory interface.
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

:root {
    --bg-primary:    #0d0f14;
    --bg-secondary:  #13161e;
    --bg-card:       #1a1d27;
    --bg-hover:      #202433;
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

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--bg-secondary) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { color: var(--text-primary) !important; }
[data-testid="stSidebar"] .stButton > button {
    background: transparent !important;
    color: var(--text-secondary) !important;
    border: none !important;
    border-radius: 6px !important;
    text-align: left !important;
    width: 100% !important;
    padding: 9px 12px !important;
    font-size: 14px !important;
    font-weight: 400 !important;
    transition: background 0.15s, color 0.15s !important;
    box-shadow: none !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: var(--bg-hover) !important;
    color: var(--text-primary) !important;
    transform: none !important;
    opacity: 1 !important;
}
.nav-active > .stButton > button {
    background: #1f1d3a !important;
    color: var(--accent) !important;
    border-left: 3px solid var(--accent) !important;
    padding-left: 9px !important;
}

/* ── Cards ── */
.memory-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 18px 20px;
    margin-bottom: 14px;
    transition: border-color 0.2s, box-shadow 0.2s;
}
.memory-card:hover {
    border-color: var(--accent);
    box-shadow: 0 0 18px var(--accent-glow);
}

/* ── Score bars ── */
.score-bar-wrap { margin: 4px 0; }
.score-label {
    font-size: 11px; color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
    display: inline-block; width: 80px;
}
.score-track {
    display: inline-block; background: #1e2130;
    border-radius: 4px; width: 160px; height: 7px;
    vertical-align: middle; overflow: hidden;
}
.score-fill-semantic   { background: var(--accent);  height:100%; border-radius:4px; }
.score-fill-temporal   { background: var(--accent-2); height:100%; border-radius:4px; }
.score-fill-continuity { background: var(--accent-3); height:100%; border-radius:4px; }
.score-fill-final      { background: linear-gradient(90deg, var(--accent), var(--accent-2)); height:100%; border-radius:4px; }
.score-val {
    font-size: 11px; color: var(--text-secondary);
    font-family: 'JetBrains Mono', monospace;
    display: inline-block; margin-left: 8px;
}

/* ── Badges ── */
.badge {
    display: inline-block; padding: 2px 10px;
    border-radius: 20px; font-size: 11px; font-weight: 600; margin-right: 6px;
}
.badge-doc   { background: #1e2a4a; color: #6b9cf4; border: 1px solid #2a3d6a; }
.badge-date  { background: #1e2e2a; color: var(--accent-2); border: 1px solid #1e3d36; }
.badge-score { background: #2a1e3d; color: var(--accent); border: 1px solid #3d2a5a; }

/* ── LLM box ── */
.llm-box {
    background: linear-gradient(135deg, #12182b, #1a1230);
    border: 1px solid var(--accent); border-radius: 12px;
    padding: 22px; margin: 14px 0;
    box-shadow: 0 0 28px var(--accent-glow);
}
.llm-box p { color: var(--text-primary); line-height: 1.7; }

/* ── Misc ── */
.section-header {
    font-size: 11px; font-weight: 600; color: var(--text-muted);
    text-transform: uppercase; letter-spacing: 1.8px;
    margin: 20px 0 10px; padding-bottom: 6px;
    border-bottom: 1px solid var(--border);
}
.hero { text-align: center; padding: 32px 0 20px; }
.hero h1 {
    font-size: 38px; font-weight: 700;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin-bottom: 8px;
}
.hero p { color: var(--text-secondary); font-size: 15px; max-width: 560px; margin: 0 auto; }
.related-tag {
    display: inline-block; background: #1e2a1e;
    color: var(--accent-2); border: 1px solid #2a4a2a;
    border-radius: 6px; padding: 2px 8px;
    font-size: 10px; font-weight: 600; margin-bottom: 8px;
}
hr { border-color: var(--border) !important; }

/* ── Inputs ── */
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

/* ── Main action buttons ── */
.stButton > button {
    background: linear-gradient(135deg, var(--accent), #5b4de0) !important;
    color: white !important; border: none !important;
    border-radius: 8px !important; font-weight: 600 !important;
    padding: 10px 22px !important;
    transition: opacity 0.2s, transform 0.1s !important;
}
.stButton > button:hover { opacity: 0.9 !important; transform: translateY(-1px) !important; }

/* ── Sliders / Expanders / Metrics ── */
.stSlider > div > div > div { background: var(--accent) !important; }
.streamlit-expanderHeader {
    background: var(--bg-card) !important;
    color: var(--text-primary) !important; border-radius: 8px !important;
}
[data-testid="metric-container"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important; padding: 14px !important;
}

/* ── Upload zone ── */
[data-testid="stFileUploader"] {
    background: var(--bg-card) !important;
    border: 2px dashed var(--border-light) !important; border-radius: 12px !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: var(--bg-secondary); }
::-webkit-scrollbar-thumb { background: var(--border-light); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }

/* Hide Streamlit default nav elements */
[data-testid="stSidebarNavItems"] { display: none !important; }
section[data-testid="stSidebarNav"] { display: none !important; }
</style>
""", unsafe_allow_html=True)

# ── Session state defaults ─────────────────────────────────────────────────────
if "page" not in st.session_state:
    st.session_state.page = "Graph"

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    # Logo
    st.markdown(
        '<div style="padding:16px 4px 20px;">'
        '<div style="font-size:22px;font-weight:700;background:linear-gradient(135deg,#7c6af5,#50e3c2);'
        '-webkit-background-clip:text;-webkit-text-fill-color:transparent;letter-spacing:-0.5px;">🧠 EpisodicRAG</div>'
        '<div style="font-size:10px;color:#565870;margin-top:3px;letter-spacing:1.2px;">TEMPORAL SEMANTIC MEMORY</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-header">Navigation</div>', unsafe_allow_html=True)

    # Nav items — styled buttons that update session state
    NAV = [
        ("🕸️", "Graph",          "Semantic knowledge graph"),
        ("🔍", "Search",         "Query your research"),
        ("📤", "Upload",         "Add documents"),
        ("🗂️", "Knowledge Base", "Browse timeline"),
    ]

    for icon, label, tooltip in NAV:
        active = st.session_state.page == label
        container = st.container()
        if active:
            container.markdown('<div class="nav-active">', unsafe_allow_html=True)
        btn_label = f"{icon}  {label}"
        if container.button(btn_label, key=f"nav_{label}", help=tooltip, use_container_width=True):
            st.session_state.page = label
            st.rerun()
        if active:
            container.markdown("</div>", unsafe_allow_html=True)

    st.markdown("---")

    # Backend URL
    api_url = st.text_input(
        "Backend URL",
        value="http://localhost:8000",
        key="api_url",
        label_visibility="collapsed",
        placeholder="http://localhost:8000",
    )

    # Live stats
    try:
        import httpx as _httpx
        docs_r = _httpx.get(f"{api_url}/documents", timeout=3)
        if docs_r.status_code == 200:
            _docs = docs_r.json()
            _total_chunks = sum(d["chunk_count"] for d in _docs)
            st.markdown(
                f'<div style="background:#0f1118;border:1px solid #2a2d3e;border-radius:8px;padding:12px;margin:10px 0;">'
                f'<div class="section-header" style="margin-top:0;">Knowledge Base</div>'
                f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
                f'<span style="color:#8b8fa8;font-size:12px;">Documents</span>'
                f'<span style="color:#7c6af5;font-weight:700;font-size:14px;">{len(_docs)}</span>'
                f'</div>'
                f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                f'<span style="color:#8b8fa8;font-size:12px;">Chunks</span>'
                f'<span style="color:#50e3c2;font-weight:700;font-size:14px;">{_total_chunks:,}</span>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
    except Exception:
        st.markdown(
            '<div style="background:#1a0f0f;border:1px solid #3d2a2a;border-radius:8px;padding:10px;'
            'font-size:12px;color:#f44336;">Backend offline</div>',
            unsafe_allow_html=True,
        )

    # Recent queries
    try:
        hist_r = _httpx.get(f"{api_url}/history?limit=5", timeout=3)
        if hist_r.status_code == 200:
            _hist = hist_r.json()
            if _hist:
                st.markdown('<div class="section-header">Recent searches</div>', unsafe_allow_html=True)
                for h in _hist:
                    q = h["query"]
                    label = q if len(q) <= 26 else q[:24] + "…"
                    st.markdown(
                        f'<div style="padding:5px 4px;font-size:12px;color:#8b8fa8;'
                        f'border-bottom:1px solid #1e2130;" title="{q}">💬 {label}</div>',
                        unsafe_allow_html=True,
                    )
    except Exception:
        pass


# ── Page routing ──────────────────────────────────────────────────────────────
page = st.session_state.page

if page == "Graph":
    from views import graph as _page
    _page.render(api_url)
elif page == "Search":
    from views import search as _page
    _page.render(api_url)
elif page == "Upload":
    from views import upload as _page
    _page.render(api_url)
elif page == "Knowledge Base":
    from views import memory_browser as _page
    _page.render(api_url)
