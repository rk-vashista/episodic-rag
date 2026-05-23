"""
Memory Browser — Obsidian-style knowledge timeline.
Documents are grouped by recency; query history shows the research journey.
"""

import html as _html
from datetime import datetime, timezone

import httpx
import streamlit as st


def _relative_time(dt_str: str) -> str:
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


def _time_bucket(dt_str: str) -> str:
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        days = (datetime.now(tz=timezone.utc) - dt).days
        if days == 0:
            return "Today"
        elif days < 7:
            return "This Week"
        elif days < 14:
            return "Last Week"
        elif days < 30:
            return "This Month"
        else:
            return "Earlier"
    except Exception:
        return "Earlier"


def render(api_url: str):
    st.markdown(
        '<div class="hero">'
        '<h1>🗂️ Knowledge Base</h1>'
        '<p>Your indexed research memories — organized by time, connected by meaning.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Load documents ────────────────────────────────────────────────────────
    try:
        docs_resp = httpx.get(f"{api_url}/documents", timeout=5)
        docs_resp.raise_for_status()
        docs = docs_resp.json()
    except httpx.ConnectError:
        st.error(f"❌ Cannot connect to backend at {api_url}")
        return
    except Exception as e:
        st.error(f"Error: {e}")
        return

    if not docs:
        st.info("No documents indexed yet. Head to the **Upload** page to add some.")
        return

    # ── Stats bar ─────────────────────────────────────────────────────────────
    total_chunks = sum(d["chunk_count"] for d in docs)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Documents", len(docs))
    c2.metric("Total Chunks", total_chunks)
    c3.metric("Avg Chunks/Doc", f"{total_chunks / len(docs):.0f}")

    # Query count
    try:
        hist_count_resp = httpx.get(f"{api_url}/history?limit=100", timeout=5)
        q_count = len(hist_count_resp.json()) if hist_count_resp.status_code == 200 else "—"
    except Exception:
        q_count = "—"
    c4.metric("Searches Run", q_count)

    # ── Document timeline grouped by recency ──────────────────────────────────
    st.markdown('<div class="section-header">📅 Document Timeline</div>', unsafe_allow_html=True)

    # Group docs by time bucket
    buckets: dict[str, list] = {}
    bucket_order = ["Today", "This Week", "Last Week", "This Month", "Earlier"]
    for doc in docs:
        bucket = _time_bucket(doc.get("created_at", ""))
        buckets.setdefault(bucket, []).append(doc)

    for bucket_name in bucket_order:
        if bucket_name not in buckets:
            continue
        bucket_docs = buckets[bucket_name]

        st.markdown(
            f'<div style="font-size:11px;font-weight:700;color:#7c6af5;letter-spacing:1.5px;'
            f'text-transform:uppercase;margin:20px 0 10px;padding-left:4px;">⏱ {bucket_name}</div>',
            unsafe_allow_html=True,
        )

        for doc in bucket_docs:
            fname = doc.get("filename") or "Untitled"
            rel_time = _relative_time(doc.get("created_at", ""))
            chunks_n = doc["chunk_count"]

            with st.expander(f"📄 {fname}  ·  {chunks_n} chunks  ·  {rel_time}", expanded=False):
                try:
                    mem_resp = httpx.get(
                        f"{api_url}/memories",
                        params={"document_id": doc["document_id"], "limit": 100},
                        timeout=10,
                    )
                    mem_resp.raise_for_status()
                    memories = mem_resp.json()
                except Exception as e:
                    st.error(f"Could not load chunks: {e}")
                    continue

                st.markdown(
                    f'<div style="font-size:11px; color:#565870; font-family: JetBrains Mono, monospace; '
                    f'margin-bottom:12px;">doc id: {doc["document_id"]}</div>',
                    unsafe_allow_html=True,
                )

                for mem in memories:
                    chunk_rel = _relative_time(mem["created_at"])
                    content = _html.escape(mem["content"])
                    st.markdown(
                        f'<div class="memory-card" style="padding:12px 16px;">'
                        f'<div style="display:flex;justify-content:space-between;margin-bottom:6px;">'
                        f'<span style="color:#7c6af5;font-size:11px;font-family:JetBrains Mono,monospace;">chunk #{mem["chunk_index"]}</span>'
                        f'<span style="color:#565870;font-size:11px;">{chunk_rel}</span>'
                        f'</div>'
                        f'<div style="color:#c8cce8;font-size:13px;line-height:1.6;">{content}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

    # ── Research journey (query history) ─────────────────────────────────────
    st.markdown('<div class="section-header">🔬 Research Journey</div>', unsafe_allow_html=True)

    try:
        hist_resp = httpx.get(f"{api_url}/history?limit=30", timeout=5)
        hist_resp.raise_for_status()
        history = hist_resp.json()

        if history:
            col_header, col_clear = st.columns([5, 1])
            with col_clear:
                if st.button("🗑️ Clear", help="Clear query history"):
                    httpx.delete(f"{api_url}/history", timeout=5)
                    st.rerun()

            # Group history by time bucket too
            hist_buckets: dict[str, list] = {}
            for item in history:
                b = _time_bucket(item.get("created_at", ""))
                hist_buckets.setdefault(b, []).append(item)

            for bucket_name in bucket_order:
                if bucket_name not in hist_buckets:
                    continue
                st.markdown(
                    f'<div style="font-size:10px;font-weight:700;color:#565870;letter-spacing:1.5px;'
                    f'text-transform:uppercase;margin:16px 0 8px;padding-left:4px;">{bucket_name}</div>',
                    unsafe_allow_html=True,
                )

                for item in hist_buckets[bucket_name]:
                    rel = _relative_time(item["created_at"])
                    result_color = "#50e3c2" if item["result_count"] > 0 else "#565870"
                    result_label = f"{item['result_count']} results" if item["result_count"] > 0 else "no results"
                    st.markdown(
                        f'<div class="memory-card" style="padding:10px 16px;">'
                        f'<div style="display:flex; justify-content:space-between; align-items:center;">'
                        f'<div>'
                        f'<span style="color:#c8cce8; font-size:13px;">💬 {item["query"]}</span>'
                        f'</div>'
                        f'<div style="text-align:right; white-space:nowrap; margin-left:16px;">'
                        f'<span style="{result_color} font-size:11px; color:{result_color};">{result_label}</span>'
                        f'<span style="color:#565870; font-size:11px; margin-left:8px;">· {rel}</span>'
                        f'</div>'
                        f'</div></div>',
                        unsafe_allow_html=True,
                    )
        else:
            st.info("No searches yet — head to the Search page to start exploring your knowledge base.")
    except Exception as e:
        st.error(f"Could not load history: {e}")
