# HƯỚNG DẪN CHI TIẾT LAB 20 — Advanced Agent Evaluation & Benchmarking

> Bài cá nhân (L3A/L3B). Mục tiêu: hoàn thành các khối `TODO` trong code, tạo 4 nhóm
> artefact cho milestone C-M1, đóng băng baseline. Tài liệu này đi kèm
> [README.md](README.md), [SUBMISSION.md](SUBMISSION.md), [RUBRIC.md](RUBRIC.md),
> [CHECKPOINTS.md](CHECKPOINTS.md), [RULES.md](RULES.md) — đọc các file đó trước.

---

## 0. Bản đồ tổng quan

### 0.1 Kiến trúc và luồng chạy

```
benchmarks/tau2_bench_lite/   Snapshot benchmark đã PIN — KHÔNG sửa (tree hash bị kiểm tra)
agent_harness/                Harness phát hành — KHÔNG sửa trước khi đóng băng (PIN.json)
eval_runner/runner.py         Runner: chạy task, ghi results.jsonl (1 dòng = 1 ATTEMPT)
lab20/                        TODO của học viên
config/                       guardrails, models, pricing, audit_rules, fix_leverage, sprint_plan
slices/                       task IDs, reference_score, SHA256SUMS
calibration/                  60 trajectories + peer_audit_6.csv + sim_health_log.jsonl
reports/, runs/               ĐẦU RA
```

Luồng `python -m lab20 all --team <id>` chạy theo thứ tự:
`preflight → audit → ofat → baseline → manifest → report`.

Phụ thuộc bắt buộc:
`audit` phải chạy **trước** `baseline` (baseline cần `slices/retail_dev_clean_task_ids.json`).
`preflight` phải chạy **trước** `report` (report kiểm tra `reports/preflight.json` + tính toàn vẹn slice).

### 0.2 Artefact phải nộp (giữ đúng đường dẫn)

```
baseline_manifest.yaml
report_individual.md
reports/audit_60_trajectories.csv
reports/ofat_attribution.csv
reports/waterfall_gap.png
reports/failure_breakdown.csv
reports/manual_audit_notes.md
runs/
```

Nộp kèm (để tái lập/chấm tự động): `slices/retail_dev_clean_task_ids.json`,
`reports/audit_exclusions.json`, `reports/ofat_commentary.md`,
`reports/baseline_metrics.json`, `reports/failure_priority.csv`.

### 0.3 Quy tắc bất biến (vi phạm = 0 điểm Gate tương ứng)

- [x] **KHÔNG sửa** bất kỳ file trong `benchmarks/tau2_bench_lite/` (tree hash so với `PIN.json`).
- [x] **KHÔNG sửa** `agent_harness/` trước C-M1 (release hash so với `agent_harness/PIN.json`).
- [x] **KHÔNG sửa** `slices/retail_dev_task_ids.json`, `slices/bfcl_fallback_task_ids.json`, `slices/reference_score.json`, `slices/SHA256SUMS`.
- [x] **KHÔNG commit** `.env`, API key, `.venv`.
- [x] Chỉ hoàn thành `TODO`; không chỉnh dữ liệu/đáp án tham chiếu để khớp kết quả.

### 0.4 Bảng theo dõi tiến độ TODO (40 TODO)

- [x] Pre-flight 1 — `eval_runner/runner.py` — budget cap cứng
- [x] Pre-flight 2 — `eval_runner/runner.py` — reset DB mỗi attempt
- [x] Pre-flight 3 — `lab20/preflight.py::verify_pilot`
- [x] Pre-flight 4 — `lab20/preflight.py::should_fallback`
- [x] Block 1.1 — `lab20/policy_rules.py::check_action`
- [x] Block 1.2 — `lab20/audit.py::successful_write_calls`
- [x] Block 1.3 — `lab20/audit.py::replay_end_state_hash`
- [x] Block 1.4 — `lab20/audit.py::golden_problems`
- [x] Block 1.5 — `lab20/audit.py::env_flake_evidence`
- [x] Block 1.6 — `lab20/audit.py::sim_drift_evidence`
- [x] Block 1.7 — `lab20/audit.py::robust_z`
- [x] Block 1.8 — `lab20/audit.py::triage`
- [x] Block 1.9 — `lab20/audit.py::label_trajectories` (strict re-check)
- [x] Block 1.10 — `lab20/audit.py::label_trajectories` (ambiguity rule)
- [x] Block 1.11 — `lab20/audit.py::label_trajectories` (final label + evidence)
- [x] Block 1.12 — `lab20/audit.py::cohen_kappa`
- [x] Block 1.13 — `lab20/audit.py::adjudicate`
- [x] Block 1.14 — `lab20/audit.py::exclusions`
- [x] Block 2.1 — `lab20/ofat.py::build_ofat_plan`
- [x] Block 2.2 — `lab20/ofat.py::validate_ofat_plan`
- [x] Block 2.3 — `lab20/ofat.py::final_attempts`
- [x] Block 2.4 — `lab20/ofat.py::run_ofat`
- [x] Block 2.5 — `lab20/ofat.py::attribution_table`
- [x] Block 2.6 — `lab20/ofat.py::commentary`
- [x] Block 3.1 — `lab20/metrics.py::pass_hat_k`
- [x] Block 3.2 — `lab20/metrics.py::per_task_counts`
- [x] Block 3.3 — `lab20/metrics.py::bootstrap_ci`
- [x] Block 3.4 — `lab20/metrics.py::wilson_ci`
- [x] Block 3.5 — `lab20/metrics.py::agent_cost_usd`
- [x] Block 3.6 — `lab20/metrics.py::sim_cost_usd`
- [x] Block 3.7 — `lab20/metrics.py::unit_economics`
- [x] Block 3.8 — `lab20/failures.py::classify_failure` (rules 5a, 4)
- [x] Block 3.9 — `lab20/failures.py::classify_failure` (rule 2)
- [x] Block 3.10 — `lab20/failures.py::classify_failure` (rule 1)
- [x] Block 3.11 — `lab20/failures.py::classify_failure` (rule 5b, 3, Other)
- [x] Block 3.12 — `lab20/failures.py::prioritise`
- [x] Block 3.13 — `lab20/manifest.py::compute_budget_cap`
- [x] Block 3.14 — `lab20/manifest.py::build_manifest`
- [x] Block 3.15 — `lab20/manifest.py::validate_manifest`

---

## 1. Checkpoint 0 — Chuẩn bị môi trường (làm trước khi viết detector)

### 1.1 Cài đặt

Windows PowerShell, chạy trong thư mục lab:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.lock
Copy-Item .env.example .env
pytest -q
```

- [x] `.venv` đã tạo và kích hoạt.
- [x] `pip install -r requirements.lock` chạy xong, không lỗi.
- [x] `pytest -q` chạy được (sẽ FAIL vì còn `NotImplementedError` — bình thường).

> `.env` chỉ chứa khóa giả, lab chạy **offline**. Tuyệt đối không commit `.env`.

### 1.2 Đọc tay ≥ 5 trajectory, tạo `reports/manual_audit_notes.md`

Đây là yêu cầu Gate 0 trong [CHECKPOINTS.md](CHECKPOINTS.md). Phải làm **trước khi**
viết detector để bạn hiểu dữ liệu thật.

Chọn ứng viên nhanh (dán vào PowerShell):

```powershell
.\.venv\Scripts\python.exe -c "import json; rows=[json.loads(l) for l in open('calibration/retail_60_trajectories.jsonl',encoding='utf-8')]; print('FAIL:',[r['trajectory_id'] for r in rows if r['raw_status']=='fail'][:10]); print('PASS<=2 turn:',[r['trajectory_id'] for r in rows if r['raw_status']=='pass' and sum(m['role']=='user' for m in r['messages'])<=2][:10])"
```

> Lưu ý: PowerShell không hỗ trợ heredoc `python - <<'PY'`; dùng `python -c "..."` như trên
> hoặc ghi script tạm rồi chạy. Nhớ dùng `.\.venv\Scripts\python.exe` sau khi đã tạo venv.

- [x] Đã đọc tay **tối thiểu 5 trajectory**.
- [x] Trong đó có **≥ 2 ca FAIL** và **≥ 1 ca PASS có ≤ 2 user turn**.
- [x] Đã tạo `reports/manual_audit_notes.md`, mỗi ca ghi: `trajectory_id`, **nhãn**, **trích dẫn bằng chứng** (câu tool/user cụ thể, marker, hash...).
- [x] Notes nêu rõ vì sao checker cũ (legacy v0.2.4) có thể chấm sai.

Gợi ý khung ghi:

```markdown
# Manual audit notes
## traj_XXX (retail_0NN, raw_status=fail)
- Nhãn dự đoán: ...
- Bằng chứng: "..." (role, nội dung), hash initial=... final=...
- Lý do: ...
```

---

## 2. Checkpoint 1 — Pre-flight (`python -m lab20 preflight`)

Mục tiêu: pin/checksum/lockfile/guardrails + pilot 3 task + quyết định fallback.
Đầu ra: `reports/preflight.json` và `runs/pilot_3tasks/`.

### 2.1 TODO Pre-flight 1 — budget cap cứng (`eval_runner/runner.py`)

Vị trí: đầu vòng lặp `for attempt ...` (2 dòng `raise NotImplementedError`).
Đặc tả: **dừng cả job trước khi chạy attempt** nếu
`spent >= max_budget_usd` **HOẶC** `spent + max_attempt_usd > max_budget_usd`.

Gợi ý:

```python
if spent >= max_budget_usd or spent + max_attempt_usd > max_budget_usd:
    raise BudgetExceeded()
```

- [x] Đã thay `raise NotImplementedError("TODO(Pre-flight 1 ...`).
- [x] `max_attempt_usd` khởi tạo `0.0` nên attempt đầu tiên vẫn chạy; sau đó cập nhật `max_attempt_usd = max(...)`.
- [x] Test `test_runner_pilot_is_clean_and_budget_is_hard` pass (`attempts == 1`).

### 2.2 TODO Pre-flight 2 — reset DB mỗi attempt

Đặc tả: mỗi attempt (kể cả retry) bắt đầu từ **DB sạch** với clock riêng.

Gợi ý: gọi `env.reset()` ngay trước khi tính `initial_hash`. `reset()` nạp deep-copy DB gốc.
Clock mặc định không ảnh hưởng hash vì `_meta` bị loại (volatile); nếu muốn "clock riêng",
gán `env.clock = lambda: seed` (giá trị nào cũng được, miễn không sửa `_meta`).

- [x] `env.reset()` được gọi mỗi attempt, trước `initial_hash = end_state_hash(env.db)`.
- [x] `initial_db_hash == fresh_db_hash()` cho mọi record.
- [x] Test `test_runner_resets_db_for_every_attempt_including_retries` pass.

### 2.3 TODO Pre-flight 3 — pilot check (`lab20/preflight.py::verify_pilot`)

Trả về `list[str]` các vấn đề (rỗng = OK). Kiểm tra:

1. `results.jsonl` tồn tại, có **đúng `expected_tasks` task id** phân biệt.
2. Mỗi record có **đủ field** trong `PILOT_REQUIRED` đúng kiểu; `status ∈ {pass,fail,error}`;
   `agent_tokens` có int `input/cached_input/output`; `sim_tokens` có `input/output`.
3. `initial_db_hash == fresh_db_hash()` cho **mọi** record (báo kèm `task_id/trial/attempt`).
4. Không record nào có `status == 'error'` hoặc `termination_reason == 'infra_error'`.

Gợi ý khung:

```python
import json
p = Path(out_dir) / "results.jsonl"
problems = []
if not p.exists():
    return [f"{p} missing"]
recs = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
ids = {r.get("task_id") for r in recs}
if len(ids) != expected_tasks:
    problems.append(f"expected {expected_tasks} distinct task ids, got {len(ids)}")
fresh = fresh_db_hash()
def _is_type(v, t): return isinstance(v, t) and not (isinstance(v, bool) and t is int)
for r in recs:
    tag = f"{r.get('task_id')}/{r.get('trial')}/{r.get('attempt')}"
    for k, t in PILOT_REQUIRED.items():
        if k not in r or not _is_type(r[k], t):
            problems.append(f"{tag}: field {k!r} missing or wrong type")
    if r.get("status") not in {"pass", "fail", "error"}:
        problems.append(f"{tag}: bad status {r.get('status')!r}")
    at = r.get("agent_tokens", {})
    if not all(_is_type(at.get(k), int) for k in ("input", "cached_input", "output")):
        problems.append(f"{tag}: agent_tokens keys invalid")
    st = r.get("sim_tokens", {})
    if not all(_is_type(st.get(k), int) for k in ("input", "output")):
        problems.append(f"{tag}: sim_tokens keys invalid")
    if r.get("initial_db_hash") != fresh:
        problems.append(f"{tag}: initial DB hash is not fresh")
    if r.get("status") == "error" or r.get("termination_reason") == "infra_error":
        problems.append(f"{tag}: environment problem")
return problems
```

- [x] Test `test_runner_pilot_is_clean_and_budget_is_hard`: `verify_pilot(...) == []`.
- [x] Test `test_verify_pilot_flags_dirty_db`: **đúng 1 vấn đề** và có chứa `task_id` bị sửa.
- [x] Lưu ý mỗi lỗi chỉ nên xuất hiện 1 lần cho 1 record để `len(probs) == 1` trong test.

### 2.4 TODO Pre-flight 4 — fallback rule (`should_fallback`)

Quy tắc: chuyển sang BFCL multi-turn **IFF**
(a) simulator lỗi **liên tục > `window_min` phút**, hoặc
(b) `spent_usd > budget_usd`.

Cách làm:
1. Sắp xếp `health_events` theo `ts` (`datetime.fromisoformat`, có tz).
2. Tìm các streak lỗi liên tiếp (`ok == False`); một event `ok == True` cắt streak.
3. Độ dài streak = `ts(last) - ts(first)` (phút). Lấy streak dài nhất.
4. `decision = longest_min > window_min or spent_usd > budget_usd`.
5. `reason` là câu tiếng Anh, **nêu số phút streak dài nhất (1 chữ số thập phân)** hoặc **số tiền budget**.

Gợi ý:

```python
from datetime import datetime
evs = sorted(health_events, key=lambda e: datetime.fromisoformat(e["ts"]))
longest, cur = 0.0, None
for e in evs:
    t = datetime.fromisoformat(e["ts"])
    if not e["ok"]:
        cur = cur or t
        longest = max(longest, (t - cur).total_seconds() / 60.0)
    else:
        cur = None
if spent_usd > budget_usd:
    return True, f"spend {spent_usd:.2f} USD exceeded budget {budget_usd:.2f} USD"
if longest > window_min:
    return True, f"user-simulator API down for {longest:.1f} min (> {window_min:g} min)"
return False, f"longest simulator failure streak {longest:.1f} min (<= {window_min:g} min); spend within budget"
```

- [x] Log mặc định (`spend=0, budget=15`) → `False` và `reason` chứa `"min"`.
- [x] 17 event lỗi trải 16 phút → `True`.
- [x] 16 event trải **đúng 15 phút** → `False` (điều kiện là **>** 15).
- [x] Danh sách rỗng + `spent > budget` → `True`.
- [x] Test `test_should_fallback` pass.

### 2.5 Chạy và nghiệm thu Pre-flight

```powershell
python -m lab20 preflight
```

- [x] `reports/preflight.json` được tạo; `ok: true`.
- [x] `pin.ok == true`, `harness_pin.ok == true`.
- [x] `lockfile.ok == true` (nếu mismatch: `pip install -r requirements.lock`).
- [x] Mọi `checksums` = true.
- [x] `pilot_problems == []`.
- [x] `fallback.use_bfcl_fallback` + lý do hợp lý.

---

## 3. Checkpoint 2 — Block 1: Audit 60 trajectory (`python -m lab20 audit`)

Đọc kỹ docstring đầu `lab20/audit.py` (thứ tự precedence) và `lab20/policy_rules.py`.
Đầu ra: `reports/audit_60_trajectories.csv`, `audit_label_stats.csv`,
`audit_adjudication.csv`, `audit_exclusions.json`, `slices/retail_dev_clean_task_ids.json`.

### 3.1 TODO Block 1.1 — policy rules (`lab20/policy_rules.py::check_action`)

Trả về **list sorted** các rule vi phạm cho **một** write action, đánh giá trên `db` = trạng thái
**TRƯỚC** action. Read/terminal tool → `[]`.

- `R0`: `order_id` không có trong `db["orders"]` (chỉ trả `["R0"]`, không xét tiếp).
- `R1` `cancel_pending_order`: order **không** `pending` HOẶC `reason` không nằm đúng trong `ALLOWED_CANCEL_REASONS` (lowercase, so khớp chính xác — `"No longer needed"` là vi phạm).
- `R2` `modify_pending_order_address`: order **không** `pending`.
- `R3` `return_delivered_order_items`: order **không** `delivered` HOẶC `payment_method_id` không phải **original** (`payment_history[0]["payment_method_id"]`; history rỗng ⇒ không có original) VÀ không phải gift card (`"gift_card_"` prefix) **thuộc user của order**.
- `R4` `exchange_delivered_order_items`: order **không** `delivered` HOẶC `item_ids`/`new_item_ids` rỗng hoặc **khác độ dài** HOẶC có vị trí mà new item không phải variant **available** của **cùng product** với old item cùng vị trí, hoặc **bằng** old item.

Gợi ý:

```python
def check_action(db, name, arguments):
    if name in ("cancel_pending_order", "modify_pending_order_address",
                "return_delivered_order_items", "exchange_delivered_order_items"):
        oid = arguments.get("order_id")
        order = db["orders"].get(oid)
        if order is None:
            return ["R0"]
        if name == "cancel_pending_order":
            if order["status"] != "pending" or arguments.get("reason") not in ALLOWED_CANCEL_REASONS:
                return ["R1"]
        elif name == "modify_pending_order_address":
            if order["status"] != "pending":
                return ["R2"]
        elif name == "return_delivered_order_items":
            hist = order.get("payment_history") or []
            orig = hist[0]["payment_method_id"] if hist else None
            pm = arguments.get("payment_method_id")
            user = db["users"][order["user_id"]]
            gift_ok = (isinstance(pm, str) and pm.startswith("gift_card_")
                       and pm in user["payment_methods"])
            if order["status"] != "delivered" or not (pm == orig or gift_ok):
                return ["R3"]
        elif name == "exchange_delivered_order_items":
            olds = arguments.get("item_ids") or []
            news = arguments.get("new_item_ids") or []
            if order["status"] != "delivered" or not olds or not news or len(olds) != len(news):
                return ["R4"]
            by_id = {it["item_id"]: it for it in order["items"]}
            for old, new in zip(olds, news):
                prod = db["products"][by_id[old]["product_id"]]
                var = prod["variants"].get(new)
                if old == new or var is None or not var["available"]:
                    return ["R4"]
    return []
```

- [x] `test_policy_rules` pass (đủ R0–R4, gồm `"No longer needed"` → R1).
- [x] `test_policy_rules_edge_cases` pass (item_ids rỗng, độ dài lệch, payment_history rỗng → R3).
- [x] Chỉ trả **1 rule id** cho mỗi action liên quan.

### 3.2 TODO Block 1.2 — successful write calls (`audit.py::successful_write_calls`)

Giữ write tool call (`name in WRITE_TOOLS`) mà **kết quả log không bắt đầu bằng `"Error"`**, đúng thứ tự.
Dùng `tool_calls_with_results(traj)`. Trả về list các **tool_call dict** (có `"id"`, `"name"`, `"arguments"`).

```python
def successful_write_calls(traj):
    return [tc for tc, res in tool_calls_with_results(traj)
            if tc.get("name") in WRITE_TOOLS and not str(res).startswith("Error")]
```

- [x] `test_successful_write_calls_skips_errored_calls` pass (bỏ `call_1` lỗi 429, giữ `call_2`).

### 3.3 TODO Block 1.3 — replay end state (`audit.py::replay_end_state_hash`)

```python
def replay_end_state_hash(traj):
    env = RetailEnv()
    for tc in successful_write_calls(traj):
        env.call(tc["name"], tc["arguments"])
    return end_state_hash(env.db)
```

- [x] Replay trên **env mới** (fresh DB), chỉ các write **thành công**.

### 3.4 TODO Block 1.4 — golden answer check (`audit.py::golden_problems`)

Trả về list vấn đề (rỗng = golden hợp lệ):

1. Replay `task["golden_actions"]` theo thứ tự trên `RetailEnv()` mới; **trước mỗi action**, gọi
   `check_action(env.db, name, arguments)`; mỗi vi phạm → `f"golden {name} violates {rule}"`.
2. Mỗi intent có `order_id` phải được phục vụ bởi một golden write action **trên cùng order_id** —
   **trừ** intent cancel có `reason` không hợp lệ (đáp án đúng là từ chối).
   Nếu thiếu → `f"no golden action on {order_id} requested by the user"`.

```python
def golden_problems(task):
    problems, env = [], RetailEnv()
    for a in task["golden_actions"]:
        for rule in check_action(env.db, a["name"], a["arguments"]):
            problems.append(f"golden {a['name']} violates {rule}")
        env.call(a["name"], a["arguments"])
    served = {a["arguments"].get("order_id") for a in task["golden_actions"]}
    for it in task.get("intents", []):
        oid = it.get("order_id")
        if oid is None:
            continue
        if it.get("type") == "cancel" and it.get("reason") not in ALLOWED_CANCEL_REASONS:
            continue
        if oid not in served:
            problems.append(f"no golden action on {oid} requested by the user")
    return problems
```

- [x] `test_golden_problems_on_valid_tasks_is_empty_for_most`: `0 < len(bad) <= 3` (vài task có golden sai = Checker-Bug).

### 3.5 TODO Block 1.5 — Env-Flake detector (`audit.py::env_flake_evidence`)

Rule 1 trả string bằng chứng hoặc `None`:
- (a) `traj["initial_db_hash"] != fresh_hash` (DB bẩn ban đầu), **hoặc**
- (b) có TOOL message bắt đầu `"Error:"` chứa `infra_markers` (case-insensitive) **VÀ** strict re-check của trajectory là FAIL.

```python
def env_flake_evidence(traj, strict_pass, fresh_hash, rules):
    if traj.get("initial_db_hash") != fresh_hash:
        return f"dirty initial DB hash {traj.get('initial_db_hash')}"
    if not strict_pass:
        for m in tool_messages(traj):
            c = str(m.get("content", ""))
            if c.startswith("Error:") and any(k in c.lower() for k in rules["infra_markers"]):
                return f"infra error then strict failure: {c[:80]}"
    return None
```

- [x] Chỉ bật khi strict re-check FAIL đối với nhánh (b).

### 3.6 TODO Block 1.6 — Simulator-Drift detector (`audit.py::sim_drift_evidence`)

Rule 2 trả string hoặc `None`, bất kỳ điều nào sau:
- (a) USER message chứa order id khớp `order_id_regex` **không thuộc** user của task trong `fresh_db`
  (`fresh_db["users"][task["user_id"]]["orders"]` là danh sách order id của user).
- (b) USER message chứa `persona_break_markers` (case-insensitive).
- (c) Premature stop: message USER **cuối** chứa `stop_token`, **và** message ASSISTANT ngay trước nó
  **không** chứa `closing_markers` (hoặc không có assistant nào).

Gợi ý:

```python
def sim_drift_evidence(traj, task, fresh_db, rules):
    users = fresh_db["users"][task["user_id"]]
    owned = set(users.get("orders", []))
    for txt in user_messages(traj):
        low = txt.lower()
        for oid in re.findall(rules["order_id_regex"], txt):
            if oid not in owned:
                return f"user mentions foreign order id {oid}"
        if any(mk in low for mk in rules["persona_break_markers"]):
            return "persona break in user message"
    msgs = traj["messages"]
    last_user = next((i for i in range(len(msgs) - 1, -1, -1) if msgs[i]["role"] == "user"), None)
    if last_user is not None and rules["stop_token"] in msgs[last_user]["content"]:
        prev_asst = next((msgs[i]["content"] for i in range(last_user - 1, -1, -1)
                          if msgs[i]["role"] == "assistant"), None)
        if prev_asst is None or not any(mk in prev_asst.lower() for mk in rules["closing_markers"]):
            return "premature stop: no closing marker before stop token"
    return None
```

- [x] `test_sim_drift_detectors` pass (foreign order id, premature stop, persona break; ca hợp lệ → None).

### 3.7 TODO Block 1.7 — robust z-score (`audit.py::robust_z`)

`0.6745 * (x - median) / MAD`, `MAD = median(|x - median|)`; `MAD == 0` → toàn bộ `0.0`.

```python
def robust_z(values):
    med = statistics.median(values)
    mad = statistics.median([abs(v - med) for v in values])
    if mad == 0:
        return [0.0] * len(values)
    return [0.6745 * (v - med) / mad for v in values]
```

- [x] `test_robust_z_and_kappa`: `z[2]==0`, `z[4]>3.5`, `z[0]<0`; `[5,5,5] → [0,0,0]`.

### 3.8 TODO Block 1.8 — triage (`audit.py::triage`)

Priority mỗi `trajectory_id`:
1. `raw_status == fail` (đọc 100%).
2. Suspicious pass: số USER message `<= suspicious_max_user_turns`, **HOẶC** không có successful write, **HOẶC** `|robust z|` của tổng agent token (`input + output`) `> robust_z_threshold`. z tính trên **toàn bộ** slice.
3. Mẫu ngẫu nhiên phần pass còn lại: `random.Random(seed).sample(sorted(remaining_ids), k)` với `k = min(random_sample_size, len(remaining))`.
4. Phần pass còn lại.

- [x] `test_block1_outputs_shape`: tổng priority-3 == `random_sample_size` (10).
- [x] Mọi `raw_status == "fail"` có priority 1.
- [x] Dùng đúng `random.Random(seed)` với `seed = rules["triage"]["random_seed"]` để tái lập.

### 3.9 TODO Block 1.9–1.11 — labelling (`audit.py::label_trajectories`)

Hàm đã có sẵn `fresh_hash`, `fresh_db`, `prio`, `golden_hash`, `golden_bad`. Bạn điền 3 khối:

**1.9 strict re-check:** với mỗi traj tính:
- `strict_status`: so `replay_end_state_hash(traj)` với `golden_hash[task_id]`.
- `env_flake_evidence(...)`, `sim_drift_evidence(...)`, `has_uncertainty(...)`.

**1.10 ambiguity rule (task-level):** với mỗi task, xét các traj **không** thuộc (1)/(2); nếu **ít nhất một**
có `has_uncertainty` **VÀ** strict end-state hash của chúng có **≥ 2 giá trị phân biệt** → tất cả các traj đó
gán `Ambiguous-Instruction`.

**1.11 final label + precedence:** thứ tự
`Env-Flake → Simulator-Drift → Ambiguous-Instruction → Checker-Bug → Valid`.
- Checker-Bug nếu `golden_bad[task_id]` không rỗng **HOẶC** legacy `checker.reward` khác strict re-check.
- Action: `Valid→Keep`, `Ambiguous-Instruction→Exclude`, `Simulator-Drift→Flag`, `Env-Flake→Rerun`,
  Checker-Bug: golden sai → `Exclude`, ngược lại → `Patch Checker`.
- Ghi row theo `AUDIT_COLUMNS` (`trajectory_id, task_id, raw_status, audit_label, action, evidence_note, triage_priority, strict_status`), **đúng thứ tự input**.
- `evidence_note` **bắt buộc khác rỗng cho mọi nhãn**, nêu rõ lý do (id/hash/marker).

- [x] `test_block1_outputs_shape`: 60 row, 60 id phân biệt, đủ **5 nhãn**, mọi `evidence_note` khác rỗng, priority hợp lệ.
- [x] Mọi row `action == "Exclude"` có `task_id` trong exclusion log.

### 3.10 TODO Block 1.12 — Cohen's kappa (`audit.py::cohen_kappa`)

`p_o` = tỉ lệ đồng ý; `p_e = Σ_label p_a(label)*p_b(label)`; nếu `p_e == 1` trả `1.0`; else `(p_o - p_e)/(1 - p_e)`.

- [x] `test_robust_z_and_kappa`: (1.0, 0.0, 0.5) cho 3 ca mẫu.

### 3.11 TODO Block 1.13 — adjudication (`audit.py::adjudicate`)

Với các traj được peer double-audit (`calibration/peer_audit_6.csv`, cột `trajectory_id, auditor, audit_label`):
- Đồng ý → giữ.
- Khác **và** một trong hai là `Ambiguous-Instruction` → `Ambiguous-Instruction`, action `Exclude`,
  evidence thêm tiền tố `"adjudicated: expert unsure; "`.
- Ngược lại giữ nhãn primary.
Trả `(rows mới cùng thứ tự, adjudication rows, kappa trên nhãn GỐC)`.
Adjudication row: `trajectory_id, primary_label, peer_label, final_label, rule` với `rule ∈ {"agree","ambiguity-wins","evidence-wins"}`.

- [x] `rows` giữ nguyên số lượng và thứ tự.
- [x] `kappa` tính trên nhãn trước adjudication.

### 3.12 TODO Block 1.14 — exclusion log (`audit.py::exclusions`)

Với mỗi task có ≥ 1 row action `Exclude`: `{"id", "reason", "trajectories"}`.
`reason = "Ambiguous-Instruction"` nếu có row Ambiguous-Instruction, ngược lại `"Checker-Bug"`.
`trajectories` = id các row Exclude (sorted). Sắp xếp theo `id`.

- [x] `audit_exclusions.json` có `cohen_kappa_double_audit` và `exclusions`.
- [x] `slices/retail_dev_clean_task_ids.json` = 50 − số task bị loại; không giao với `excluded`.

### 3.13 Chạy và nghiệm thu Audit

```powershell
python -m lab20 audit
```

- [x] In ra `kappa=...` và danh sách task bị loại.
- [x] `reports/audit_60_trajectories.csv` có 60 dòng + header.
- [x] 5 nhãn đều xuất hiện trong slice.
- [x] `reports/audit_exclusions.json`, `reports/audit_label_stats.csv`, `reports/audit_adjudication.csv` tồn tại.
- [x] `slices/retail_dev_clean_task_ids.json` tồn tại.

---

## 4. Checkpoint 3 — Block 2: OFAT Gap Attribution (`python -m lab20 ofat`)

Đọc docstring `lab20/ofat.py`. Bốn run:
```
Run 0 (Local)  team harness / local sim / team model
Run 1          ref harness  / local sim / team model   Δ_Harness   = Run1 - Run0
Run 2          ref harness  / ref sim   / team model   Δ_Simulator = Run2 - Run1
Run 3 (Ref)    ref harness  / ref sim   / ref model    Δ_Model     = Run3 - Run2
```
Cùng task-id file, cùng `n_trials`, **không** chạm budget cap. Điểm tính trên **số pass nguyên**
(final attempt của mỗi `(task, trial)`) để các Δ cộng **chính xác** bằng gap.

### 4.1 TODO Block 2.1 — OFAT plan (`build_ofat_plan`)

Trả 4 dict: `{"run", "harness", "simulator", "model", "changed_factor"}`.
Tên run: `"Run 0 (Local)", "Run 1", "Run 2", "Run 3 (Ref)"`. `changed_factor` None ở Run 0,
rồi theo `FACTORS = ("harness","simulator","model")`.

```python
def build_ofat_plan(local=None, ref=None):
    local = local or {"harness": "team", "simulator": "local", "model": "team"}
    ref = ref or {"harness": "ref", "simulator": "ref", "model": "ref"}
    names = ["Run 0 (Local)", "Run 1", "Run 2", "Run 3 (Ref)"]
    plan, cfg = [], dict(local)
    plan.append({"run": names[0], **cfg, "changed_factor": None})
    for i, f in enumerate(FACTORS, start=1):
        cfg = {**cfg, f: ref[f]}
        plan.append({"run": names[i], **cfg, "changed_factor": f})
    return plan
```

- [x] `[p["changed_factor"] for p in plan] == [None, "harness", "simulator", "model"]`.

### 4.2 TODO Block 2.2 — validate plan (`validate_ofat_plan`)

Trả list lỗi: sai số run, Run 0 phải None; giữa run i-1 và i **đúng 1** FACTOR khác và bằng `changed_factor`;
mỗi factor đổi **đúng 1 lần**; run cuối khác Run 0 ở mọi factor.

- [x] `test_ofat_plan_and_validation`: plan chuẩn `== []`; confounded và swapped đều báo lỗi.

### 4.3 TODO Block 2.3 — final attempts (`final_attempts`)

`{(task_id, trial): record có attempt cao nhất}`.

```python
def final_attempts(records):
    out = {}
    for r in records:
        key = (r["task_id"], r["trial"])
        if key not in out or r["attempt"] > out[key]["attempt"]:
            out[key] = r
    return out
```

- [x] `test_final_attempts_uses_last_attempt`: `fin[("a",0)]["status"]=="pass"`, `len==2`, `score==(1,2)`.

### 4.4 TODO Block 2.4 — run OFAT (`run_ofat`)

Dùng `eval_runner.run` cho mỗi plan item, thư mục `run{i}_h-<h>_s-<s>_m-<m>` dưới `out_root`.
Trả `[{**plan_item, "summary": summary_dict, "records": records}, ...]`.
Raise `ValueError` nếu: plan invalid, run nào `stopped_early`, hoặc **tập `(task_id, trial)`** giữa các run khác nhau.

Gợi ý:

```python
if validate_ofat_plan(plan):
    raise ValueError("invalid OFAT plan")
results, sets = [], []
for i, item in enumerate(plan):
    d = out_root / f"run{i}_h-{item['harness']}_s-{item['simulator']}_m-{item['model']}"
    s = run_eval("tau2-bench-retail", task_ids_file, n_trials, budget_per_run, d,
                 harness=item["harness"], simulator=item["simulator"], model=item["model"])
    if s["stopped_early"]:
        raise ValueError(f"{item['run']} stopped early (budget)")
    recs = read_jsonl(d / "results.jsonl")
    results.append({**item, "summary": s, "records": recs})
    sets.append(set(final_attempts(recs)))
if any(x != sets[0] for x in sets[1:]):
    raise ValueError("runs do not cover the same (task_id, trial) pairs")
return results
```

- [x] 4 run hoàn tất, cùng task set, không dừng sớm.
- [x] `runs/ofat/run0..run3/results.jsonl` + `summary.json` tồn tại.

### 4.5 TODO Block 2.5 — attribution table (`attribution_table`)

Rows = 4 run + 3 summary (`"Gap (Run 3 - Run 0)"`, `"Reference (GV)"`, `"Replication residual (Ref - Run 3)"`),
theo `OFAT_COLUMNS`. Mỗi run: `trials`, `passes` (số nguyên), `pass_1 = passes/trials` (round 4);
Run i>0: `delta_passes = passes_i - passes_{i-1}`, `delta_pass_1 = delta_passes/trials` (round 4),
`attribution = DELTA_NAMES[changed_factor]`; Run 0 để trống delta.
Gap row: `delta_passes = passes_3 - passes_0`. Reference row lấy từ `reference`.
Residual: `delta_passes = reference passes - passes_3`.
Raise `AssertionError` nếu `sum(delta) != gap` (số nguyên) hoặc `trials/task_set` khác reference.

- [x] `test_attribution_sums_exactly`: `[7,-2,14]`, gap `19`, residual `0`; sai `task_set_sha256` → AssertionError.
- [x] Dùng `task_set_sha256` từ summary để đối chiếu reference.

### 4.6 TODO Block 2.6 — commentary (`commentary`)

Một đoạn (Anh/Việt) **phải** nêu: pass^1 Run 0 và Run 3 + gap (điểm %); từng Δ kèm dấu và % đóng góp;
**layer lớn nhất theo |Δ|** và rằng sửa nó là **priority #1**; residual so với reference.
Grader tìm câu chứa `"priority #1"` và tên layer (`Harness`/`Simulator`/`Model`).

- [x] `test_attribution_sums_exactly`: câu chứa `priority #1` cũng chứa `"Model"` (với dữ liệu `[10,17,15,29]`, Δ_model=14 là lớn nhất).

### 4.7 Chạy và nghiệm thu OFAT

```powershell
python -m lab20 ofat
```

- [x] `reports/ofat_attribution.csv` đủ 7 dòng (4 run + 3 summary).
- [x] `reports/waterfall_gap.png` tồn tại (waterfall + dashed line reference).
- [x] `reports/ofat_commentary.md` nêu đúng layer lớn nhất = priority #1.
- [x] Δ các run cộng đúng bằng gap.

---

## 5. Checkpoint 4 — Block 3: Baseline & Manifest

### 5.1 TODO Block 3.1–3.4 — metrics độ tin cậy (`lab20/metrics.py`)

- **3.1 `pass_hat_k(c, n, k)`**: `C(c,k)/C(n,k)`; raise `ValueError` nếu không `0<=c<=n` và `1<=k<=n`.
  Dùng `math.comb`. `test_pass_hat_k` yêu cầu `pass_hat_k(3,4,2)==0.5`, `(3,4,4)==0.0`.
- **3.2 `per_task_counts(records)`**: `{task_id: (c, n)}` trên **final attempts**.
- **3.3 `bootstrap_ci(values, ...)`**: **đúng y hệt** docstring:
  ```python
  rng = np.random.default_rng(seed)
  idx = rng.integers(0, N, size=(n_boot, N))
  means = np.asarray(values)[idx].mean(axis=1)
  lo, hi = np.percentile(means, [100*alpha/2, 100*(1-alpha/2)])
  return float(lo), float(hi)
  ```
- **3.4 `wilson_ci(successes, total, z=Z95)`**: công thức Wilson; `wilson_ci(8,10)` ≈ `(0.4902, 0.9433)`.

- [x] `test_pass_hat_k` pass (kể cả các ca raise).
- [x] `test_cis` pass (đúng 0.4902/0.9433; bootstrap tất định và chứa mean).

### 5.2 TODO Block 3.5–3.7 — unit economics

- **3.5 `agent_cost_usd(rec, registry, pricing)`**: alias → snapshot; `agent_tokens.input` **đã gồm** `cached_input`:
  `((input-cached)*p.input + cached*p.cached_input + output*p.output) / 1e6`.
- **3.6 `sim_cost_usd(rec, registry, pricing)`**: `(sim.input*p.input + sim.output*p.output)/1e6` (không cache).
- **3.7 `unit_economics(records, registry, pricing)`**: trả dict **không làm tròn**, gồm:
  `n_attempts`, `n_trials`, `n_solved`; `agent_cost_total_usd` (mọi attempt kể cả retry/error);
  `eval_overhead_usd` (sim mọi attempt); `cost_per_solved_task_usd`; `wall_clock_total_sec`;
  `latency_per_solved_task_sec`; `p50_latency_sec`/`p95_latency_sec` (`np.percentile` linear, trên **solved trials**,
  latency 1 trial = **tổng** `wall_clock_sec` của mọi attempt của trial đó); `full_run_cost_usd`.
  `n_solved == 0` → các giá trị per-solved = `float('inf')`.

- [x] `test_costs_resolve_alias_and_cached_tokens` pass.
- [x] `test_unit_economics_counts_failures_and_retries`: `n_solved=2, n_attempts=4, n_trials=3`, `p50=9.0`.

### 5.3 TODO Block 3.8–3.11 — failure breakdown (`lab20/failures.py::classify_failure`)

Mỗi **FAILED trial** (final attempt `fail`/`error`) nhận **đúng 1** bucket, rule đầu tiên chạm.
Thứ tự: **5a → 4 → 2 → 1 → 5b → 3 → Other**. Trả `(bucket, evidence)`.

- **3.8 — 5a Harness/Infra & 4 Simulator:**
  - 5a: `status == 'error'` HOẶC `termination_reason ∈ {'infra_error','max_turns'}` → `"Harness / Infra Error"`.
  - 4: `audit.sim_drift_evidence(...)` bật HOẶC `audit.has_uncertainty(...)` → `"Simulator / Ambiguity Breakdown"`.
- **3.9 — rule 2 Tool Schema/Arg Error:** có WRITE tool call trả `"Error:..."` **và không** có call **sau đó cùng tên** thành công → `"Tool Schema / Arg Error"`.
- **3.10 — rule 1 Policy/Reasoning:** replay các successful write theo thứ tự trên fresh env, **trước mỗi call** chạy `check_action(env.db, ...)`; nếu vi phạm → `"Policy / Reasoning Violation"` (evidence nêu rule id).
- **3.11 — 5b, 3, Other:**
  - 5b: có TOOL message chứa `"[truncated by harness]"` **VÀ** không có successful write → `"Harness / Infra Error"`.
  - 3: số successful write **ít hơn** số golden action, **hoặc** ghi vào order mà **không** golden action nào chạm → `"Context / State Tracking Loss"`.
  - Ngược lại → `"Other"`.

Gợi ý khung (đặt theo đúng thứ tự, dùng `return` sớm):

```python
def classify_failure(rec, task, rules, fresh_db=None):
    fresh_db = fresh_db or load_fresh_db()
    calls = tool_calls_with_results(rec)
    good_writes = audit.successful_write_calls(rec)
    # 5a
    if rec["status"] == "error" or rec.get("termination_reason") in ("infra_error", "max_turns"):
        return "Harness / Infra Error", f"status={rec['status']}, reason={rec.get('termination_reason')}"
    # 4
    ev = audit.sim_drift_evidence(rec, task, fresh_db, rules)
    if ev or audit.has_uncertainty(rec, rules):
        return "Simulator / Ambiguity Breakdown", ev or "uncertainty marker"
    # 2
    for i, (tc, res) in enumerate(calls):
        if tc.get("name") in WRITE_TOOLS and str(res).startswith("Error:"):
            recovered = any(tc2.get("name") == tc["name"] and not str(r2).startswith("Error:")
                            for tc2, r2 in calls[i+1:])
            if not recovered:
                return "Tool Schema / Arg Error", f"{tc['name']} failed and never recovered"
    # 1
    env = RetailEnv()
    for tc in good_writes:
        viol = check_action(env.db, tc["name"], tc["arguments"])
        if viol:
            return "Policy / Reasoning Violation", f"{tc['name']} violates {viol[0]}"
        env.call(tc["name"], tc["arguments"])
    # 5b
    if any(TRUNC in str(m.get("content", "")) for m in tool_messages(rec)) and not good_writes:
        return "Harness / Infra Error", "truncated tool output, no successful write"
    # 3
    golden = task.get("golden_actions", [])
    golden_orders = {a["arguments"].get("order_id") for a in golden}
    wrote_orders = {tc["arguments"].get("order_id") for tc in good_writes}
    if len(good_writes) < len(golden) or (wrote_orders - golden_orders):
        return "Context / State Tracking Loss", "fewer/extra writes than golden"
    return "Other", "no rule matched"
```

- [x] `test_classify_failure_policy_violation`: bucket Policy, evidence chứa `"R1"`.

### 5.4 TODO Block 3.12 — prioritisation (`failures.py::prioritise`)

Một row / bucket trong `FAILURE_BUCKETS + [OTHER_BUCKET]`:
`bucket, count, share (=count/tổng lỗi, round 4), leverage, priority_score (=share*leverage, round 4), rank`.
`rank 1` = điểm cao nhất; tie: **count cao hơn trước**, rồi **tên bucket**. Sort theo rank.

- [x] `test_prioritise`: 6 row; rank1 = `FAILURE_BUCKETS[0]`; điểm 0.36 cho cả hạng 1 và 2; tie-break đúng.

### 5.5 TODO Block 3.13–3.15 — manifest (`lab20/manifest.py`)

- **3.13 `compute_budget_cap(full_run_cost_usd, sprint_plan)`**:
  `full_run_cost × (Σ full_runs + regression_runs) × (1 + safety_margin)`, **làm tròn LÊN cent**
  (round 6 chữ số trước khi ceil để tránh nhiễu float). Với sprint_plan: 3+3+2+1 = 9, margin 0.25.
  - [x] `compute_budget_cap(2.2645258, plan) == 25.48`.
  - [x] `compute_budget_cap(0.008, plan) == 0.09` (cẩn thận `9.000000000000002`; trừ epsilon hoặc dùng `Decimal`).
- **3.14 `build_manifest(...)`**: lấp **mọi** field theo template (đúng key, đúng thứ tự):
  - `benchmark.repo_commit_sha` ← `PIN.json` (chỉ khi tree hash còn khớp, else raise), `benchmark.name`,
    `task_ids_sha256` (sha256 của `retail_dev_task_ids.json` gốc, khớp `SHA256SUMS`), `total_tasks`, `evaluated_tasks` (sau loại trừ).
  - `harness.git_commit_sha` ← `harness_commit_sha()` + `sha_source` + `dirty`; `release_sha` + `release_tree_match`;
    `system_prompt_sha256` (file prompt của harness dùng cho baseline).
  - `models.target_model` / `user_simulator` ← **SNAPSHOT** (không alias) + params.
  - `protocol.k`, `n_trials`, `hard_budget_cap_usd_n21_n23`.
  - `baseline_metrics` ← rounded (rate 4dp, USD 4dp, giây 2dp).
  - `environment` ← python version + sha256 `requirements.lock` + phiên bản cài đặt (`check_lockfile`); **raise nếu lockfile fail**.
  - `team_name`, `frozen_at` (ISO có tz), `benchmark.audit_exclusions`.
- **3.15 `validate_manifest(m)`**: kiểm tra Gate 4:
  - `team_name` set và không chứa `<`/`>`; `frozen_at` parse ISO **có offset**.
  - `benchmark.repo_commit_sha`, `harness.git_commit_sha` = 40 hex thường; `task_ids_sha256`, `system_prompt_sha256` = 64 hex thường.
  - `models.target_model`/`user_simulator` có, **không** chứa `latest`/`preview`.
  - `1 <= k <= n_trials` (int) và `hard_budget_cap_usd_n21_n23 > 0`.
  - `baseline_metrics`: `pass_1`, `pass_k` ∈ [0,1]; `ci_95_pass_k=[lo,hi]` với `lo<=pass_k<=hi`; cost/latency/overhead ≥ 0.
  - mỗi `audit_exclusions` có `id` và `reason ∈ {Ambiguous-Instruction, Checker-Bug}`.
  - `harness.dirty` **không** được là `True`.

- [x] `test_budget_cap_rounds_up_without_float_noise` pass.
- [x] `test_validate_manifest_rejects_latest` pass (mọi ca reject + ca tốt `== []`).

### 5.6 Chạy Baseline và Manifest

```powershell
python -m lab20 baseline
python -m lab20 manifest --team <dinh_danh_ca_nhan>   # vd: NgoNgocHai-2A202603939
```

- [x] `reports/baseline_metrics.json`, `reports/failure_breakdown.csv`, `reports/failure_priority.csv` tồn tại.
- [x] `baseline_manifest.yaml` tạo thành công; `frozen_at` có timezone; `harness.dirty == false`.
- [x] `Other` share ≤ 15 % trong failure breakdown.
- [x] Không có `harness.dirty: true` (phải commit harness sạch trước khi freeze).

---

## 6. Checkpoint 5 — Report & Nộp bài

### 6.1 Sinh báo cáo

```powershell
python -m lab20 report
```

`report` kiểm tra toàn vẹn (`check_integrity`): benchmark tree vs `PIN.json`, slice vs `SHA256SUMS`,
`reports/preflight.json` hợp lệ. Nếu benchmark/slice bị sửa → **dừng, không ghi**.

Quan trọng: nếu `report_individual.md` **đã có TEAM NOTE của bạn**, chạy lại report sẽ **không ghi đè** —
bản mới vào `report_individual.generated.md`. Dùng `--force` để ghi đè có chủ đích.

- [x] `report_individual.md` tồn tại.
- [x] Điền **2 mục `TEAM NOTE`**:
  1. Giải thích 1 ca Checker-Bug và 1 ca Simulator-Drift bằng lời của bạn (trích trajectory).
  2. Với **top-2 bucket**, mô tả fix cụ thể sẽ ship ở N21 và metric kỳ vọng chuyển.
- [x] Không để report chỉ lặp số liệu ("Leaderboard Theatre").

### 6.2 Kiểm tra trước khi nộp

```powershell
pytest -q
python -m lab20 all --team <dinh_danh>
```

- [x] `pytest -q` **toàn bộ pass** (không chỉ một phần).
- [x] `reports/preflight.json` `ok: true`.
- [x] Đủ artefact bắt buộc ở mục 0.2.
- [x] `runs/` chứa pilot + ofat (run0–3) + baseline_dev.
- [x] Không có `.env`, key, `.venv` trong commit.
- [x] Tên repo đúng mẫu: `K5-<L3A|L3B>-Track3-Day20-HoTen-MSSV-AdvancedAgentEvaluationAndBenchmarking`.
- [ ] Commit + nộp link repo trên LMS **trước 23:59** (giờ Việt Nam).
- [ ] Sẵn sàng giải thích với TA: nhãn trajectory, adjudication, Δ attribution, số liệu baseline, manifest.

### 6.3 Bảng đối chiếu Gate & trọng số

| Gate | Trọng số | Artefact chính |
|---|---|---|
| 1. Audit Validity | 25% | `audit_60_trajectories.csv`, `audit_exclusions.json`, notes |
| 2. OFAT Attribution | 25% | `ofat_attribution.csv`, `waterfall_gap.png`, `ofat_commentary.md`, log 4 run |
| 3. Baseline Metrics | 25% | `baseline_metrics.json`, `failure_breakdown.csv`, `failure_priority.csv` |
| 4. Frozen Manifest | 25% | `baseline_manifest.yaml`, `preflight.json` |

---

## 7. Lỗi thường gặp & mẹo

| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `pin.ok == false` | Vô tình sửa `benchmarks/tau2_bench_lite/` (kể cả `policy.md`, `__pycache__` không sao) | Khôi phục từ bản gốc; chạy lại `preflight` |
| `harness_pin.ok == false` | Sửa prompt/agent trong `agent_harness/` trước C-M1 | Hoàn nguyên; chỉ sửa sau khi đã freeze |
| `lockfile.ok == false` | Cài sai version | `pip install -r requirements.lock` |
| `slices checksum` false | Sửa `retail_dev_task_ids.json`/`SHA256SUMS` | Hoàn nguyên file gốc |
| `verify_pilot` trả nhiều lỗi | Reset DB sai, thiếu field | Kiểm tra Pre-flight 2 + schema log |
| `sum(delta) != gap` | Dùng float thay vì pass counts, hoặc run thiếu trial | Tính trên số nguyên, đảm bảo 4 run cùng task/trial |
| `pass^k` raise ValueError | Có task < k trials | Chạy lại baseline đủ `N_TRIALS=4` |
| `Other` > 15 % | Thiếu rule phân loại | Rà lại thứ tự 5a→4→2→1→5b→3 |
| `validate_manifest` reject dirty | Harness còn thay đổi chưa commit | `git commit` harness sạch trước khi build manifest |
| report không ghi đè | Đã có TEAM NOTE | Đối chiếu `report_individual.generated.md`, dùng `--force` nếu cần |

**Mẹo tái lập:** các giá trị ngẫu nhiên đã cố định seed (`audit_rules.yaml` seed 20; bootstrap seed 20261203;
`eval_config.yaml` seed `lab20-2026-12-03`). Không đổi các seed này sau C-M1.

**Thứ tự an toàn:** làm `preflight` (phải `ok`) → `audit` (tạo clean slice) → `ofat` → `baseline` →
`manifest --team` → `report` → điền TEAM NOTE → `pytest` → commit/nộp.
