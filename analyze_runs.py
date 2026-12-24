import json
from pathlib import Path

state_dir = Path("state")
print(f"{'File':<45} {'Cases':<6} {'Avg Tok':<9} {'Avg Lat(s)':<10} {'Total Calls':<11}")
print("-" * 85)

for p in sorted(state_dir.glob("benchmark_*.json")):
    data = json.loads(p.read_text(encoding="utf-8"))
    if not data:
        continue
    n = len(data)
    avg_tok = round(sum(r["total_tokens"] for r in data) / n, 1)
    avg_lat = round(sum(r["latency_sec"] for r in data) / n, 2)
    tot_calls = sum(r["llm_calls"] for r in data)
    print(f"{p.name:<45} {n:<6} {avg_tok:<9} {avg_lat:<10} {tot_calls:<11}")