"""Bộ kiểm định tĩnh lược đồ pam.workflow v1 xác thực cho đồ thị tự sửa lỗi Ngày 4."""

from __future__ import annotations

import re
from collections import defaultdict, deque
from typing import Any

VALID_NODE_TYPES: frozenset[str] = frozenset(
    {"ask", "media", "text", "image", "video", "speech", "music", "transcribe", "agent", "if", "foreach"}
)
STEP_REF_RE = re.compile(r"(?:@step:|\(step:)([A-Za-z0-9_-]+)")


def _has_cycle(node_ids: set[str], edges: list[dict[str, Any]]) -> bool:
    """Phát hiện chu trình bằng sắp xếp topo Kahn (bảo đảm không có vòng lặp vô hạn trên DAG)."""
    indeg: dict[str, int] = {nid: 0 for nid in node_ids}
    adj: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        s, t = e.get("source"), e.get("target")
        if s in node_ids and t in node_ids:
            adj[s].append(t)
            indeg[t] += 1
    q = deque([nid for nid, d in indeg.items() if d == 0])
    seen = 0
    while q:
        u = q.popleft()
        seen += 1
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    return seen != len(node_ids)


def _validate_node_rules(
    nid: str,
    node: dict[str, Any],
    node_map: dict[str, dict[str, Any]],
    ports: dict[str, set[str]],
) -> list[str]:
    """Kiểm tra chuẩn Vita Dream: ask.fields, if.ref @step:, text.refs đối tượng và khớp prompt."""
    errors: list[str] = []
    ntype = node.get("type")
    cfg = node.get("config", {})
    if ntype not in VALID_NODE_TYPES:
        errors.append(f"Node '{nid}' có loại không hợp lệ: {ntype!r}.")
    if ntype == "ask":
        fields = cfg.get("fields")
        if not isinstance(fields, list) or not fields or not all(
            isinstance(f, dict) and f.get("key") and f.get("question") for f in fields
        ):
            errors.append(f"Node ask '{nid}' thiếu config.fields hợp lệ gồm key và question.")
    if ntype == "if":
        cond_ref = str(cfg.get("ref", ""))
        target_id = cond_ref.replace("@step:", "").replace("step:", "")
        if not cond_ref.startswith("@step:") or target_id not in node_map:
            errors.append(f"Cổng if '{nid}' phải có config.ref dạng '@step:<id>' trỏ tới node hợp lệ.")
        missing = {"then", "else"} - ports[nid]
        if missing:
            errors.append(f"Cổng if '{nid}' thiếu nhánh: {sorted(missing)}.")
    declared_refs: set[str] = set()
    for ref_item in cfg.get("refs", []):
        if not isinstance(ref_item, dict) or not str(ref_item.get("ref", "")).startswith("step:"):
            errors.append(f"Node '{nid}' có phần tử refs sai định dạng đối tượng {{ref:'step:...'}}.")
            continue
        ref_id = str(ref_item["ref"]).replace("step:", "")
        declared_refs.add(ref_id)
        if ref_id not in node_map:
            errors.append(f"Node '{nid}' có refs trỏ tới '{ref_id}' không tồn tại.")
        elif node_map[ref_id].get("type") == "if":
            errors.append(f"Node '{nid}' không được đặt refs trực tiếp tới node if '{ref_id}'.")
    for ref in STEP_REF_RE.findall(str(cfg.get("prompt", ""))):
        if ref == "item":
            continue
        if ref not in node_map:
            errors.append(f"Node '{nid}' chứa @step:{ref} không tồn tại.")
        elif ntype == "text" and ref not in declared_refs:
            errors.append(f"Node text '{nid}' dùng step:{ref} trong prompt nhưng thiếu trong config.refs.")
    return errors


def validate_self_correct_workflow(doc: dict[str, Any]) -> list[str]:
    """Kiểm định tĩnh 100% ràng buộc cấu trúc pam.workflow v1 trước khi nạp lên Vita Dream."""
    errors: list[str] = []
    if doc.get("kind") != "pam.workflow" or doc.get("version") != 1:
        errors.append("Thiếu kind='pam.workflow' hoặc version=1.")
    graph = doc.get("workflow", {}).get("graph", {})
    nodes: list[dict[str, Any]] = graph.get("nodes", [])
    edges: list[dict[str, Any]] = graph.get("edges", [])
    if not nodes:
        return errors + ["Đồ thị rỗng."]

    node_map = {n["id"]: n for n in nodes if "id" in n}
    if len(node_map) != len(nodes):
        errors.append("Phát hiện node trùng id.")

    ports: dict[str, set[str]] = defaultdict(set)
    for e in edges:
        s, t = e.get("source"), e.get("target")
        if s not in node_map or t not in node_map:
            errors.append(f"Cạnh {e.get('id')} trỏ tới node không tồn tại.")
            continue
        if node_map[s].get("type") == "if" and e.get("port") in {"then", "else"}:
            ports[s].add(e["port"])

    for nid, n in node_map.items():
        errors.extend(_validate_node_rules(nid, n, node_map, ports))

    if _has_cycle(set(node_map.keys()), edges):
        errors.append("Đồ thị có chu trình (cấm vòng lặp vô hạn, bắt buộc dùng số vòng tự sửa hữu hạn).")
    return errors
