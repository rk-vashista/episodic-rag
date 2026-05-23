"""
Upload page — drag-and-drop document ingestion.
"""

import httpx
import streamlit as st


def render(api_url: str):
    st.markdown(
        '<div class="hero">'
        '<h1>📤 Upload Research Documents</h1>'
        '<p>Upload PDFs, text files, or Markdown notes to index them<br>'
        'into your episodic semantic memory.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    # ── Upload Zone ───────────────────────────────────────────────────────────
    uploaded_files = st.file_uploader(
        "Drop files here",
        type=["pdf", "txt", "md", "markdown"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded_files:
        st.markdown(f'<div class="section-header">📋 {len(uploaded_files)} File(s) Ready</div>', unsafe_allow_html=True)

        for f in uploaded_files:
            size_kb = len(f.getvalue()) / 1024
            ext = f.name.split(".")[-1].upper()
            st.markdown(
                f'<div class="memory-card" style="padding:14px 20px;">'
                f'<span style="color:#c8cce8;">📄 {f.name}</span>'
                f'<span style="float:right; color:#565870; font-size:12px;">{ext} · {size_kb:.1f} KB</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

        if st.button("⚡ Ingest All Documents", use_container_width=True):
            results_summary = []
            progress = st.progress(0)
            status_box = st.empty()

            for i, f in enumerate(uploaded_files):
                status_box.info(f"⏳ Processing: **{f.name}**...")
                try:
                    resp = httpx.post(
                        f"{api_url}/ingest",
                        files={"file": (f.name, f.getvalue(), f.type or "application/octet-stream")},
                        timeout=120,
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    results_summary.append({"file": f.name, "status": "success", "data": data})
                except httpx.ConnectError:
                    results_summary.append({"file": f.name, "status": "error", "error": f"Cannot connect to {api_url}"})
                except Exception as e:
                    results_summary.append({"file": f.name, "status": "error", "error": str(e)})

                progress.progress((i + 1) / len(uploaded_files))

            status_box.empty()
            progress.empty()

            # Show results
            st.markdown('<div class="section-header">✅ Ingestion Results</div>', unsafe_allow_html=True)
            for r in results_summary:
                if r["status"] == "success":
                    d = r["data"]
                    st.markdown(
                        f'<div class="memory-card" style="border-color:#4caf5040;">'
                        f'<div style="color:#4caf50; font-weight:600; margin-bottom:8px;">✅ {r["file"]}</div>'
                        f'<div style="color:#8b8fa8; font-size:13px;">'
                        f'Document ID: <code style="color:#7c6af5;">{d["document_id"]}</code><br>'
                        f'Chunks indexed: <strong style="color:#50e3c2;">{d["chunk_count"]}</strong>'
                        f'</div></div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f'<div class="memory-card" style="border-color:#f4433640;">'
                        f'<div style="color:#f44336; font-weight:600; margin-bottom:8px;">❌ {r["file"]}</div>'
                        f'<div style="color:#8b8fa8; font-size:13px;">{r["error"]}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

    # ── Indexed Documents ─────────────────────────────────────────────────────
    st.markdown('<div class="section-header">🗄️ Indexed Documents</div>', unsafe_allow_html=True)

    try:
        docs_resp = httpx.get(f"{api_url}/documents", timeout=5)
        if docs_resp.status_code == 200:
            docs = docs_resp.json()
            if docs:
                total_chunks = sum(d["chunk_count"] for d in docs)
                c1, c2 = st.columns(2)
                c1.metric("Total Documents", len(docs))
                c2.metric("Total Memory Chunks", total_chunks)

                st.markdown("<br>", unsafe_allow_html=True)
                for doc in docs:
                    date_str = doc["created_at"][:10]
                    fname = doc.get("filename") or "—"
                    col_doc, col_del = st.columns([5, 1])
                    with col_doc:
                        st.markdown(
                            f'<div class="memory-card" style="padding:14px 20px;">'
                            f'<div style="color:#c8cce8; font-weight:500; margin-bottom:6px;">📄 {fname}</div>'
                            f'<div>'
                            f'<span class="badge badge-date">🕐 {date_str}</span>'
                            f'<span class="badge badge-score">📦 {doc["chunk_count"]} chunks</span>'
                            f'</div>'
                            f'<div style="margin-top:8px; font-size:11px; color:#565870; font-family: JetBrains Mono, monospace;">'
                            f'{doc["document_id"]}'
                            f'</div></div>',
                            unsafe_allow_html=True,
                        )
                    with col_del:
                        st.markdown("<br><br><br>", unsafe_allow_html=True)
                        if st.button("🗑️", key=f"del_{doc['document_id']}", help="Delete document"):
                            del_resp = httpx.delete(f"{api_url}/documents/{doc['document_id']}", timeout=10)
                            if del_resp.status_code == 200:
                                st.success(f"Deleted {fname}")
                                st.rerun()
            else:
                st.info("No documents indexed yet. Upload some files above to get started.")
        else:
            st.warning("Could not load documents from API.")
    except httpx.ConnectError:
        st.error(f"❌ Cannot connect to backend at {api_url}")
    except Exception as e:
        st.error(f"Error loading documents: {e}")
