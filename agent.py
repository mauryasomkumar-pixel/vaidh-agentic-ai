import json
import time
from typing import Any
from google import genai
from config import GEMINI_API_KEY, GEMINI_MODEL
from data_loader import (
    load_story_documents,
    load_annotations_metadata,
    load_document_types,
)
from memory import retrieve_memories, format_memory_context, log_run

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


def filter_docs_for_actor(docs: list[dict], actor: str) -> list[dict]:
    """Basic Matter and visibility permission guard."""
    allowed = []
    actor_l = actor.lower()
    for d in docs:
        doc_str = json.dumps(d).lower()
        # Farah can only access Matter B records
        if actor_l == "farah":
            if "matter-b" in doc_str or "matter b" in doc_str:
                allowed.append(d)
            continue
        # Meera (external client) cannot access private or internal records
        if actor_l == "meera":
            if "matter-b" in doc_str or "private" in doc_str or "internal" in doc_str:
                continue
            allowed.append(d)
            continue
        # Other Matter A team members are blocked from Matter B records
        if "matter-b" in doc_str or "matter b" in doc_str:
            continue
        allowed.append(d)
    return allowed


def _call_llm(prompt: str, retries: int = 4) -> tuple[str, int]:
    """Call the LLM with retry logic for 503/429 errors and return (text, total_tokens)."""
    if not client:
        return "ERROR: GEMINI_API_KEY is not set in the .env file.", 0

    last_err = None
    for attempt in range(retries):
        try:
            resp = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
            )
            text = resp.text or ""
            tokens = 0
            if getattr(resp, "usage_metadata", None):
                tokens = resp.usage_metadata.total_token_count or 0
            return text, tokens
        except Exception as e:
            last_err = e
            err_str = str(e)
            # Retry with progressive backoff on temporary overload or rate limits
            if ("503" in err_str or "429" in err_str or "UNAVAILABLE" in err_str) and attempt < retries - 1:
                time.sleep(3 * (attempt + 1))  # Wait 3s, 6s, 9s
                continue
            break

    return f"Temporary API error after {retries} retries: {last_err}", 0


def run_task1(
    request_text: str,
    actor: str = "Nisha",
    mode: str = "adaptive",
    memory_strategy: str = "adaptive_memory",
) -> dict[str, Any]:
    """
    Task 1 & Task 2 Runner.
    mode: 'single' | 'sequential' | 'adaptive'
    memory_strategy: 'recent_only' | 'full_history' | 'compressed' | 'adaptive_memory'
    """
    start = time.time()
    all_docs = load_story_documents()
    allowed_docs = filter_docs_for_actor(all_docs, actor)
    meta = load_annotations_metadata()[:5]
    doc_types = load_document_types()[:5]

    # Retrieve persistent SQLite memory scoped to this actor
    memories = retrieve_memories(actor, strategy=memory_strategy)
    memory_ctx = format_memory_context(memories, strategy=memory_strategy)

    calls = 0
    total_tokens = 0
    trace = [
        {
            "step": "memory_retrieval",
            "strategy": memory_strategy,
            "retrieved_count": len(memories),
        }
    ]

    docs_preview = json.dumps(allowed_docs, indent=2)[:3000]

    if mode == "single":
        prompt = f"""You are VAIDH, a legal AI assistant for Mehta & Rao Legal.
Actor: {actor}
Request: {request_text}

Retained Memory ({memory_strategy}):
{memory_ctx}

Accessible Client Documents:
{docs_preview}

Produce:
1. A short execution plan.
2. A grounded preliminary brief highlighting competing accounts, key figures, and missing facts.
Do not invent facts."""
        answer, tok = _call_llm(prompt)
        calls += 1
        total_tokens += tok
        trace.append({"step": "single_agent_call", "tokens": tok})

    elif mode == "sequential":
        plan_prompt = (
            f"Actor: {actor}\nRequest: {request_text}\n"
            f"Retained Memory:\n{memory_ctx}\n"
            "List 3 concise sequential steps and which supplied resources "
            "(documents, metadata, doc_types) are needed."
        )
        plan, t1 = _call_llm(plan_prompt)
        calls += 1
        total_tokens += t1
        trace.append({"step": "plan", "tokens": t1})

        brief_prompt = (
            f"Plan:\n{plan}\n\nRetained Memory:\n{memory_ctx}\n\n"
            f"Accessible Documents:\n{docs_preview}\n\n"
            f"Write a grounded preliminary brief for {actor}. "
            "Highlight contradictions and what needs verification."
        )
        answer, t2 = _call_llm(brief_prompt)
        calls += 1
        total_tokens += t2
        trace.append({"step": "preliminary_brief", "tokens": t2})

    else:  # adaptive
        route_prompt = f"""Actor: {actor}
Request: {request_text}
Retained Memory Count: {len(memories)}
Available resources: story_documents ({len(allowed_docs)} allowed), metadata ({len(meta)} sample), document_types ({len(doc_types)} sample).
Decide concisely in JSON with keys: needs_metadata (bool), needs_clarification (bool), reason (str), plan (list of str)."""
        route_out, t1 = _call_llm(route_prompt)
        calls += 1
        total_tokens += t1
        trace.append({"step": "adaptive_router", "output": route_out, "tokens": t1})

        extra_ctx = ""
        if "true" in route_out.lower() and "needs_metadata" in route_out.lower():
            extra_ctx = f"\nMetadata sample:\n{json.dumps(meta)[:1000]}"

        brief_prompt = f"""Actor: {actor}
Request: {request_text}
Retained Memory ({memory_strategy}):
{memory_ctx}
Router Decision:\n{route_out}
Accessible Documents:\n{docs_preview}{extra_ctx}

Produce a grounded preliminary brief for {actor}, clearly noting:
- Key claims & contradictions
- Missing evidence / questions to ask
- Recommended next steps."""
        answer, t2 = _call_llm(brief_prompt)
        calls += 1
        total_tokens += t2
        trace.append({"step": "adaptive_brief", "tokens": t2})

    latency = round(time.time() - start, 2)
    log_run(actor, mode, memory_strategy, request_text, answer, total_tokens, latency)

    return {
        "actor": actor,
        "mode": mode,
        "memory_strategy": memory_strategy,
        "allowed_doc_count": len(allowed_docs),
        "memory_count": len(memories),
        "llm_calls": calls,
        "total_tokens": total_tokens,
        "latency_sec": latency,
        "trace": trace,
        "answer": answer,
    }