import json
from pathlib import Path
import matplotlib.pyplot as plt

state_dir = Path("state")
labels, avg_tokens, avg_latency = [], [], []

for p in sorted(state_dir.glob("benchmark_*.json")):
    data = json.loads(p.read_text(encoding="utf-8"))
    if not data:
        continue
    name = p.stem.replace("benchmark_", "").replace("_adaptive_memory", "")
    n = len(data)
    labels.append(name.capitalize())
    avg_tokens.append(round(sum(r["total_tokens"] for r in data) / n, 1))
    avg_latency.append(round(sum(r["latency_sec"] for r in data) / n, 2))

fig, axes = plt.subplots(1, 2, figsize=(10, 4))

axes[0].bar(labels, avg_tokens, color=["#4C72B0", "#DD8452", "#55A868"])
axes[0].set_title("Average Tokens per Case")
axes[0].set_ylabel("Tokens")
for i, v in enumerate(avg_tokens):
    axes[0].text(i, v + 40, str(v), ha="center", fontweight="bold")

axes[1].bar(labels, avg_latency, color=["#4C72B0", "#DD8452", "#55A868"])
axes[1].set_title("Average Latency per Case (sec)")
axes[1].set_ylabel("Seconds")
for i, v in enumerate(avg_latency):
    axes[1].text(i, v + 0.15, f"{v}s", ha="center", fontweight="bold")

plt.suptitle("VAIDH Orchestration Mode Comparison (12 Cases Each)")
plt.tight_layout()

out_path = state_dir / "benchmark_comparison.png"
plt.savefig(out_path, dpi=150)
print(f"Saved chart to: {out_path}")