import argparse
import json
import sys
from pathlib import Path
from agent import run_task1
from config import DATA_DIR, STATE_DIR


def load_common_cases() -> list[dict]:
    cases_path = DATA_DIR / "common" / "cases.json"
    with open(cases_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    return data.get("cases", [])


def run_benchmark(mode: str = "adaptive", memory_strategy: str = "adaptive_memory", limit: int = 12) -> Path:
    cases = load_common_cases()[:limit]
    results = []

    for idx, c in enumerate(cases, 1):
        case_id = c.get("id", f"C{idx:02d}")
        actor = c.get("actor", "Nisha")
        request_text = c.get("request") or c.get("query") or json.dumps(c)
        print(f"[{idx}/{len(cases)}] Running {case_id} | actor={actor} | mode={mode}...")

        out = run_task1(
            request_text=request_text,
            actor=actor,
            mode=mode,
            memory_strategy=memory_strategy,
        )
        results.append({
            "case_id": case_id,
            "actor": actor,
            "mode": mode,
            "memory_strategy": memory_strategy,
            "allowed_doc_count": out["allowed_doc_count"],
            "memory_count": out["memory_count"],
            "llm_calls": out["llm_calls"],
            "total_tokens": out["total_tokens"],
            "latency_sec": out["latency_sec"],
            "answer": out["answer"],
            "trace": out["trace"],
        })

    out_path = STATE_DIR / f"benchmark_{mode}_{memory_strategy}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Saved {len(results)} results to: {out_path}")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VAIDH CLI Benchmark Adapter")
    parser.add_argument("--mode", default="adaptive", choices=["single", "sequential", "adaptive"])
    parser.add_argument("--memory", default="adaptive_memory", choices=["recent_only", "full_history", "compressed", "adaptive_memory"])
    parser.add_argument("--limit", type=int, default=2, help="Number of common cases to run (default: 2 for quick test)")
    args = parser.parse_args()

    run_benchmark(mode=args.mode, memory_strategy=args.memory, limit=args.limit)