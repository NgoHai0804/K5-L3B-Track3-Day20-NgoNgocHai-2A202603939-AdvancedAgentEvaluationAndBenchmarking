"""Block 3.3 — 5-bucket MECE failure breakdown of the dev-baseline run.

Every FAILED trial (final attempt status 'fail' or 'error') gets exactly ONE bucket: the first rule that fires.

  5a Harness / Infra Error        status == 'error' OR termination_reason in {'infra_error', 'max_turns'}
  4 Simulator / Ambiguity Breakdown   audit.sim_drift_evidence(...) fires OR audit.has_uncertainty(...)
  2 Tool Schema / Arg Error       a WRITE tool call returned "Error: ..." and no LATER call to the same tool name
                                  succeeded (the agent never recovered)
  1 Policy / Reasoning Violation  replaying the successful write calls in order on a fresh env, at least one
                                  violates policy_rules.check_action (evaluated on the DB *before* that call)
  5b Harness / Infra Error        some TOOL message contains "[truncated by harness]" AND the trajectory has no
                                  successful write call (the agent never saw the data it needed)
  3 Context / State Tracking Loss  the agent performed FEWER successful write calls than the golden answer has,
                                  or wrote to an order that no golden action touches
  Other                           none of the above (should stay < 15 %)

Evaluation order: 5a -> 4 -> 2 -> 1 -> 5b -> 3 -> Other (MECE by construction).
"""
from __future__ import annotations

from collections import Counter

from benchmarks.tau2_bench_lite import RetailEnv, WRITE_TOOLS, load_fresh_db

from . import audit
from .common import FAILURE_BUCKETS, OTHER_BUCKET, tool_calls_with_results, tool_messages
from .ofat import final_attempts
from .policy_rules import check_action

TRUNC = "[truncated by harness]"


def classify_failure(rec: dict, task: dict, rules: dict, fresh_db: dict | None = None) -> tuple[str, str]:
    """Return (bucket, evidence) for ONE failed final attempt."""
    fresh_db = fresh_db or load_fresh_db()
    calls = tool_calls_with_results(rec)
    good_writes = audit.successful_write_calls(rec)
    # Rule 5a — Harness / Infra Error: the attempt itself is an infra failure.
    if rec["status"] == "error" or rec.get("termination_reason") in ("infra_error", "max_turns"):
        return ("Harness / Infra Error",
                f"status={rec['status']!r}, termination_reason={rec.get('termination_reason')!r}")

    # Rule 4 — Simulator / Ambiguity Breakdown.
    drift = audit.sim_drift_evidence(rec, task, fresh_db, rules)
    if drift or audit.has_uncertainty(rec, rules):
        return "Simulator / Ambiguity Breakdown", drift or "user uncertainty marker in the conversation"

    # Rule 2 — Tool Schema / Arg Error: a write call errored and was never retried successfully.
    for index, (call, result) in enumerate(calls):
        if call.get("name") in WRITE_TOOLS and str(result).startswith("Error:"):
            recovered = any(
                later.get("name") == call.get("name") and not str(later_result).startswith("Error:")
                for later, later_result in calls[index + 1:])
            if not recovered:
                return "Tool Schema / Arg Error", f"{call.get('name')} failed and was never recovered"

    # Rule 1 — Policy / Reasoning Violation: replay successful writes and check policy before each one.
    env = RetailEnv()
    for call in good_writes:
        violations = check_action(env.db, call["name"], call["arguments"])
        if violations:
            return "Policy / Reasoning Violation", f"{call['name']} violates {violations[0]}"
        env.call(call["name"], call["arguments"])

    # Rule 5b — Harness / Infra Error: truncated data and the agent never wrote anything.
    if not good_writes and any(TRUNC in str(message.get("content", "")) for message in tool_messages(rec)):
        return "Harness / Infra Error", "tool output truncated by the harness and no successful write was made"

    # Rule 3 — Context / State Tracking Loss: fewer writes than golden, or writing to an unrelated order.
    golden_actions = task.get("golden_actions", [])
    golden_orders = {action["arguments"].get("order_id") for action in golden_actions}
    written_orders = {call["arguments"].get("order_id") for call in good_writes}
    if len(good_writes) < len(golden_actions) or (written_orders - golden_orders):
        return ("Context / State Tracking Loss",
                f"{len(good_writes)} successful writes vs {len(golden_actions)} golden actions")

    return OTHER_BUCKET, "no rule matched"


def failure_breakdown(records: list[dict], tasks: dict, rules: dict) -> list[dict]:
    """One row per failed trial, sorted by (task_id, trial): task_id, trial, attempt, status, bucket, evidence."""
    fresh = load_fresh_db()
    rows = []
    for (tid, trial), r in sorted(final_attempts(records).items()):
        if r["status"] == "pass":
            continue
        bucket, ev = classify_failure(r, tasks[tid], rules, fresh)
        rows.append({"task_id": tid, "trial": trial, "attempt": r["attempt"], "status": r["status"],
                     "bucket": bucket, "evidence": ev})
    return rows


def prioritise(rows: list[dict], leverage: dict[str, float]) -> list[dict]:
    """Frequency x Fix-Leverage matrix. One row per bucket in FAILURE_BUCKETS + [OTHER_BUCKET] with keys
    bucket, count, share (= count / total failures, round 4), leverage, priority_score (= share * leverage,
    round 4), rank (1 = highest score; ties broken by higher count, then bucket name). Sorted by rank."""
    total = len(rows)
    counts = Counter(row["bucket"] for row in rows)
    ranked = []
    for bucket in FAILURE_BUCKETS + [OTHER_BUCKET]:
        count = counts.get(bucket, 0)
        share = round(count / total, 4) if total else 0.0
        leverage_value = leverage.get(bucket, 0.0)
        ranked.append({"bucket": bucket, "count": count, "share": share, "leverage": leverage_value,
                       "priority_score": round(share * leverage_value, 4)})
    ranked.sort(key=lambda row: (-row["priority_score"], -row["count"], row["bucket"]))
    return [{"rank": rank, "bucket": row["bucket"], "count": row["count"], "share": row["share"],
             "leverage": row["leverage"], "priority_score": row["priority_score"]}
            for rank, row in enumerate(ranked, start=1)]
