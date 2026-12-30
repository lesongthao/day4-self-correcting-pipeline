"""Trình dựng tệp workflow tự sửa lỗi 3 tầng chuẩn pam.workflow v1 thật của Vita Dream."""

from __future__ import annotations

from typing import Any

DAY4_NODES: list[dict[str, Any]] = [
    {
        "id": "ask-d4-defect-input",
        "type": "ask",
        "label": "1. Nhập kịch bản Cocoon nghi ngờ lỗi",
        "position": {"x": 60, "y": 210},
        "config": {
            "fields": [
                {
                    "key": "defect_copy",
                    "question": (
                        "Nhập lời thoại cần tự sửa "
                        "(mặc định: Hmm, need to be under 16 words... [giọng ấm áp] "
                        "Tinh chất bí đao Cocoon N7 đặc trị mụn tận gốc chỉ sau 3 ngày.)"
                    ),
                    "required": True,
                }
            ]
        },
    },
    {
        "id": "text-d4-t0-sanitize",
        "type": "text",
        "label": "2. Tầng 0: Lọc CoT, thẻ [...] và rà Luật 75/2025",
        "position": {"x": 350, "y": 210},
        "config": {
            "refs": [
                {
                    "ref": "step:ask-d4-defect-input",
                    "role": "Reference",
                    "caption": "Bản nháp nghi ngờ lỗi đầu vào",
                }
            ],
            "prompt": (
                "Kiểm tra @[1. Nhập kịch bản Cocoon nghi ngờ lỗi](step:ask-d4-defect-input). Loại bỏ mọi nháp "
                "tiếng Anh (Hmm, need to be...), thẻ vuông [...] và tiền tố thương hiệu ngoài Cocoon. "
                "Nếu bản sau khi lọc đã tuân thủ Luật 75/2025/QH15 và đúng thông số N7 (7%, 295.000 đ) "
                "thì trả DUY NHẤT 1 từ CLEAN; nếu vẫn còn lỗi pháp lý/SKU cần viết lại thì trả DUY NHẤT 1 từ "
                "NEED_REPAIR (không dấu ngoặc kép, không markdown, không dấu chấm, không giải thích)."
            ),
        },
    },
    {
        "id": "if-d4-clean-t0",
        "type": "if",
        "label": "3. Ngắn mạch 0 credit nếu đã sạch",
        "position": {"x": 640, "y": 210},
        "config": {
            "op": "equals",
            "ref": "@step:text-d4-t0-sanitize",
            "value": "CLEAN",
        },
    },
    {
        "id": "text-d4-fast-approve",
        "type": "text",
        "label": "4A. Chốt phát hành nhanh (bỏ qua sửa tốn phí)",
        "position": {"x": 930, "y": 70},
        "config": {
            "refs": [
                {
                    "ref": "step:ask-d4-defect-input",
                    "role": "Reference",
                    "caption": "Bản nháp sạch sau lọc Tầng 0",
                }
            ],
            "prompt": (
                "Xuất bản lời thoại sạch cuối cùng từ @[1. Nhập kịch bản Cocoon nghi ngờ lỗi](step:ask-d4-defect-input) "
                "sau khi bỏ thẻ [...] và nháp tiếng Anh, giữ nguyên ý Cocoon Bí Đao."
            ),
        },
    },
    {
        "id": "text-d4-t1-rewrite",
        "type": "text",
        "label": "4B. Tầng 1: Viết lại cục bộ bằng Node Viết",
        "position": {"x": 930, "y": 330},
        "config": {
            "refs": [
                {
                    "ref": "step:ask-d4-defect-input",
                    "role": "Reference",
                    "caption": "Bản nháp vi phạm cần viết lại",
                }
            ],
            "prompt": (
                "Viết lại @[1. Nhập kịch bản Cocoon nghi ngờ lỗi](step:ask-d4-defect-input) thành đúng 1 câu tiếng Việt "
                "dưới 32 từ tuân thủ Luật 75/2025/QH15 (không trị mụn/chữa bệnh/100%/sau N ngày), "
                "không thẻ [...], không nháp tiếng Anh, giữ đúng tên sản phẩm Cocoon Bí Đao."
            ),
        },
    },
    {
        "id": "text-d4-recheck-gate",
        "type": "text",
        "label": "5. Hậu kiểm độc lập sau vòng sửa 1",
        "position": {"x": 1220, "y": 330},
        "config": {
            "refs": [
                {
                    "ref": "step:text-d4-t1-rewrite",
                    "role": "Reference",
                    "caption": "Bản đã viết lại từ Tầng 1",
                }
            ],
            "prompt": (
                "Rà soát nghiêm ngặt @[4B. Tầng 1: Viết lại cục bộ bằng Node Viết](step:text-d4-t1-rewrite) "
                "theo Luật 75/2025/QH15, cam kết 4 Không và sạch ký tự tiếng Anh thừa. Trả DUY NHẤT 1 từ: "
                "VERIFIED hoặc TRIP_BREAKER (không dấu ngoặc kép, không markdown, không dấu chấm, không giải thích)."
            ),
        },
    },
    {
        "id": "if-d4-recheck-pass",
        "type": "if",
        "label": "6. Cầu dao ngắt mạch sau vòng sửa hữu hạn",
        "position": {"x": 1510, "y": 330},
        "config": {
            "op": "equals",
            "ref": "@step:text-d4-recheck-gate",
            "value": "VERIFIED",
        },
    },
    {
        "id": "text-d4-repair-receipt",
        "type": "text",
        "label": "7A. Biên nhận tự sửa đạt chuẩn (kết thúc)",
        "position": {"x": 1800, "y": 210},
        "config": {
            "refs": [
                {
                    "ref": "step:ask-d4-defect-input",
                    "role": "Reference",
                    "caption": "Đầu vào gốc trước sửa",
                },
                {
                    "ref": "step:text-d4-t1-rewrite",
                    "role": "Reference",
                    "caption": "Bản sửa đạt hậu kiểm",
                },
            ],
            "prompt": (
                "Lập biên nhận JSON ngắn gọn gồm status='REPAIRED_VERIFIED_PASS', "
                "before=@[1. Nhập kịch bản Cocoon nghi ngờ lỗi](step:ask-d4-defect-input) "
                "và after=@[4B. Tầng 1: Viết lại cục bộ bằng Node Viết](step:text-d4-t1-rewrite)."
            ),
        },
    },
    {
        "id": "agent-d4-hitl-escalation",
        "type": "agent",
        "label": "7B. Tầng 2: Ngắt mạch OPEN và lập phiếu HITL",
        "position": {"x": 1800, "y": 430},
        "config": {
            "prompt": (
                "Cầu dao đã ngắt mạch (OPEN) vì vòng sửa 1 không vượt hậu kiểm. Lập phiếu leo thang "
                "HITL cho @[1. Nhập kịch bản Cocoon nghi ngờ lỗi](step:ask-d4-defect-input) và "
                "@[4B. Tầng 1: Viết lại cục bộ bằng Node Viết](step:text-d4-t1-rewrite), "
                "nêu rõ lý do chặn và yêu cầu chuyên viên phê duyệt tay. Tuyệt đối giữ bản sắc Cocoon Vietnam."
            )
        },
    },
]

DAY4_EDGES: list[dict[str, Any]] = [
    {"id": "e1", "source": "ask-d4-defect-input", "target": "text-d4-t0-sanitize"},
    {"id": "e2", "source": "text-d4-t0-sanitize", "target": "if-d4-clean-t0"},
    {"id": "e3", "source": "if-d4-clean-t0", "target": "text-d4-fast-approve", "port": "then"},
    {"id": "e4", "source": "if-d4-clean-t0", "target": "text-d4-t1-rewrite", "port": "else"},
    {"id": "e5", "source": "text-d4-t1-rewrite", "target": "text-d4-recheck-gate"},
    {"id": "e6", "source": "text-d4-recheck-gate", "target": "if-d4-recheck-pass"},
    {"id": "e7", "source": "if-d4-recheck-pass", "target": "text-d4-repair-receipt", "port": "then"},
    {"id": "e8", "source": "if-d4-recheck-pass", "target": "agent-d4-hitl-escalation", "port": "else"},
]


def build_day4_workflow() -> dict[str, Any]:
    """Sinh đồ thị tự sửa 9 bước có cầu dao ngắt mạch hữu hạn chuẩn pam.workflow v1."""
    return {
        "kind": "pam.workflow",
        "version": 1,
        "exportedAt": "2026-12-30T08:00:00.000Z",
        "workflow": {
            "name": "Cocoon Day 4 - Đường Ống Tự Sửa Lỗi 3 Tầng (0-Credit-First & Cầu Dao)",
            "description": (
                "Tự vá Tầng 0, ngắn mạch 0 credit khi sạch, viết lại cục bộ bằng Node Viết (Tầng 1) "
                "và kích hoạt cầu dao ngắt mạch chuyển HITL (Tầng 2) nếu hậu kiểm vẫn trượt."
            ),
            "graph": {
                "nodes": [dict(n) for n in DAY4_NODES],
                "edges": [dict(e) for e in DAY4_EDGES],
            },
        },
    }
