import json
from pathlib import Path
import streamlit as st
from agent import run_task1, _call_llm
from memory import add_memory, delete_memory, retrieve_memories
from rag import keyword_search_chunks

st.set_page_config(page_title="VAIDH Agentic AI", layout="wide")
st.title("VAIDH — Agentic Legal Assistant (Tasks 1–5)")

with st.sidebar:
    st.header("Controls")
    actor = st.selectbox(
        "Actor (User Role)",
        ["Nisha", "Arjun", "Meera", "Kavya", "Dev", "Farah"],
    )
    mode = st.selectbox(
        "Orchestration Mode (Task 1)",
        ["adaptive", "sequential", "single"],
    )
    memory_strategy = st.selectbox(
        "Memory Strategy (Task 2)",
        ["adaptive_memory", "compressed", "recent_only", "full_history"],
    )
    rag_profile = st.selectbox(
        "RAG Profile (Task 3)",
        ["metadata", "plain"],
    )

tab_run, tab_mem, tab_rag, tab_bench = st.tabs([
    "Run Assistant (T1 & T2)",
    "Persistent Memory (T2)",
    "Legal Investigation / RAG (T3)",
    "Benchmarks & Charts (T1–T5)",
])

with tab_run:
    default_req = (
        "Prepare Matter A (Aster Components v. Horizon Assemblies) for review. "
        "Create an execution plan and preliminary brief highlighting competing payment accounts "
        "and the disputed no-dues certificate."
    )
    request_text = st.text_area("Legal Request", value=default_req, height=110)

    if st.button("Run Agent", type="primary"):
        with st.spinner("Running agent..."):
            result = run_task1(
                request_text,
                actor=actor,
                mode=mode,
                memory_strategy=memory_strategy,
            )

        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Allowed Docs", result["allowed_doc_count"])
        col2.metric("Memories Used", result["memory_count"])
        col3.metric("LLM Calls", result["llm_calls"])
        col4.metric("Total Tokens", result["total_tokens"])
        col5.metric("Latency (s)", result["latency_sec"])

        st.subheader("Preliminary Brief & Plan")
        st.markdown(result["answer"])

        with st.expander("Observable Execution Trace"):
            st.json(result["trace"])

with tab_mem:
    st.subheader(f"Memories Visible to {actor}")
    mems = retrieve_memories(actor, strategy="full_history")
    if mems:
        for m in mems:
            c1, c2 = st.columns([5, 1])
            c1.markdown(
                f"**#{m['id']}** (`Matter {m['matter']}` | `{m['visibility']}` | `{m['kind']}` v{m['version']}): {m['content']}"
            )
            if c2.button("Delete", key=f"del_{m['id']}"):
                delete_memory(m["id"])
                st.rerun()
    else:
        st.info("No active memories visible for this actor.")

    st.divider()
    st.subheader("Add New Memory / Lesson / Correction")
    new_content = st.text_area(
        "Content",
        placeholder="e.g., Horizon claims full payment via NEFT; bank statement still pending.",
    )
    mc1, mc2, mc3 = st.columns(3)
    new_matter = mc1.selectbox("Matter", ["A", "B"])
    new_vis = mc2.selectbox("Visibility", ["shared", "internal", "private"])
    new_kind = mc3.selectbox("Kind", ["fact", "lesson", "correction"])

    if st.button("Save Memory"):
        if new_content.strip():
            add_memory(
                new_content.strip(),
                matter=new_matter,
                visibility=new_vis,
                kind=new_kind,
                source=actor,
            )
            st.success("Memory saved to SQLite!")
            st.rerun()
        else:
            st.warning("Please enter memory content first.")

with tab_rag:
    st.subheader(f"Autonomous Legal Investigation — Profile: `{rag_profile}`")
    rag_query = st.text_input(
        "Research Query",
        value="no dues certificate coercion full and final settlement",
    )
    top_k = st.slider("Top-K Chunks to Retrieve", min_value=1, max_value=5, value=3)

    if st.button("Investigate Evidence", type="primary"):
        with st.spinner(f"Searching rag/{rag_profile}..."):
            hits = keyword_search_chunks(rag_query, profile=rag_profile, top_k=top_k)

        if not hits:
            st.warning("No matching chunks found for this query.")
        else:
            st.success(f"Found {len(hits)} relevant chunks from `{rag_profile}` profile.")
            evidence_snippets = []
            for i, h in enumerate(hits, 1):
                doc_id = h.get("document_id", "unknown")
                ver = h.get("source_version", "unknown")
                score = h.get("score", 0)
                text_preview = str(h.get("text", h))[:1200]
                evidence_snippets.append(f"[{i}] doc={doc_id} v={ver} score={score}\n{text_preview}")
                with st.expander(f"Hit #{i} | Document: {doc_id} | Version: {ver} | Score: {score}"):
                    st.write(text_preview)

            prompt = f"""You are VAIDH conducting a legal investigation for {actor}.
Research Query: {rag_query}
RAG Profile Used: {rag_profile}

Retrieved Evidence:
{chr(10).join(evidence_snippets)}

Provide a grounded legal investigation memo with:
1. Key legal issue identified.
2. Competing interpretations (Aster vs. Horizon style arguments).
3. What the retrieved evidence supports vs. what remains unproven or missing.
4. Recommended next investigative step.
Do not invent citations or facts outside the retrieved snippets."""

            with st.spinner("Synthesizing investigation with LLM..."):
                analysis, tokens = _call_llm(prompt)

            st.metric("Synthesis Tokens Used", tokens)
            st.subheader("Investigation Memo")
            st.markdown(analysis)

with tab_bench:
    st.subheader("Task 1: Orchestration Benchmark Comparison")

    chart_path = Path("state/benchmark_comparison.png")
    if chart_path.exists():
        st.image(
            str(chart_path),
            caption="VAIDH Orchestration Benchmarks (Single vs Sequential vs Adaptive)",
            use_container_width=True,
        )
    else:
        st.warning("Chart not found at `state/benchmark_comparison.png`. Run `python plot_benchmarks.py` first.")

    st.subheader("Metrics Table (12 Cases Each)")
    rows = []
    for p in sorted(Path("state").glob("benchmark_*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not data:
            continue
        n = len(data)
        mode_name = p.stem.replace("benchmark_", "").replace("_adaptive_memory", "").capitalize()
        rows.append({
            "Mode": mode_name,
            "Cases": n,
            "Avg Tokens": round(sum(r["total_tokens"] for r in data) / n, 1),
            "Avg Latency (s)": round(sum(r["latency_sec"] for r in data) / n, 2),
        })

    if rows:
        st.table(rows)
    else:
        st.info("No benchmark JSON logs found in `state/`.")