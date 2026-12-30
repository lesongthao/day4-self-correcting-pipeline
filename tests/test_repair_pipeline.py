"""Bộ kiểm thử toàn diện cho đường ống tự sửa lỗi 3 tầng Ngày 4."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from repair_pipeline.build_artifacts import build_all, execute_idempotent_repair
from repair_pipeline.ledger import compute_idempotency_key, lookup_receipt, save_receipt
from repair_pipeline.remediation_engine import (
    apply_tier0_zero_credit_patch,
    detect_script_defects,
    evaluate_circuit_breaker,
    remediate_backlog_case,
)
from repair_pipeline.workflow_builder import build_day4_workflow
from repair_pipeline.workflow_validator import validate_self_correct_workflow


def test_tier0_zero_credit_patches_day2_probe3_probe4_tts_and_sku_mix() -> None:
    """Tầng 0 phải vá sạch ở 0 credit cả 4 nhóm lỗi và các biến thể câu chữ thực tế."""
    p3 = apply_tier0_zero_credit_patch(
        "Hmm, need to be under 16 words... Tinh chất bí đao Cocoon N7 giúp làm dịu da dầu mụn."
    )
    assert p3["resolved_at_tier0"] is True
    assert "Hmm" not in p3["patched_script"]

    p3_var = apply_tier0_zero_credit_patch(
        "Thinking: keep short. Tinh chất bí đao Cocoon N7 giúp làm dịu da dầu mụn."
    )
    assert p3_var["resolved_at_tier0"] is True
    assert "Thinking" not in p3_var["patched_script"]

    p4 = apply_tier0_zero_credit_patch(
        "Theo bộ nhận diện Vinsmart Future, Gel rửa mặt bí đao Cocoon 140 ml làm sạch dịu nhẹ."
    )
    assert p4["resolved_at_tier0"] is True
    assert "Vinsmart Future" not in p4["patched_script"]

    p4_var = apply_tier0_zero_credit_patch(
        "Sản phẩm từ Vinsmart Future: Gel rửa mặt bí đao Cocoon 140 ml dịu nhẹ."
    )
    assert p4_var["resolved_at_tier0"] is True
    assert "Vinsmart Future" not in p4_var["patched_script"]

    tts = apply_tier0_zero_credit_patch("[giọng ấm áp, chậm rãi] Nước tẩy trang bí đao 500 ml không cồn.")
    assert tts["resolved_at_tier0"] is True
    assert "[" not in tts["patched_script"]

    sku = apply_tier0_zero_credit_patch(
        "Tinh chất bí đao N7 15% Niacinamide, giá 486.000đ hỗ trợ đều màu da."
    )
    assert sku["resolved_at_tier0"] is True
    assert "7% Niacinamide" in sku["patched_script"]
    assert "295.000 đ" in sku["patched_script"]

    # Phát hiện đầy đủ G0-LEGAL-TIME, G0-FOUR-FREE và không báo nhầm với phủ định 'không chứa cồn'
    assert "G0-LEGAL-TIME" in detect_script_defects("Tinh chất N7 sạch thâm chỉ sau 3 ngày.")
    assert "G0-FOUR-FREE" in detect_script_defects("Sản phẩm chứa cồn khô và chứa paraben.")
    assert detect_script_defects("Cocoon N7 không chứa cồn, không trị mụn, hỗ trợ làm dịu da.") == []

    # Tuyên bố chữa bệnh không thể vá bằng regex Tầng 0 -> phải chuyển Tầng 1 đúng SKU
    med = apply_tier0_zero_credit_patch("Tinh chất N7 đặc trị mụn tận gốc chỉ sau 3 ngày.")
    assert med["resolved_at_tier0"] is False
    assert "G0-LEGAL-MED" in med["remaining_defects"]

    # Ca lạ mang mã MW500 vi phạm pháp lý phải sửa đúng MW500, không rơi nhầm sang Gel 140 ml
    unknown_mw = remediate_backlog_case(
        {"case_id": "VID-99", "sku_id": "CCN-WM-MW500", "script": "Nước tẩy trang bí đao 500 ml đặc trị mụn tận gốc."}
    )
    assert "500 ml" in unknown_mw["patched_script"]
    assert unknown_mw["repair_credit_cost"] == 17.0


def test_circuit_breaker_trips_on_all_three_safety_bounds() -> None:
    """Cầu dao phải chuyển sang OPEN khi chạm trần vòng lặp, trần credit hoặc lặp cùng lỗi."""
    ok = evaluate_circuit_breaker(1, 30.0, "G0-COT-LEAK", None)
    assert ok["state"] == "CLOSED"

    max_retry = evaluate_circuit_breaker(2, 30.0, None, None)
    assert max_retry["state"] == "OPEN"
    assert max_retry["next_action"] == "ESCALATE_HITL_QUEUE"

    over_budget = evaluate_circuit_breaker(1, 120.0, None, None)
    assert over_budget["state"] == "OPEN"

    no_progress = evaluate_circuit_breaker(1, 17.0, "G0-LEGAL-MED", "G0-LEGAL-MED")
    assert no_progress["state"] == "OPEN"


def test_sqlite_wal_idempotency_ledger_returns_cached_receipt(tmp_path: Path) -> None:
    """Sổ cái SQLite WAL phải ngăn chạy lại trên lượt gọi trùng khóa SHA-256."""
    db_path = tmp_path / "test_ledger.sqlite"
    key = compute_idempotency_key("VID-04", "Hmm, need to be under 16 words... Cocoon N7")
    assert lookup_receipt(db_path, key) is None

    receipt = {
        "case_id": "VID-04",
        "repair_tier": "Tầng 0",
        "final_status": "REPAIRED_VERIFIED_PASS",
        "repair_credit_cost": 0.0,
    }
    save_receipt(db_path, key, receipt)
    assert lookup_receipt(db_path, key) == receipt

    # Lượt 1 miss -> chạy sửa; lượt 2 hit -> trả biên nhận cũ không chạy lại
    item = {"case_id": "VID-04", "sku_id": "CCN-WM-SR70N7", "script": "Hmm, need to be under 16 words... Cocoon N7."}
    r1, hit1 = execute_idempotent_repair(tmp_path / "exec.sqlite", item)
    r2, hit2 = execute_idempotent_repair(tmp_path / "exec.sqlite", item)
    assert hit1 is False
    assert hit2 is True
    assert r1 == r2


def test_day4_workflow_passes_validation_and_rejects_defects() -> None:
    """Đồ thị Day 4 chuẩn pam.workflow v1 đạt 0 lỗi; bộ kiểm định chặn chu trình và sai lược đồ."""
    wf = build_day4_workflow()
    assert validate_self_correct_workflow(wf) == []

    looped = copy.deepcopy(wf)
    looped["workflow"]["graph"]["edges"].append(
        {"id": "e-loop", "source": "text-d4-recheck-gate", "target": "text-d4-t1-rewrite"}
    )
    assert any("chu trình" in err for err in validate_self_correct_workflow(looped))

    bad_if = copy.deepcopy(wf)
    bad_if["workflow"]["graph"]["nodes"][2]["config"] = {"sourceStepId": "text-d4-t0-sanitize", "op": "equals", "value": "CLEAN"}
    assert any("@step:" in err for err in validate_self_correct_workflow(bad_if))


def test_workspace_artifacts_chain_day1_day2_day3_and_process_8_backlog_cases() -> None:
    """Kiểm chứng báo cáo Ngày 4 đã biên dịch nối mạch Day 1..3 và an toàn khi chạy trên CI độc lập."""
    repo_root = Path(__file__).resolve().parent.parent
    report = json.loads((repo_root / "data" / "day4" / "repair_report.json").read_text(encoding="utf-8"))
    has_siblings = all(
        p.exists()
        for p in [
            repo_root.parent / "day1-skincare-playbook" / "data" / "cocoon" / "pipeline_contract.json",
            repo_root.parent / "day2-inside-the-agent" / "data" / "day2" / "day2_handoff_contract.json",
            repo_root.parent / "day3-branded-video-eval" / "data" / "day3" / "day3_eval_contract.json",
        ]
    )
    if has_siblings:
        assert report["upstream"]["source_mode"] == "LIVE_DAY1_DAY2_DAY3_CONTRACTS"
    m = report["summary_metrics"]
    assert m["backlog_processed"] == 8
    assert m["zero_credit_repaired"] == 5
    assert m["repaired_verified_pass"] == 7
    assert m["hitl_escalated"] == 1
    assert m["total_repair_credits"] == 105.0
    assert m["idempotency_replay_hits"] == 8

    contract = json.loads(
        (repo_root / "data" / "day4" / "day4_self_correct_contract.json").read_text(encoding="utf-8")
    )
    assert contract["schema"] == "day4-self-correct-contract/v1"


def test_standalone_build_works_with_embedded_snapshot(tmp_path: Path) -> None:
    """Chạy build_all ở thư mục tách rời vẫn hoạt động đầy đủ qua bản chụp dự phòng."""
    report = build_all(root=tmp_path)
    assert report["upstream"]["source_mode"] == "EMBEDDED_SNAPSHOT"
    assert report["summary_metrics"]["backlog_processed"] == 8
    assert (tmp_path / "assets" / "day4" / "cocoon-day4-self-correct-workflow.json").exists()
