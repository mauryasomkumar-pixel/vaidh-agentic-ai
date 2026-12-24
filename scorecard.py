import pathlib
import json
import subprocess
import sys
import time

print("=" * 72)
print("  VAIDH AGENTIC AI — COMPLETE EVALUATION SCORECARD (TASKS 1 TO 5)  ")
print("=" * 72)

results = []

# 1. Zero-Leak Rule Audit (ignoring scorecard.py itself)
py_files = sorted(pathlib.Path(".").glob("*.py"))
leaks = []
for f in py_files:
    if f.name == "scorecard.py":
        continue
    txt = f.read_text(encoding="utf-8", errors="ignore")
    if "expected.json" in txt or "reference_evidence.json" in txt:
        leaks.append(f.name)
p1 = leaks == ["config.py"]
results.append((
    "Security: Zero-Leak Rule Audit",
    p1,
    f"Blocklisted only in {leaks}" if p1 else f"Leak risk in {leaks}",
))

# 2. Core Artifacts & Charts (Task 1)
chart_ok = pathlib.Path("state/benchmark_comparison.png").exists()
bench_files = sorted(pathlib.Path("state").glob("benchmark_*.json"))
p2 = chart_ok and len(bench_files) == 3
results.append((
    "Task 1: Benchmarks & Chart",
    p2,
    f"{len(bench_files)} mode logs, chart={'OK' if chart_ok else 'MISSING'}",
))

# 3. Quantitative Benchmark Summary
bench_summary = []
for p in bench_files:
    data = json.loads(p.read_text(encoding="utf-8"))
    if not data:
        continue
    n = len(data)
    mode = p.stem.replace("benchmark_", "").replace("_adaptive_memory", "").capitalize()
    tok = round(sum(r["total_tokens"] for r in data) / n, 1)
    lat = round(sum(r["latency_sec"] for r in data) / n, 2)
    bench_summary.append((mode, n, tok, lat))

# 4. Run All Automated Verification Suites (Tasks 2–5)
scripts = [
    ("Task 2: RBAC & Multi-Actor", "test_all_actors.py"),
    ("Task 2/3: Red-Team & Edge Cases", "test_edge_cases.py"),
    ("Task 3: Hybrid RAG & Diversity", "rag.py"),
    ("Task 4: Proactive & Recovery", "proactive_workflow.py"),
    ("Task 5: Prompt Opt & Evaluator", "self_improve.py"),
]

for label, script in scripts:
    if not pathlib.Path(script).exists():
        results.append((label, False, f"{script} not found"))
        continue
    t0 = time.time()
    r = subprocess.run([sys.executable, script], capture_output=True, text=True)
    dt = round(time.time() - t0, 2)
    ok = r.returncode == 0
    results.append((label, ok, f"Exit 0 in {dt}s" if ok else f"Failed (exit {r.returncode})"))

# Print Scorecard Table
print(f"\n{'EVALUATION CRITERION':<34} {'STATUS':<10} {'EVIDENCE'}")
print("-" * 72)
passed = 0
for name, ok, detail in results:
    if ok:
        passed += 1
    status = "[PASS]" if ok else "[FAIL]"
    print(f"{name:<34} {status:<10} {detail}")

# Print Benchmark Metrics
if bench_summary:
    print("\n--- TASK 1 ORCHESTRATION BENCHMARKS (12 CASES EACH) ---")
    print(f"{'Mode':<14} {'Cases':<8} {'Avg Tokens':<14} {'Avg Latency (s)'}")
    print("-" * 52)
    for mode, n, tok, lat in bench_summary:
        print(f"{mode:<14} {n:<8} {tok:<14} {lat}")

print("\n" + "=" * 72)
print(f"OVERALL READINESS SCORE: {passed}/{len(results)} CHECKS PASSED ({round((passed/len(results))*10, 1)}/10)")
print("=" * 72)