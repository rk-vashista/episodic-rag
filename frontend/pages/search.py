"""
Search page — episodic retrieval with Memory Echo and score breakdown.
"""

import html as _html
from datetime import datetime, timezone

import httpx
import streamlit as st


# ── Helpers ───────────────────────────────────────────────────────────────────

def _relative_time(dt_str: str) -> str:
    """Return a human-readable relative time string."""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        days = (datetime.now(tz=timezone.utc) - dt).days
        if days == 0:
            return "today"
        elif days == 1:
            return "yesterday"
        elif days < 7:
            return f"{days} days ago"
        elif days < 14:
            return "last week"
        elif days < 30:
            return f"{days // 7} weeks ago"
        else:
            return f"{days // 30} month{'s' if days >= 60 else ''} ago"
    except Exception:
        return dt_str[:10] if dt_str else "—"


def _keyword_overlap(q1: str, q2: str) -> int:
    stop = {"the", "a", "an", "in", "of", "and", "or", "for", "to", "is", "are", "what", "how"}
    w1 = {w.lower() for w in q1.split() if len(w) > 2 and w.lower() not in stop}
    w2 = {w.lower() for w in q2.split() if len(w) > 2 and w.lower() not in stop}
    return len(w1 & w2)


def _score_bar_html(label: str, value: float, bar_class: str) -> str:
    pct = int(value * 100)
    return (
        f'<div class="score-bar-wrap">'
        f'<span class="score-label">{label}</span>'
        f'<span class="score-track"><div class="{bar_class}" style="width:{pct}%"></div></span>'
        f'<span class="score-val">{value:.3f}</span>'
        f'</div>'
    )


def _render_memory_card(result: dict, index: int, is_related: bool = False):
    scores = result["scores"]
    doc_name = _html.escape(result.get("filename") or result.get("document_id", "")[:12])
    rel_time = _relative_time(result.get("created_at", ""))
    # Escape content — PDFs often contain raw < > characters that break HTML structure
    content = _html.escape(result["content"])
    related_tag = '<span class="related-tag">↗ RELATED MEMORY</span>' if is_related else ""

    bars = (
        _score_bar_html("Semantic",   scores["semantic"],   "score-fill-semantic")
        + _score_bar_html("Temporal",   scores["temporal"],   "score-fill-temporal")
        + _score_bar_html("Continuity", scores["continuity"], "score-fill-continuity")
        + _score_bar_html("Final",      scores["final"],      "score-fill-final")
    )

    card_html = (
        f'<div class="memory-card">'
        f'{related_tag}'
        f'<div style="margin-bottom:12px;">'
        f'<span class="badge badge-doc">📄 {doc_name}</span>'
        f'<span class="badge badge-date">🕐 {rel_time}</span>'
        f'<span class="badge badge-score">⚡ {scores["final"]:.3f}</span>'
        f'<span style="font-size:11px;color:#565870;float:right;">chunk #{result["chunk_index"]}</span>'
        f'</div>'
        f'<div style="font-size:14px;color:#c8cce8;line-height:1.7;margin-bottom:16px;">{content}</div>'
        f'{bars}'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def _render_memory_echo(query: str, api_url: str):
    """Show past queries related to the current search — the 'second brain' nudge."""
    try:
        hist_resp = httpx.get(f"{api_url}/history?limit=50", timeout=5)
        if hist_resp.status_code != 200:
            return
        history = hist_resp.json()
    except Exception:
        return

    # Filter to past queries with keyword overlap, exclude exact match and zero-result entries
    echoes = [
        h for h in history
        if h["query"].lower() != query.lower()
        and h["result_count"] > 0
        and _keyword_overlap(query, h["query"]) >= 1
    ][:5]

    if not echoes:
        return

    echo_rows = "".join(
        f'<div style="display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid #1e2130;">'
        f'<span style="color:#c8cce8;font-size:13px;">💬 {h["query"]}</span>'
        f'<div style="text-align:right;white-space:nowrap;margin-left:16px;">'
        f'<span style="color:#50e3c2;font-size:11px;">{_relative_time(h["created_at"])}</span>'
        f'<span style="color:#565870;font-size:11px;margin-left:8px;">{h["result_count"]} results</span>'
        f'</div></div>'
        for h in echoes
    )

    st.markdown(
        f'<div style="background:linear-gradient(135deg,#0f1a1a,#121e2a);border:1px solid #1e3d36;border-radius:12px;padding:20px;margin:16px 0;">'
        f'<div style="font-size:12px;font-weight:700;color:#50e3c2;letter-spacing:1.5px;text-transform:uppercase;margin-bottom:12px;">🔮 Memory Echo — You\'ve explored this before</div>'
        f'{echo_rows}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render(api_url: str):
    st.markdown(
        '<div class="hero">'
        '<h1>🧠 Episodic Memory Search</h1>'
        '<p>Search across your research knowledge using semantic similarity,<br>'
        'temporal relevance, and contextual continuity.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Query Input ───────────────────────────────────────────────────────────
    query = st.text_area(
        "Query",
        placeholder="e.g. attention mechanisms in transformers...",
        height=80,
        label_visibility="collapsed",
        key="search_query",
    )

    # ── Advanced Controls ─────────────────────────────────────────────────────
    with st.expander("⚙️ Retrieval Settings", expanded=False):
        col1, col2, col3 = st.columns(3)
        with col1:
            alpha = st.slider("α Semantic Weight", 0.0, 1.0, 0.6, 0.05,
                              help="Weight for vector similarity score")
        with col2:
            beta = st.slider("β Temporal Weight", 0.0, 1.0, 0.2, 0.05,
                             help="Weight for recency score (higher = prefer newer docs)")
        with col3:
            gamma = st.slider("γ Continuity Weight", 0.0, 1.0, 0.2, 0.05,
                              help="Weight for context continuity (higher = prefer clustered chunks)")

        col4, col5, col6 = st.columns(3)
        with col4:
            top_k = st.slider("Top K Results", 1, 20, 10)
        with col5:
            threshold = st.slider("Similarity Threshold", 0.0, 1.0, 0.3, 0.05)
        with col6:
            include_llm = st.toggle("AI Synthesis", value=True)

        # Optional document filter
        try:
            docs_resp = httpx.get(f"{api_url}/documents", timeout=5)
            if docs_resp.status_code == 200:
                docs = docs_resp.json()
                doc_options = {"All Documents": None}
                for d in docs:
                    label = d.get("filename") or d["document_id"][:16]
                    doc_options[label] = d["document_id"]
                selected_doc_label = st.selectbox("Filter by Document", list(doc_options.keys()))
                selected_doc_id = doc_options[selected_doc_label]
            else:
                selected_doc_id = None
        except Exception:
            selected_doc_id = None

    # ── Search Button ─────────────────────────────────────────────────────────
    col_btn, col_weight = st.columns([1, 3])
    with col_btn:
        search_clicked = st.button("🔍 Search Memories", use_container_width=True)
    with col_weight:
        total = alpha + beta + gamma
        if abs(total - 1.0) > 0.01:
            st.warning(f"⚠️ Weights sum to {total:.2f} (recommend they sum to 1.0)")

    # ── Results ───────────────────────────────────────────────────────────────
    if search_clicked:
        if not query.strip():
            st.error("Please enter a query.")
            return

        with st.spinner("⏳ Running episodic retrieval..."):
            try:
                resp = httpx.post(
                    f"{api_url}/search",
                    json={
                        "query": query,
                        "top_k": top_k,
                        "alpha": alpha,
                        "beta": beta,
                        "gamma": gamma,
                        "similarity_threshold": threshold,
                        "document_id": selected_doc_id,
                        "include_llm_response": include_llm,
                    },
                    timeout=60,
                )
                resp.raise_for_status()
                data = resp.json()
            except httpx.ConnectError:
                st.error(f"❌ Cannot connect to backend at {api_url}. Is the API running?")
                return
            except Exception as e:
                st.error(f"❌ Search failed: {e}")
                return

        results = data.get("results", [])
        related = data.get("related_memories", [])
        llm_resp = data.get("llm_response")

        # ── Memory Echo (proactive recall) ────────────────────────────────────
        _render_memory_echo(query, api_url)

        # ── Metrics ───────────────────────────────────────────────────────────
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Results Found", data.get("result_count", 0))
        c2.metric("Related Memories", len(related))
        weights = data.get("weights", {})
        c3.metric("α / β / γ", f"{weights.get('alpha',0):.1f} / {weights.get('beta',0):.1f} / {weights.get('gamma',0):.1f}")
        c4.metric("Threshold", f"{threshold:.2f}")

        # ── LLM synthesis ─────────────────────────────────────────────────────
        if include_llm and llm_resp:
            st.markdown('<div class="section-header">🤖 AI Synthesis</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="llm-box"><p>{llm_resp}</p></div>', unsafe_allow_html=True)

        # ── Primary results ───────────────────────────────────────────────────
        if results:
            st.markdown(f'<div class="section-header">📚 Retrieved Memories ({len(results)})</div>', unsafe_allow_html=True)
            for i, result in enumerate(results):
                _render_memory_card(result, i)
        else:
            st.info("No memories matched your query. Try lowering the similarity threshold or uploading more documents.")

        # ── Related memories ──────────────────────────────────────────────────
        if related:
            st.markdown(f'<div class="section-header">🔗 Related Memories ({len(related)})</div>', unsafe_allow_html=True)
            for i, result in enumerate(related):
                _render_memory_card(result, i, is_related=True)

    # ── Recent Queries (collapsed) ────────────────────────────────────────────
    with st.expander("🕐 Recent Queries", expanded=False):
        try:
            hist_resp = httpx.get(f"{api_url}/history?limit=15", timeout=5)
            if hist_resp.status_code == 200:
                history_items = hist_resp.json()
                if history_items:
                    for item in history_items:
                        rel = _relative_time(item["created_at"])
                        st.markdown(
                            f'<div style="padding:8px 0; border-bottom:1px solid #1e2130;">'
                            f'<span style="color:#50e3c2; font-size:11px;">{rel}</span>'
                            f'&nbsp;&nbsp;'
                            f'<span style="color:#c8cce8;">💬 {item["query"]}</span>'
                            f'&nbsp;&nbsp;'
                            f'<span style="color:#565870; font-size:11px;">({item["result_count"]} results)</span>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                else:
                    st.caption("No query history yet. Run your first search above.")
        except Exception:
            st.caption("Could not load history.")
