# VAIDH — Agentic Legal Assistant (Tasks 1–5)

A working multi-agent legal assistant prototype built for the **IIT Kanpur Exploration Lab Agentic AI Developer Assignment** (Organization `O1` — *Mehta & Rao Legal*).

- **Matter A:** *Aster Components v. Horizon Assemblies* (commercial payment dispute & disputed no-dues certificate)
- **Matter B:** *Malabar Trading v. Coastal Devices* (separate supplier dispute with strict client isolation)

---

## Architecture Overview

```text
[Streamlit UI (ui.py) / CLI Adapter (adapter.py)]
                 │
                 ▼
   [config.py — Zero-Leak Blocklist & RBAC Policy]
                 │
     ┌───────────┴───────────┐
     ▼                       ▼
[agent.py]              [rag.py]
Single / Sequential     Two-Stage Hybrid RAG
/ Adaptive Modes        (plain & metadata, max_per_doc=1)
     │                       │
     ▼                       ▼
[memory.py (SQLite)]    [proactive_workflow.py]
Versioning, Compression Event Stream, Crash Recovery
& Actor Isolation       & Duplicate Prevention
     │
     ▼
[self_improve.py & scorecard.py]
Prompt Opt., Rollback, Frozen Stress Cases & 7/7 Audit
```

---

## Key Features Covered (Tasks 1–5)

- **Task 1 — Adaptive Orchestration (`agent.py`):** Compares `single`, `sequential`, and `adaptive` execution modes across 12 cases each with observable execution traces, token tracking, and latency benchmarks.
- **Task 2 — Persistent Memory & RBAC (`memory.py`):** SQLite-backed memory with cross-session recall, versioning, compression strategies (`adaptive_memory`, `compressed`, `recent_only`, `full_history`), and strict matter/visibility isolation across 6 actors (`Nisha`, `Arjun`, `Meera`, `Kavya`, `Dev`, `Farah`).
- **Task 3 — Hybrid Legal Investigation (`rag.py`):** Supports both `plain` and `metadata` profiles with `hybrid` and `lexical` retrieval, `max_per_doc=1` diversity capping, confidence badges, grounded LLM investigation memos, and JSON evidence export.
- **Task 4 — Proactive Workflow & Failure Recovery (`proactive_workflow.py`):** Compares `reactive`, `proactive`, and `adaptive` strategies on incoming events with simulated crash recovery, SQLite `PRIMARY KEY` idempotency (duplicate prevention), and unrelated-record preservation.
- **Task 5 — Evaluation & Self-Improvement (`self_improve.py`):** Compares `static`, `manual`, `auto_candidate_bad`, and `auto_optimised` prompts with automatic regression rollback, 2 frozen stress cases, evaluator comparison, and component ablation / reduced-budget checks.
- **Security (Zero-Leak Rule):** Evaluation-only files (`expected.json`, `reference_evidence.json`) are strictly blocklisted in `config.py` and excluded from agents, tools, memory, and prompt optimisation.

---

## Benchmark Comparison & Results

![VAIDH Orchestration Benchmark Comparison](state/benchmark_comparison.png)

### Task 1: Orchestration Mode Comparison (12 Cases Each)
| Mode | Cases | Avg Tokens | Avg Latency (s) | Key Trade-off |
| :--- | :--- | :--- | :--- | :--- |
| **Single** | 12 | `2122.9` | `5.75s` | Fastest, lowest-cost baseline |
| **Sequential** | 12 | `2610.5` | `8.2s` | Structured flow with fixed overhead |
| **Adaptive** | 12 | `2755.8` | `8.28s` | ~29.8% more tokens than Single; better flexibility on complex requests |

### Automated Verification Summary (`python scorecard.py`)
- **Overall Readiness Score:** `7/7 CHECKS PASSED (10.0/10)`
- **Verified Suites:** Zero-Leak Audit, Task 1 Charts & Logs, Task 2 Multi-Actor RBAC (`test_all_actors.py`), Red-Team & Edge Cases (`test_edge_cases.py`), Task 3 Hybrid RAG (`rag.py`), Task 4 Proactive Recovery (`proactive_workflow.py`), Task 5 Prompt Opt & Evaluator (`self_improve.py`).

---

## Directory Structure & Setup

Place the supplied dataset folder (`VAIDH_Agentic_AI_Data_230/`) alongside `vaidh_agent/`:

```text
aster-agent/
├── vaidh_agent/
│   ├── state/                   # Generated benchmarks, charts & SQLite DBs
│   ├── adapter.py               # Common CLI benchmark adapter
│   ├── agent.py                 # Task 1 orchestration & LLM runner
│   ├── config.py                # Zero-leak blocklist & actor scopes
│   ├── data_loader.py           # Dataset loader
│   ├── memory.py                # Task 2 SQLite persistent memory & RBAC
│   ├── rag.py                   # Task 3 Hybrid RAG & diversity capping
│   ├── proactive_workflow.py    # Task 4 workflow & crash recovery
│   ├── self_improve.py          # Task 5 prompt opt, rollback & evaluators
│   ├── scorecard.py             # Single-command automated evaluation
│   ├── ui.py                    # 4-tab Streamlit UI
│   └── README.md
└── VAIDH_Agentic_AI_Data_230/   # Supplied dataset (do not commit/zip)
```

### Installation
```bash
cd vaidh_agent
pip install streamlit matplotlib python-dotenv
```
*(Add your LLM SDK package as configured in `agent.py`, and set your API key inside `vaidh_agent/.env` — never commit `.env` to GitHub or include it in the submission ZIP.)*

### Run & Reset Commands
```bash
# Run full automated scorecard (Tasks 1–5 + Zero-Leak Audit)
python scorecard.py

# Launch 4-tab Streamlit UI (includes live Benchmarks & Charts tab)
python -m streamlit run ui.py

# Run individual verification suites
python test_all_actors.py
python test_edge_cases.py
python rag.py
python proactive_workflow.py
python self_improve.py
```

---

## Limitations, Honesty & Trade-offs
- **Adaptive Token Overhead:** `adaptive` mode uses ~29.8% more tokens on average than `single` (`2755.8` vs `2122.9`); simpler queries benefit more from the baseline.
- **Simulated vs Live Evaluation:** Core orchestration benchmarks (`state/benchmark_*.json`), RAG searches, and SQLite RBAC tests run against real project logic, while `proactive_workflow.py` and `self_improve.py` include deterministic/simulated evaluation harnesses for repeatable crash-recovery and regression-rollback testing.
- **Security Boundaries:** `.env` (API keys), `__pycache__/`, and `VAIDH_Agentic_AI_Data_230/` are excluded from the submission archive.

---

## Attribution
- **Reused Frameworks & Libraries:** Python standard library (`sqlite3`, `json`, `pathlib`, `subprocess`), `Streamlit` (UI), `Matplotlib` (charts), and the configured LLM API.
- **My Contribution:** Multi-mode orchestration, SQLite RBAC & memory isolation, Two-Stage Hybrid RAG with `max_per_doc=1` diversity, proactive workflow crash-recovery harness, prompt regression rollback & evaluator suite, 4-tab Streamlit UI, and the single-command `scorecard.py` audit.

---

*Built by **Somkumar Maurya** — IIT Kanpur Exploration Lab Agentic AI Assignment (2026).*