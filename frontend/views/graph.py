"""
Graph View — Obsidian-style semantic document graph using PyVis.
"""

import html
import json
import httpx
import streamlit as st
import streamlit.components.v1 as components
from pyvis.network import Network


DEFAULT_THRESHOLD = 0.65


def _short_label(filename: str, max_len: int = 32) -> str:
    name = filename.rsplit(".", 1)[0] if "." in filename else filename
    return name if len(name) <= max_len else name[:max_len - 1] + "…"


def _build_pyvis(nodes: list, edges: list, threshold: float) -> str:
    net = Network(
        height="620px",
        width="100%",
        bgcolor="#0d0f14",
        font_color="#e8eaf6",
        directed=False,
    )
    net.barnes_hut(
        gravity=-6000,
        central_gravity=0.25,
        spring_length=200,
        spring_strength=0.04,
        damping=0.09,
    )

    max_chunks = max((n["chunk_count"] for n in nodes), default=1)
    for node in nodes:
        size = 20 + 30 * (node["chunk_count"] / max_chunks)
        label = _short_label(node["label"])
        date_str = node["created_at"][:10] if node["created_at"] else "unknown"
        title = (
            f"<div style='font-family:Inter,sans-serif;padding:8px 12px;"
            f"background:#1a1d27;border:1px solid #7c6af5;border-radius:8px;"
            f"color:#e8eaf6;font-size:13px;max-width:240px;'>"
            f"<b style='color:#9d8ff7'>{html.escape(node['label'])}</b><br>"
            f"<span style='color:#8b8fa8;font-size:11px;'>{node['chunk_count']} chunks &nbsp;·&nbsp; {date_str}</span>"
            f"</div>"
        )
        net.add_node(
            node["id"],
            label=label,
            title=title,
            size=size,
            color={
                "background": "#3d3580",
                "border": "#7c6af5",
                "highlight": {"background": "#7c6af5", "border": "#50e3c2"},
                "hover": {"background": "#5a4db8", "border": "#50e3c2"},
            },
            font={"color": "#c8cce8", "size": 12, "face": "Inter, sans-serif", "strokeWidth": 0},
            borderWidth=2,
            borderWidthSelected=3,
            shadow={"enabled": True, "color": "#7c6af560", "size": 12},
        )

    doc_ids = {n["id"] for n in nodes}
    for edge in edges:
        if edge["source"] not in doc_ids or edge["target"] not in doc_ids:
            continue
        if edge["weight"] < threshold:
            continue
        width = 1.5 + 5 * edge["weight"]
        alpha = int(80 + 160 * edge["weight"])
        color = f"rgba(124,106,245,{alpha/255:.2f})"
        net.add_edge(
            edge["source"],
            edge["target"],
            value=width,
            title=f"<span style='font-family:Inter,sans-serif;font-size:12px;color:#e8eaf6;"
                  f"background:#1a1d27;padding:4px 8px;border-radius:4px;'>"
                  f"Similarity: <b style='color:#50e3c2'>{edge['weight']:.3f}</b></span>",
            color={"color": color, "highlight": "#50e3c2", "hover": "#50e3c2"},
            smooth={"type": "dynamic"},
        )

    net.set_options(json.dumps({
        "interaction": {
            "hover": True,
            "tooltipDelay": 80,
            "hideEdgesOnDrag": True,
            "navigationButtons": False,
            "keyboard": {"enabled": True},
        },
        "physics": {
            "enabled": True,
            "stabilization": {"iterations": 150, "fit": True},
            "barnesHut": {"avoidOverlap": 0.3},
        },
        "nodes": {"shape": "dot"},
    }))

    return net.generate_html()


def render(api_url: str) -> None:
    st.markdown(
        '<div style="padding:8px 0 20px;">'
        '<div style="font-size:26px;font-weight:700;color:#e8eaf6;letter-spacing:-0.5px;">🕸️ Knowledge Graph</div>'
        '<div style="font-size:13px;color:#8b8fa8;margin-top:4px;">Semantic connections between your research documents — drag, zoom, hover to explore</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Controls ──────────────────────────────────────────────────────────────
    col_thresh, col_gap, col_refresh = st.columns([3, 1, 1])
    with col_thresh:
        threshold = st.slider(
            "Edge similarity threshold",
            min_value=0.50,
            max_value=0.95,
            value=DEFAULT_THRESHOLD,
            step=0.01,
            format="%.2f",
            help="Only show edges where semantic similarity exceeds this value",
        )
    with col_refresh:
        st.markdown("<div style='margin-top:28px;'></div>", unsafe_allow_html=True)
        refresh = st.button("⟳  Refresh", use_container_width=True)

    # ── Fetch ─────────────────────────────────────────────────────────────────
    cache_key = f"graph_data_{api_url}"
    if refresh or cache_key not in st.session_state:
        with st.spinner("Loading graph data…"):
            try:
                r = httpx.get(f"{api_url}/graph", timeout=10)
                r.raise_for_status()
                st.session_state[cache_key] = r.json()
            except Exception as e:
                st.error(f"Cannot reach backend at {api_url} — is uvicorn running?  ({e})")
                return

    data = st.session_state[cache_key]
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])

    if not nodes:
        st.info("No documents indexed yet. Head to **Upload** to add some PDFs.")
        return

    # ── Metrics strip ─────────────────────────────────────────────────────────
    visible_edges = [e for e in edges if e["weight"] >= threshold]
    avg_sim = sum(e["weight"] for e in visible_edges) / max(len(visible_edges), 1)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Documents", len(nodes))
    c2.metric("Visible edges", len(visible_edges))
    c3.metric("Total edges", len(edges))
    c4.metric("Avg similarity", f"{avg_sim:.2f}")

    # ── Graph canvas ──────────────────────────────────────────────────────────
    if not visible_edges:
        st.markdown(
            '<div style="background:#1a1208;border:1px solid #f5a623;border-radius:8px;padding:12px 16px;'
            'font-size:13px;color:#f5a623;margin:8px 0;">No edges above this threshold. '
            'Try lowering it below <b>0.65</b>.</div>',
            unsafe_allow_html=True,
        )

    graph_html = _build_pyvis(nodes, edges, threshold)
    components.html(graph_html, height=640, scrolling=False)

    st.markdown(
        '<div style="font-size:11px;color:#565870;text-align:center;margin-top:4px;">'
        'Scroll to zoom · Drag to pan · Hover node for details</div>',
        unsafe_allow_html=True,
    )

    # ── Connected documents table ──────────────────────────────────────────────
    if visible_edges:
        st.markdown('<div class="section-header" style="margin-top:24px;">Connected documents</div>', unsafe_allow_html=True)
        doc_label = {n["id"]: _short_label(n["label"]) for n in nodes}
        rows = [
            {
                "Document A": doc_label.get(e["source"], e["source"]),
                "Document B": doc_label.get(e["target"], e["target"]),
                "Similarity": round(e["weight"], 3),
            }
            for e in sorted(visible_edges, key=lambda x: -x["weight"])
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)
