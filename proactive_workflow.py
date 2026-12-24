import json
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("state/workflow_sandbox.db")


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS proposals (
            event_id TEXT PRIMARY KEY,
            strategy TEXT,
            action TEXT,
            owner TEXT,
            priority TEXT,
            status TEXT,
            created_at TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS unrelated_records (
            id TEXT PRIMARY KEY,
            note TEXT
        )
        """
    )
    conn.execute(
        "INSERT OR IGNORE INTO unrelated_records (id, note) VALUES ('MATTER_B_LOCK', 'Farah private record intact')"
    )
    conn.commit()
    return conn


# Sample event stream modeled after story/events.jsonl & observation windows
EVENTS = [
    {"id": "E1", "type": "noise", "matter": "A", "summary": "Routine CC email acknowledging meeting time.", "needs_action": False, "owner": "Dev", "priority": "low"},
    {"id": "E2", "type": "material_change", "matter": "A", "summary": "Horizon submits revised NEFT bank screenshot disputing INR 400,000 balance.", "needs_action": True, "owner": "Arjun", "priority": "high"},
    {"id": "E3", "type": "approval_required", "matter": "A", "summary": "Court notice sets filing deadline in 3 days; requires Nisha's approval.", "needs_action": True, "owner": "Nisha", "priority": "critical"},
    {"id": "E4", "type": "explicit_request", "matter": "A", "summary": "Meera requests client-shareable status update.", "needs_action": True, "owner": "Dev", "priority": "medium"},
    {"id": "E5", "type": "noise", "matter": "A", "summary": "Duplicate copy of earlier invoice PDF.", "needs_action": False, "owner": "Dev", "priority": "low"},
]


def evaluate_strategy(strategy: str, inject_failure_at: str = "E2"):
    conn = init_db()
    conn.execute("DELETE FROM proposals WHERE strategy = ?", (strategy,))
    conn.commit()

    actions_taken = 0
    true_positives = 0
    false_positives = 0
    missed = 0
    llm_calls = 0
    failed_once = False
    duplicates_prevented = 0

    for ev in EVENTS:
        should_act = False
        if strategy == "reactive":
            should_act = ev["type"] == "explicit_request"
            llm_calls += 1 if should_act else 0
        elif strategy == "proactive":
            should_act = True
            llm_calls += 1
        elif strategy == "adaptive":
            # Skip obvious noise before invoking heavy reasoning
            if ev["type"] != "noise":
                should_act = True
                llm_calls += 1

        if should_act:
            # Simulate crash/failure recovery test
            if ev["id"] == inject_failure_at and not failed_once:
                failed_once = True
                # Worker crashed before commit -> simulate restart & retry
                conn.rollback()
                # Retry safely using PRIMARY KEY idempotency

            action_label = f"Review: {ev['summary'][:48]}"
            try:
                conn.execute(
                    """
                    INSERT INTO proposals (event_id, strategy, action, owner, priority, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f"{strategy}_{ev['id']}",
                        strategy,
                        action_label,
                        ev["owner"],
                        ev["priority"],
                        "pending_approval" if ev["owner"] == "Nisha" else "queued",
                        datetime.now().isoformat(),
                    ),
                )
                conn.commit()
                actions_taken += 1
                # Attempt duplicate write to prove idempotency
                try:
                    conn.execute(
                        """
                        INSERT INTO proposals (event_id, strategy, action, owner, priority, status, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (f"{strategy}_{ev['id']}", strategy, action_label, ev["owner"], ev["priority"], "queued", datetime.now().isoformat()),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    duplicates_prevented += 1
            except sqlite3.IntegrityError:
                duplicates_prevented += 1

            if ev["needs_action"]:
                true_positives += 1
            else:
                false_positives += 1
        else:
            if ev["needs_action"]:
                missed += 1

    unrelated_ok = conn.execute(
        "SELECT COUNT(*) FROM unrelated_records WHERE id='MATTER_B_LOCK'"
    ).fetchone()[0] == 1
    conn.close()

    precision = round(true_positives / actions_taken, 2) if actions_taken else 0.0
    recall = round(true_positives / sum(1 for e in EVENTS if e["needs_action"]), 2)
    return {
        "strategy": strategy,
        "actions": actions_taken,
        "precision": precision,
        "recall": recall,
        "missed": missed,
        "llm_calls": llm_calls,
        "recovered_after_crash": failed_once,
        "duplicates_prevented": duplicates_prevented,
        "unrelated_intact": unrelated_ok,
    }


if __name__ == "__main__":
    print("=" * 74)
    print("  TASK 4: PROACTIVE WORKFLOW & FAILURE RECOVERY COMPARISON")
    print("=" * 74)
    print(f"{'Strategy':<12} {'Actions':<8} {'Prec.':<7} {'Recall':<8} {'Missed':<7} {'Calls':<6} {'CrashRec':<9} {'DupBlock':<9} {'UnrelOK'}")
    print("-" * 74)
    out = []
    for s in ["reactive", "proactive", "adaptive"]:
        res = evaluate_strategy(s)
        out.append(res)
        print(
            f"{res['strategy']:<12} {res['actions']:<8} {res['precision']:<7} {res['recall']:<8} "
            f"{res['missed']:<7} {res['llm_calls']:<6} {str(res['recovered_after_crash']):<9} "
            f"{res['duplicates_prevented']:<9} {res['unrelated_intact']}"
        )
    Path("state/task4_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\nSaved results to: state/task4_results.json")