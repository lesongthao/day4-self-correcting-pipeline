"""Sổ cái SQLite WAL chống chạy trùng (Idempotency) bọc contextlib.closing() an toàn trên Windows."""

from __future__ import annotations

import contextlib
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


def compute_idempotency_key(case_id: str, payload_text: str, policy_version: str = "v1") -> str:
    """Tính khóa lũy đẳng SHA-256 từ mã ca, nội dung đầu vào và phiên bản chính sách."""
    raw = f"{case_id}|{policy_version}|{payload_text.strip()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def init_ledger(db_path: Path) -> None:
    """Khởi tạo bảng sổ cái sửa lỗi với chế độ WAL trên SQLite."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS repair_receipts (
                idempotency_key TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                tier TEXT NOT NULL,
                final_status TEXT NOT NULL,
                credit_cost REAL NOT NULL,
                receipt_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def lookup_receipt(db_path: Path, key: str) -> dict[str, Any] | None:
    """Tra cứu biên nhận tự sửa đã lưu theo khóa lũy đẳng để bỏ qua tính phí lặp (0 cr)."""
    if not db_path.exists():
        return None
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        row = conn.execute(
            "SELECT receipt_json FROM repair_receipts WHERE idempotency_key = ?", (key,)
        ).fetchone()
    return json.loads(row[0]) if row else None


def save_receipt(db_path: Path, key: str, receipt: dict[str, Any]) -> None:
    """Ghi bền vững biên nhận tự sửa vào sổ cái SQLite."""
    init_ledger(db_path)
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO repair_receipts
            (idempotency_key, case_id, tier, final_status, credit_cost, receipt_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                key,
                receipt["case_id"],
                receipt["repair_tier"],
                receipt["final_status"],
                float(receipt["repair_credit_cost"]),
                json.dumps(receipt, ensure_ascii=False),
            ),
        )
        conn.commit()
