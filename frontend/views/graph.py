"""
Graph View — Obsidian-style D3.js knowledge graph.
"""

import json
import html as _html
import httpx
import streamlit as st
import streamlit.components.v1 as components

DEFAULT_THRESHOLD = 0.65


def _short_label(filename: str, max_len: int = 28) -> str:
    name = filename.rsplit(".", 1)[0] if "." in filename else filename
    return name if len(name) <= max_len else name[:max_len - 1] + "…"


def _build_d3_html(nodes: list, edges: list, threshold: float) -> str:
    # Prep data for JS
    js_nodes = [
        {
            "id": n["id"],
            "label": _short_label(n["label"]),
            "full_label": n["label"],
            "chunk_count": n["chunk_count"],
            "created_at": (n["created_at"] or "")[:10],
        }
        for n in nodes
    ]
    js_links = [
        {"source": e["source"], "target": e["target"], "weight": e["weight"]}
        for e in edges
        if e["weight"] >= threshold
    ]

    nodes_json = json.dumps(js_nodes)
    links_json = json.dumps(js_links)

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #0d0f14;
    overflow: hidden;
    font-family: 'Inter', -apple-system, sans-serif;
  }}
  svg {{ display: block; }}
  .link {{
    stroke-linecap: round;
    fill: none;
    pointer-events: none;
  }}
  .node-circle {{
    cursor: pointer;
    transition: r 0.15s;
  }}
  .node-label {{
    pointer-events: none;
    user-select: none;
  }}
  #tooltip {{
    position: fixed;
    background: #1a1d27;
    border: 1px solid #7c6af5;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 12px;
    color: #e8eaf6;
    pointer-events: none;
    opacity: 0;
    transition: opacity 0.15s;
    max-width: 240px;
    z-index: 100;
    box-shadow: 0 0 20px #7c6af540;
  }}
  #tooltip .tt-title {{ font-weight: 600; color: #9d8ff7; margin-bottom: 4px; word-break: break-word; }}
  #tooltip .tt-meta  {{ color: #8b8fa8; font-size: 11px; margin-top: 2px; }}
  #controls {{
    position: fixed;
    top: 12px;
    right: 14px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    z-index: 50;
  }}
  .ctrl-btn {{
    background: #1a1d27;
    border: 1px solid #2a2d3e;
    border-radius: 6px;
    color: #8b8fa8;
    font-size: 16px;
    width: 32px;
    height: 32px;
    cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    transition: background 0.15s, color 0.15s;
  }}
  .ctrl-btn:hover {{ background: #2a2d3e; color: #e8eaf6; }}
  #legend {{
    position: fixed;
    bottom: 14px;
    left: 14px;
    background: #13161ecc;
    border: 1px solid #2a2d3e;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 11px;
    color: #565870;
    z-index: 50;
  }}
  #legend div {{ display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }}
  #legend div:last-child {{ margin-bottom: 0; }}
  .leg-dot {{ width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }}
</style>
</head>
<body>
<svg id="g"></svg>
<div id="tooltip"></div>
<div id="controls">
  <button class="ctrl-btn" id="btn-zoom-in"  title="Zoom in">+</button>
  <button class="ctrl-btn" id="btn-zoom-out" title="Zoom out">−</button>
  <button class="ctrl-btn" id="btn-fit"      title="Fit to screen">⊡</button>
</div>
<div id="legend">
  <div><span class="leg-dot" style="background:#565870"></span>Isolated</div>
  <div><span class="leg-dot" style="background:#8b8fa8"></span>Few connections</div>
  <div><span class="leg-dot" style="background:#e8c76a"></span>Connected</div>
  <div><span class="leg-dot" style="background:#f5a623"></span>Well connected</div>
  <div><span class="leg-dot" style="background:#f44336"></span>Hub</div>
</div>
<script src="https://d3js.org/d3.v7.min.js"></script>
<script>
const NODES = {nodes_json};
const LINKS = {links_json};

const W = window.innerWidth;
const H = window.innerHeight;

const svg = d3.select("#g").attr("width", W).attr("height", H);

// Defs — glow filter
const defs = svg.append("defs");
const glow = defs.append("filter").attr("id", "glow").attr("x", "-50%").attr("y", "-50%").attr("width", "200%").attr("height", "200%");
glow.append("feGaussianBlur").attr("stdDeviation", "4").attr("result", "blur");
const merge = glow.append("feMerge");
merge.append("feMergeNode").attr("in", "blur");
merge.append("feMergeNode").attr("in", "SourceGraphic");

// Background
svg.append("rect").attr("width", W).attr("height", H).attr("fill", "#0d0f14");

const container = svg.append("g");

// Zoom behaviour
const zoom = d3.zoom()
  .scaleExtent([0.05, 8])
  .on("zoom", e => container.attr("transform", e.transform));
svg.call(zoom).on("dblclick.zoom", null);

// Degree map → colour
const deg = {{}};
NODES.forEach(n => deg[n.id] = 0);
LINKS.forEach(l => {{ deg[l.source] = (deg[l.source]||0)+1; deg[l.target] = (deg[l.target]||0)+1; }});
const maxDeg = Math.max(1, ...Object.values(deg));

function nodeColor(id) {{
  const d = deg[id] || 0;
  const t = d / maxDeg;
  if (t === 0)        return "#565870";
  if (t < 0.2)        return "#8b8fa8";
  if (t < 0.5)        return "#e8c76a";
  if (t < 0.75)       return "#f5a623";
  return "#f44336";
}}

// Size scale
const counts = NODES.map(n => n.chunk_count);
const minC = Math.min(...counts), maxC = Math.max(...counts);
function nodeR(chunk_count) {{
  if (maxC === minC) return 7;
  return 5 + 10 * (chunk_count - minC) / (maxC - minC);
}}

// Simulation
const sim = d3.forceSimulation(NODES)
  .force("link",      d3.forceLink(LINKS).id(d => d.id)
                        .distance(d => 160 - 60 * d.weight)
                        .strength(d => 0.3 + 0.5 * d.weight))
  .force("charge",    d3.forceManyBody().strength(-350).distanceMax(400))
  .force("center",    d3.forceCenter(W / 2, H / 2))
  .force("collision", d3.forceCollide().radius(d => nodeR(d.chunk_count) + 18))
  .alphaDecay(0.015);

// Edges
const linkEl = container.append("g").attr("class", "links")
  .selectAll("line")
  .data(LINKS)
  .join("line")
  .attr("class", "link")
  .attr("stroke", d => `rgba(124,106,245,${{(0.15 + 0.45 * d.weight).toFixed(2)}})`)
  .attr("stroke-width", d => (0.5 + 2.5 * d.weight).toFixed(2));

// Node groups
const nodeG = container.append("g").attr("class", "nodes")
  .selectAll("g")
  .data(NODES)
  .join("g")
  .call(d3.drag()
    .on("start", (e, d) => {{ if (!e.active) sim.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; }})
    .on("drag",  (e, d) => {{ d.fx = e.x; d.fy = e.y; }})
    .on("end",   (e, d) => {{ if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }}));

// Outer glow ring (only visible on hover via JS)
nodeG.append("circle")
  .attr("class", "node-glow")
  .attr("r", d => nodeR(d.chunk_count) + 6)
  .attr("fill", d => nodeColor(d.id) + "30")
  .attr("stroke", "none")
  .style("opacity", 0);

// Main circle
nodeG.append("circle")
  .attr("class", "node-circle")
  .attr("r", d => nodeR(d.chunk_count))
  .attr("fill", d => nodeColor(d.id))
  .attr("stroke", "#0d0f14")
  .attr("stroke-width", 1.5);

// Label (small, below node)
nodeG.append("text")
  .attr("class", "node-label")
  .attr("dy", d => nodeR(d.chunk_count) + 13)
  .attr("text-anchor", "middle")
  .attr("font-size", "9px")
  .attr("fill", "#565870")
  .text(d => d.label);

// Tooltip
const tip = document.getElementById("tooltip");

nodeG
  .on("mouseenter", function(e, d) {{
    d3.select(this).select(".node-glow").style("opacity", 1);
    d3.select(this).select(".node-circle")
      .attr("r", nodeR(d.chunk_count) * 1.35)
      .attr("filter", "url(#glow)");
    d3.select(this).select(".node-label").attr("fill", "#c8cce8");

    // Highlight connected edges
    const connectedIds = new Set();
    linkEl.attr("stroke-opacity", l => {{
      const src = l.source.id || l.source;
      const tgt = l.target.id || l.target;
      if (src === d.id || tgt === d.id) {{
        connectedIds.add(src === d.id ? tgt : src);
        return 1;
      }}
      return 0.06;
    }}).attr("stroke-width", l => {{
      const src = l.source.id || l.source;
      const tgt = l.target.id || l.target;
      return (src === d.id || tgt === d.id) ? (1.5 + 3 * l.weight).toFixed(2) : 0.5;
    }});

    nodeG.select(".node-circle").style("opacity", nd =>
      nd.id === d.id || connectedIds.has(nd.id) ? 1 : 0.25);

    tip.innerHTML = `<div class="tt-title">${{d.full_label}}</div>
      <div class="tt-meta">📄 ${{d.chunk_count}} chunks</div>
      <div class="tt-meta">📅 ${{d.created_at}}</div>
      <div class="tt-meta">🔗 ${{deg[d.id] || 0}} connections</div>`;
    tip.style.opacity = 1;
  }})
  .on("mousemove", e => {{
    tip.style.left = (e.clientX + 14) + "px";
    tip.style.top  = (e.clientY - 10) + "px";
  }})
  .on("mouseleave", function(e, d) {{
    d3.select(this).select(".node-glow").style("opacity", 0);
    d3.select(this).select(".node-circle")
      .attr("r", nodeR(d.chunk_count))
      .attr("filter", null);
    d3.select(this).select(".node-label").attr("fill", "#565870");
    linkEl
      .attr("stroke-opacity", null)
      .attr("stroke-width", l => (0.5 + 2.5 * l.weight).toFixed(2));
    nodeG.select(".node-circle").style("opacity", 1);
    tip.style.opacity = 0;
  }});

// Tick
sim.on("tick", () => {{
  linkEl
    .attr("x1", d => d.source.x).attr("y1", d => d.source.y)
    .attr("x2", d => d.target.x).attr("y2", d => d.target.y);
  nodeG.attr("transform", d => `translate(${{d.x}},${{d.y}})`);
}});

// Controls
function fitGraph() {{
  const bounds = container.node().getBBox();
  if (!bounds.width || !bounds.height) return;
  const pad = 60;
  const scale = Math.min(0.9, (W - pad*2) / bounds.width, (H - pad*2) / bounds.height);
  const tx = (W - bounds.width  * scale) / 2 - bounds.x * scale;
  const ty = (H - bounds.height * scale) / 2 - bounds.y * scale;
  svg.transition().duration(500)
     .call(zoom.transform, d3.zoomIdentity.translate(tx, ty).scale(scale));
}}

document.getElementById("btn-zoom-in").addEventListener("click",
  () => svg.transition().duration(250).call(zoom.scaleBy, 1.4));
document.getElementById("btn-zoom-out").addEventListener("click",
  () => svg.transition().duration(250).call(zoom.scaleBy, 0.7));
document.getElementById("btn-fit").addEventListener("click", fitGraph);

// Auto-fit once stabilised
sim.on("end", fitGraph);
setTimeout(fitGraph, 2200);

window.addEventListener("resize", () => {{
  svg.attr("width", window.innerWidth).attr("height", window.innerHeight);
  svg.select("rect").attr("width", window.innerWidth).attr("height", window.innerHeight);
  sim.force("center", d3.forceCenter(window.innerWidth/2, window.innerHeight/2)).alpha(0.1).restart();
}});
</script>
</body>
</html>"""


def render(api_url: str) -> None:
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        '<div style="padding:4px 0 16px;">'
        '<div style="font-size:22px;font-weight:700;color:#e8eaf6;letter-spacing:-0.3px;">🕸️ Knowledge Graph</div>'
        '<div style="font-size:12px;color:#565870;margin-top:3px;">Drag · Zoom · Hover to explore connections</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Controls row ─────────────────────────────────────────────────────────
    col_thresh, _, col_refresh = st.columns([3, 2, 1])
    with col_thresh:
        threshold = st.slider(
            "Min edge similarity",
            min_value=0.50, max_value=0.95,
            value=DEFAULT_THRESHOLD, step=0.01, format="%.2f",
            help="Hide edges below this similarity score",
        )
    with col_refresh:
        st.markdown("<div style='margin-top:26px;'></div>", unsafe_allow_html=True)
        refresh = st.button("⟳ Refresh", use_container_width=True)

    # ── Fetch ─────────────────────────────────────────────────────────────────
    cache_key = f"graph_data_{api_url}"
    if refresh or cache_key not in st.session_state:
        with st.spinner("Loading…"):
            try:
                r = httpx.get(f"{api_url}/graph", timeout=10)
                r.raise_for_status()
                st.session_state[cache_key] = r.json()
            except Exception as e:
                st.error(f"Cannot reach backend — is uvicorn running?  ({e})")
                return

    data  = st.session_state[cache_key]
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])

    if not nodes:
        st.info("No documents indexed yet. Head to **Upload** to add some PDFs.")
        return

    # ── Metrics strip ─────────────────────────────────────────────────────────
    visible = [e for e in edges if e["weight"] >= threshold]
    avg_sim = sum(e["weight"] for e in visible) / max(len(visible), 1)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Documents", len(nodes))
    c2.metric("Visible edges", len(visible))
    c3.metric("Total edges", len(edges))
    c4.metric("Avg similarity", f"{avg_sim:.2f}")

    if not visible:
        st.markdown(
            '<div style="background:#1a1208;border:1px solid #f5a623;border-radius:8px;'
            'padding:10px 14px;font-size:13px;color:#f5a623;margin:8px 0;">'
            'No edges above this threshold — try lowering it below <b>0.65</b>.</div>',
            unsafe_allow_html=True,
        )

    # ── D3 graph canvas ───────────────────────────────────────────────────────
    graph_html = _build_d3_html(nodes, edges, threshold)
    components.html(graph_html, height=620, scrolling=False)

    # ── Edge table ────────────────────────────────────────────────────────────
    if visible:
        st.markdown(
            '<div class="section-header" style="margin-top:20px;">Connected documents</div>',
            unsafe_allow_html=True,
        )
        doc_label = {n["id"]: _short_label(n["label"]) for n in nodes}
        rows = [
            {
                "Document A": doc_label.get(e["source"], e["source"]),
                "Document B": doc_label.get(e["target"], e["target"]),
                "Similarity": round(e["weight"], 3),
            }
            for e in sorted(visible, key=lambda x: -x["weight"])
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)
