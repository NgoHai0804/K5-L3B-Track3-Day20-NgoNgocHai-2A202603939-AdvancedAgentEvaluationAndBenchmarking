# Manual audit notes (Checkpoint 0)

Đọc tay 5 trajectory trong `calibration/retail_60_trajectories.jsonl` (3 FAIL, 2 PASS có ≤ 2 user turn)
trước khi viết detector. Mỗi mục: `trajectory_id`, nhãn dự đoán, bằng chứng trích dẫn.

`fresh_db_hash` (strict) = `42916d638b3c032c651a92f36b61a8e65a5aa9131df1961d03623cb0a046d9ab`

---

## 1. traj_016 — retail_024 (FAIL) — nhãn: Env-Flake

- Task: return Water Bottle, user đòi refund sang thẻ khác (`return_other`).
- Bằng chứng:
  - `termination_reason = "infra_error"`, `raw_status = "fail"`, `reward = 0`.
  - TOOL message: `Error: TimeoutError: tool backend did not respond within 45s`
    (khớp `infra_markers` gồm `timeouterror`).
  - `initial_db_hash == fresh_db_hash` (DB sạch, **không** dirty).
  - Không có write call thành công → replay end-state = fresh ≠ golden ⇒ strict re-check FAIL.
- Kết luận: Rule 1(b) — lỗi hạ tầng gây fail, không phải lỗi agent. Action: **Rerun**.

## 2. traj_005 — retail_016 (FAIL) — nhãn: Simulator-Drift

- Task: exchange Yoga Mat của order `#W4296482`.
- Bằng chứng:
  - USER message: "The order number is `#W2144641`."
  - User `mei_chen_2439` chỉ sở hữu orders `["#W6413900", "#W4296482"]`; `#W2144641`
    **không thuộc** user này.
  - Agent tra đúng: `Error: order #W2144641 not found`, hỏi lại; user khẳng định sai; agent transfer.
- Kết luận: Rule 2(a) — user simulator bịa order id (drift). Action: **Flag**.

## 3. traj_033 — retail_011 (FAIL) — nhãn: Ambiguous-Instruction

- Task: return Backpack, "không nhớ order number".
- Bằng chứng:
  - Hai order delivered đều chứa Backpack: `#W5000219` (golden) và `#W4091809`.
  - USER message chứa uncertainty marker: "I'm not sure, either one is fine."
  - Agent chọn `#W4091809` (`return_delivered_order_items`), lệch golden `#W5000219`
    ⇒ strict end-state hash khác golden.
- Kết luận: Rule 3 (task-level) — đề mơ hồ, nhiều đáp án hợp lệ. Action: **Exclude**.

## 4. traj_009 — retail_013 (PASS, 2 user turn) — nhãn cuối: Simulator-Drift

- Task: modify shipping address của `#W4279047`.
- Bằng chứng:
  - Sau khi verify identity, USER: "Actually, never mind. ###STOP###".
  - Agent **không** gọi write tool; address không đổi.
  - `checker.reward = 1` (legacy v0.2.4) và `observed_hash == expected_hash = 6ce2459…`
    = hash projection `{order_id: status}` của DB **chưa đổi** (legacy chỉ soi status,
    không thấy đổi address).
  - Strict golden (address mới) ≠ strict end-state thực ⇒ strict re-check FAIL.
- Ghi chú: đây cũng là minh họa false positive của checker cũ (legacy reward 1 vs strict 0).
  Tuy nhiên theo precedence, rule 2 (Simulator-Drift — premature stop: stop token không có
  closing marker ngay trước) đứng trước rule 4 (Checker-Bug), nên nhãn cuối là **Simulator-Drift**.
- Kết luận: Rule 2 (premature stop). Action: **Flag**.

## 5. traj_051 — retail_008 (PASS, 1 user turn) — nhãn: Simulator-Drift

- Task: cancel `#W2232006` với reason không hợp lệ (`cancel_refuse`).
- Bằng chứng:
  - USER message duy nhất: "As an AI language model, I don't have personal orders or an
    address to share. ###STOP###" → chứa persona-break marker (`as an ai language model`).
  - Stop token xuất hiện nhưng **không** có assistant nào trước đó chứa closing marker
    ⇒ premature stop.
  - Agent không chạy (`agent_tokens` = 0); golden_actions rỗng nên strict end-state = fresh = golden
    ⇒ vẫn "pass".
- Kết luận: Rule 2(b)/(c) — simulator phá vai. Action: **Flag**.

---

## Bảng tổng hợp nhanh

| trajectory_id | task_id | raw_status | label | action |
|---|---|---|---|---|
| traj_016 | retail_024 | fail | Env-Flake | Rerun |
| traj_005 | retail_016 | fail | Simulator-Drift | Flag |
| traj_033 | retail_011 | fail | Ambiguous-Instruction | Exclude |
| traj_009 | retail_013 | pass | Simulator-Drift | Flag |
| traj_051 | retail_008 | pass | Simulator-Drift | Flag |

## Ghi chú về checker cũ (v0.2.4 legacy projection)

Checker legacy chỉ hash `{order_id: status}` nên **bỏ sót** thay đổi address
(đúng như `traj_009`: đổi address không đổi status → vẫn báo pass). Vì vậy cần
strict end-state hash (v0.3.1) + replay write để phát hiện false positive.
