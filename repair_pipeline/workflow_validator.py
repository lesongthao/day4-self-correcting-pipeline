"""Bộ kiểm định tĩnh lược đồ pam.workflow v1 cho đồ thị tự sửa lỗi Ngày 4."""

from __future__ import annotations

import re
from collections import defaultdict, deque
from typing import Any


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
        if n.get("type") == "if":
            missing = {"then", "else"} - ports[nid]
            if missing:
                errors.append(f"Cổng if '{nid}' thiếu nhánh: {sorted(missing)}.")
        cfg = n.get("config", {})
        for ref in cfg.get("refs", []):
            if ref not in node_map:
                errors.append(f"Node '{nid}' có refs trỏ tới '{ref}' không tồn tại.")
            elif node_map[ref].get("type") == "if":
                errors.append(f"Node '{nid}' không được đặt refs trực tiếp tới node if '{ref}'.")
        for ref in re.findall(r"step:([a-zA-Z0-9_-]+)", str(cfg.get("prompt", ""))):
            if ref != "item" and ref not in node_map:
                errors.append(f"Node '{nid}' chứa @step:{ref} không tồn tại.")

    if _has_cycle(set(node_map.keys()), edges):
        errors.append("Đồ thị có chu trình (cấm vòng lặp vô hạn, bắt buộc dùng số vòng tự sửa hữu hạn).")
    return errors
