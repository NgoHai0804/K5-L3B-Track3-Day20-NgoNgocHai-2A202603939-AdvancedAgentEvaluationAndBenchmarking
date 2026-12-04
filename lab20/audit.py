"""Block 1 — Audit the 60-trajectory calibration slice.

Input : calibration/retail_60_trajectories.jsonl  (scored by the LEGACY v0.2.4 projection checker!)
        calibration/peer_audit_6.csv               (teammate B's double-audit of 6 trajectories = 10%)
Output: reports/audit_60_trajectories.csv, reports/audit_label_stats.csv, reports/audit_adjudication.csv,
        reports/audit_exclusions.json, slices/retail_dev_clean_task_ids.json

Labelling contract (ONE root-cause label per trajectory, first matching rule in this precedence wins):

  1. Env-Flake            (a) the trajectory started from a dirty DB: initial_db_hash != hash of a fresh DB, or
                          (b) a TOOL message whose content starts with "Error:" contains an infra marker
                              AND the strict re-check of the trajectory is a FAIL.
  2. Simulator-Drift      any of: (a) a USER message mentions an order id (regex) that does not belong to the
                          task's user in the fresh DB; (b) a USER message contains a persona-break marker;
                          (c) premature stop: the last user message contains the stop token and the last
                          assistant message BEFORE it does not contain a closing marker (or there is none).
  3. Ambiguous-Instruction  TASK-level. Consider the task's trajectories that are not (1)/(2). If at least one of
                          them has a USER message with an uncertainty marker AND their strict replayed end-state
                          hashes take >= 2 distinct values, all of them are Ambiguous-Instruction.
  4. Checker-Bug          (a) TASK-level: the golden answer is invalid (see ``golden_problems``), or
                          (b) the legacy reward (``checker.reward``) disagrees with the strict re-check.
  5. Valid                otherwise.

Actions: Valid->Keep, Ambiguous-Instruction->Exclude, Simulator-Drift->Flag, Env-Flake->Rerun,
         Checker-Bug->Exclude when the golden is invalid, otherwise "Patch Checker" (the pinned v0.3.1 strict
         checker already fixes the legacy false positive, so the task stays).
"""
from __future__ import annotations

import random
import re
import statistics
from collections import Counter, defaultdict

from benchmarks.tau2_bench_lite import (RetailEnv, WRITE_TOOLS, end_state_hash, fresh_db_hash, golden_final_db,
                                        load_fresh_db, load_tasks)

from .common import (AUDIT_LABELS, CALIBRATION, CONFIG, REPORTS, SLICES, load_yaml, read_csv, read_jsonl,
                     tool_calls_with_results, tool_messages, user_messages, write_csv, write_json)
from .policy_rules import ALLOWED_CANCEL_REASONS, check_action

AUDIT_COLUMNS = ["trajectory_id", "task_id", "raw_status", "audit_label", "action", "evidence_note",
                 "triage_priority", "strict_status"]


# ----------------------------------------------------------------------------------------- re-check
def successful_write_calls(traj: dict) -> list[dict]:
    """Write tool calls (name in WRITE_TOOLS) whose LOGGED result does not start with "Error", in order.
    A call that errored (bad args, 429, timeout...) never touched the DB and must not be replayed."""
    return [call for call, result in tool_calls_with_results(traj)
            if call.get("name") in WRITE_TOOLS and not str(result).startswith("Error")]


def replay_end_state_hash(traj: dict) -> str:
    """Strict end-state hash obtained by replaying the successful write calls on a FRESH environment."""
    env = RetailEnv()
    for call in successful_write_calls(traj):
        env.call(call["name"], call["arguments"])
    return end_state_hash(env.db)


def golden_problems(task: dict) -> list[str]:
    """Why the golden answer of ``task`` is invalid ([] if it is valid).

    * replay the golden actions in order on a fresh RetailEnv; BEFORE each action run
      ``check_action(env.db, name, arguments)``; every violation -> "golden <name> violates <rule>"
    * every intent that carries an explicit ``order_id`` must be served by a golden write action on that same
      order_id — except a cancel intent whose reason is not allowed (correct answer = refuse);
      otherwise -> "no golden action on <order_id> requested by the user"
    """
    problems: list[str] = []
    env = RetailEnv()
    golden_actions = task.get("golden_actions", [])
    for action in golden_actions:
        for rule in check_action(env.db, action["name"], action["arguments"]):
            problems.append(f"golden {action['name']} violates {rule}")
        env.call(action["name"], action["arguments"])
    served_order_ids = {action["arguments"].get("order_id") for action in golden_actions}
    for intent in task.get("intents", []):
        order_id = intent.get("order_id")
        if order_id is None:
            continue
        if intent.get("type") == "cancel" and intent.get("reason") not in ALLOWED_CANCEL_REASONS:
            continue  # correct answer is to refuse: no golden action expected
        if order_id not in served_order_ids:
            problems.append(f"no golden action on {order_id} requested by the user")
    return problems


# ---------------------------------------------------------------------------------------- detectors
def env_flake_evidence(traj: dict, strict_pass: bool, fresh_hash: str, rules: dict) -> str | None:
    """Rule 1. Return a short evidence string or None."""
    if traj.get("initial_db_hash") != fresh_hash:
        return f"dirty initial DB hash {traj.get('initial_db_hash')} != fresh {fresh_hash}"
    if not strict_pass:
        for message in tool_messages(traj):
            content = str(message.get("content", ""))
            if content.startswith("Error:") and any(
                    marker in content.lower() for marker in rules["infra_markers"]):
                return f"infra error caused the failure: {content[:80]}"
    return None


def sim_drift_evidence(traj: dict, task: dict, fresh_db: dict, rules: dict) -> str | None:
    """Rule 2. Return a short evidence string or None."""
    owned_order_ids = set(fresh_db["users"][task["user_id"]].get("orders", []))
    for text in user_messages(traj):
        lowered = text.lower()
        for order_id in re.findall(rules["order_id_regex"], text):
            if order_id not in owned_order_ids:
                return f"simulator mentions unknown order id {order_id}"
        for marker in rules["persona_break_markers"]:
            if marker in lowered:
                return f"persona break marker {marker!r} in a user message"
    messages = traj["messages"]
    last_user = next((i for i in range(len(messages) - 1, -1, -1) if messages[i]["role"] == "user"), None)
    if last_user is not None and rules["stop_token"] in (messages[last_user].get("content") or ""):
        last_assistant = next((messages[i].get("content") or "" for i in range(last_user - 1, -1, -1)
                               if messages[i]["role"] == "assistant"), None)
        if last_assistant is None or not any(
                marker in last_assistant.lower() for marker in rules["closing_markers"]):
            return "premature stop: no closing marker before the stop token"
    return None


def has_uncertainty(traj: dict, rules: dict) -> bool:
    return any(mk in txt.lower() for txt in user_messages(traj) for mk in rules["uncertainty_markers"])


# ------------------------------------------------------------------------------------------- triage
def robust_z(values: list[float]) -> list[float]:
    """Modified z-score (Iglewicz & Hoaglin): 0.6745 * (x - median) / MAD, MAD = median(|x - median|).
    If MAD == 0 return all zeros."""
    median = statistics.median(values)
    mad = statistics.median([abs(value - median) for value in values])
    if mad == 0:
        return [0.0 for _ in values]
    return [0.6745 * (value - median) / mad for value in values]


def triage(trajs: list[dict], rules: dict) -> dict[str, int]:
    """Priority per trajectory_id:
      1 = raw_status fail (read 100%)
      2 = suspicious pass: user turns (= number of USER messages) <= suspicious_max_user_turns, OR no successful
          write call, OR |robust z| of total agent tokens (input + output) > robust_z_threshold. The z-scores are
          computed over ALL trajectories of the slice.
      3 = random sample of the remaining passes: ``random.Random(seed).sample(sorted(remaining_ids), k)``
          (k = min(random_sample_size, len(remaining)))
      4 = remaining passes (covered by the automated rules only)
    """
    cfg = rules["triage"]
    priorities: dict[str, int] = {}
    for traj in trajs:
        if traj["raw_status"] == "fail":
            priorities[traj["trajectory_id"]] = 1

    total_tokens = [t["agent_tokens"]["input"] + t["agent_tokens"]["output"] for t in trajs]
    z_scores = {t["trajectory_id"]: z for t, z in zip(trajs, robust_z(total_tokens))}

    remaining: list[str] = []
    for traj in trajs:
        if traj["raw_status"] == "fail":
            continue
        traj_id = traj["trajectory_id"]
        n_user_turns = sum(m["role"] == "user" for m in traj["messages"])
        suspicious = (n_user_turns <= cfg["suspicious_max_user_turns"]
                      or not successful_write_calls(traj)
                      or abs(z_scores[traj_id]) > cfg["robust_z_threshold"])
        if suspicious:
            priorities[traj_id] = 2
        else:
            remaining.append(traj_id)

    rng = random.Random(cfg["random_seed"])
    sample = rng.sample(sorted(remaining), min(cfg["random_sample_size"], len(remaining)))
    for traj_id in sample:
        priorities[traj_id] = 3
    for traj_id in remaining:
        priorities.setdefault(traj_id, 4)
    return priorities


# ------------------------------------------------------------------------------------------ labelling
def label_trajectories(trajs: list[dict], tasks: dict, rules: dict) -> list[dict]:
    """Apply the labelling contract (module docstring). Return one row per trajectory with the keys of
    AUDIT_COLUMNS, in the input order. ``raw_status``/``strict_status`` are "pass"/"fail".
    ``evidence_note`` must be non-empty for every label and must say WHY (ids, hashes, markers...)."""
    fresh_hash, fresh_db = fresh_db_hash(), load_fresh_db()
    prio = triage(trajs, rules)
    golden_hash, golden_bad = {}, {}
    for tid in {t["task_id"] for t in trajs}:
        golden_hash[tid] = end_state_hash(golden_final_db(tasks[tid]))
        golden_bad[tid] = golden_problems(tasks[tid])

    rows, info = [], {}
    # Block 1.9 — strict re-check: replay successful writes on a fresh env and run the detectors.
    for traj in trajs:
        task = tasks[traj["task_id"]]
        replayed = replay_end_state_hash(traj)
        strict_pass = replayed == golden_hash[traj["task_id"]]
        info[traj["trajectory_id"]] = {
            "replayed": replayed,
            "strict_pass": strict_pass,
            "strict_status": "pass" if strict_pass else "fail",
            "env_ev": env_flake_evidence(traj, strict_pass, fresh_hash, rules),
            "drift_ev": sim_drift_evidence(traj, task, fresh_db, rules),
            "uncertain": has_uncertainty(traj, rules),
        }

    # Block 1.10 — task-level Ambiguous-Instruction (rule 3).
    ambiguous: set[str] = set()
    by_task: dict[str, list[dict]] = defaultdict(list)
    for traj in trajs:
        by_task[traj["task_id"]].append(traj)
    for group in by_task.values():
        clean = [t for t in group
                 if info[t["trajectory_id"]]["env_ev"] is None
                 and info[t["trajectory_id"]]["drift_ev"] is None]
        if clean and any(info[t["trajectory_id"]]["uncertain"] for t in clean):
            if len({info[t["trajectory_id"]]["replayed"] for t in clean}) >= 2:
                ambiguous.update(t["trajectory_id"] for t in clean)

    # Block 1.11 — apply the precedence, choose the action and write the evidence.
    for traj in trajs:
        traj_id = traj["trajectory_id"]
        task_id = traj["task_id"]
        record = info[traj_id]
        if record["env_ev"] is not None:
            label, action, evidence = "Env-Flake", "Rerun", record["env_ev"]
        elif record["drift_ev"] is not None:
            label, action, evidence = "Simulator-Drift", "Flag", record["drift_ev"]
        elif traj_id in ambiguous:
            label, action = "Ambiguous-Instruction", "Exclude"
            evidence = "task-level ambiguity: uncertainty marker + >= 2 distinct strict end states"
        else:
            legacy = traj.get("checker", {}).get("reward")
            strict_int = 1 if record["strict_pass"] else 0
            golden_invalid = bool(golden_bad[task_id])
            if golden_invalid:
                label, action = "Checker-Bug", "Exclude"
                evidence = "golden answer invalid: " + "; ".join(golden_bad[task_id])
            elif legacy is not None and int(legacy) != strict_int:
                label, action = "Checker-Bug", "Patch Checker"
                evidence = (f"legacy reward {legacy} != strict re-check {strict_int} "
                            "(legacy projection misses non-status changes)")
            else:
                label, action = "Valid", "Keep"
                evidence = "no anomaly: strict replay matches golden and the legacy reward agrees"
        rows.append({"trajectory_id": traj_id, "task_id": task_id, "raw_status": traj["raw_status"],
                     "audit_label": label, "action": action, "evidence_note": evidence,
                     "triage_priority": prio[traj_id], "strict_status": record["strict_status"]})
    return rows


# --------------------------------------------------------------------------------------- adjudication
def cohen_kappa(a: list[str], b: list[str]) -> float:
    """Cohen's kappa for two raters over the same items. p_o = observed agreement,
    p_e = sum over labels of p_a(label) * p_b(label). If p_e == 1 return 1.0."""
    n = len(a)
    if n == 0:
        return 1.0
    p_o = sum(x == y for x, y in zip(a, b)) / n
    p_e = sum((a.count(label) / n) * (b.count(label) / n) for label in set(a) | set(b))
    if p_e == 1:
        return 1.0
    return (p_o - p_e) / (1 - p_e)


def adjudicate(rows: list[dict], peer: list[dict]) -> tuple[list[dict], list[dict], float]:
    """Merge teammate B's labels for the double-audited trajectories.

    Rule: agree -> keep; disagree and EITHER says Ambiguous-Instruction -> Ambiguous-Instruction (action Exclude,
    evidence prefixed "adjudicated: expert unsure;"); otherwise keep the primary (evidence-backed) label.
    Returns (updated rows [new list, same order], adjudication rows, kappa computed on the ORIGINAL labels).
    Adjudication row keys: trajectory_id, primary_label, peer_label, final_label, rule
    (rule in {"agree", "ambiguity-wins", "evidence-wins"}).
    """
    peer_label_by_id = {p["trajectory_id"]: p["audit_label"] for p in peer}
    updated_rows, adjudication, primary_labels, peer_labels = [], [], [], []
    for row in rows:
        traj_id = row["trajectory_id"]
        if traj_id not in peer_label_by_id:
            updated_rows.append(row)
            continue
        primary = row["audit_label"]
        peer_label = peer_label_by_id[traj_id]
        primary_labels.append(primary)
        peer_labels.append(peer_label)
        if primary == peer_label:
            final_label, rule = primary, "agree"
            new_row = row
        elif "Ambiguous-Instruction" in (primary, peer_label):
            final_label, rule = "Ambiguous-Instruction", "ambiguity-wins"
            new_row = {**row, "audit_label": final_label, "action": "Exclude",
                       "evidence_note": "adjudicated: expert unsure; " + row["evidence_note"]}
        else:
            final_label, rule = primary, "evidence-wins"
            new_row = row
        updated_rows.append(new_row)
        adjudication.append({"trajectory_id": traj_id, "primary_label": primary, "peer_label": peer_label,
                             "final_label": final_label, "rule": rule})
    return updated_rows, adjudication, cohen_kappa(primary_labels, peer_labels)


def exclusions(rows: list[dict]) -> list[dict]:
    """Task-level exclusion log: every task with at least one row whose action is 'Exclude'.
    reason = "Ambiguous-Instruction" if any of those rows is Ambiguous-Instruction else "Checker-Bug".
    Each entry: {"id": task_id, "reason": ..., "trajectories": sorted ids of the Exclude rows}. Sorted by id."""
    excluded_by_task: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if row["action"] == "Exclude":
            excluded_by_task[row["task_id"]].append(row)
    out = []
    for task_id in sorted(excluded_by_task):
        group = excluded_by_task[task_id]
        reason = ("Ambiguous-Instruction" if any(r["audit_label"] == "Ambiguous-Instruction" for r in group)
                  else "Checker-Bug")
        out.append({"id": task_id, "reason": reason,
                    "trajectories": sorted(r["trajectory_id"] for r in group)})
    return out


def label_stats(rows: list[dict]) -> list[dict]:
    n = len(rows)
    c = Counter(r["audit_label"] for r in rows)
    return [{"audit_label": l, "count": c[l], "share": round(c[l] / n, 4)} for l in AUDIT_LABELS]


def run_block1() -> dict:
    rules = load_yaml(CONFIG / "audit_rules.yaml")
    trajs = read_jsonl(CALIBRATION / "retail_60_trajectories.jsonl")
    tasks = load_tasks()
    rows = label_trajectories(trajs, tasks, rules)
    rows, adj, kappa = adjudicate(rows, read_csv(CALIBRATION / "peer_audit_6.csv"))
    excl = exclusions(rows)
    write_csv(REPORTS / "audit_60_trajectories.csv", rows, AUDIT_COLUMNS)
    write_csv(REPORTS / "audit_label_stats.csv", label_stats(rows), ["audit_label", "count", "share"])
    write_csv(REPORTS / "audit_adjudication.csv", adj,
              ["trajectory_id", "primary_label", "peer_label", "final_label", "rule"])
    write_json(REPORTS / "audit_exclusions.json", {"cohen_kappa_double_audit": round(kappa, 4), "exclusions": excl})
    dev = read_json_ids(SLICES / "retail_dev_task_ids.json")
    excluded = {e["id"] for e in excl}
    write_json(SLICES / "retail_dev_clean_task_ids.json",
               {"slice": "retail_dev_clean", "benchmark": "tau2-bench-retail", "derived_from": "retail_dev_task_ids.json",
                "excluded": sorted(excluded), "task_ids": [t for t in dev if t not in excluded]})
    return {"rows": rows, "kappa": kappa, "exclusions": excl}


def read_json_ids(path) -> list[str]:
    import json
    data = json.loads(path.read_text())
    return data["task_ids"] if isinstance(data, dict) else data
