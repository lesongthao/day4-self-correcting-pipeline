# Day 4: Đường Ống Sáng Tạo Tự Sửa Lỗi 3 Tầng (0-Credit-First & Cầu Dao Ngắt Mạch)

Hệ thống tự phát hiện, tự vá lỗi và ngắt mạch bảo vệ chi phí cho dây chuyền sản xuất nội dung **Cocoon Bí Đao** trên **Vita Dream**, được xây dựng mới hoàn toàn từ đầu và nối mạch trực tiếp từ Ngày 1, Ngày 2 và backlog 8 ca lỗi của Ngày 3.

## Thành phần chính

1. **Cầu nối liên thông Day 1 -> Day 2 -> Day 3 (`repair_pipeline/upstream_bridge.py`):** Đọc trực tiếp hợp đồng Ngày 1 (`314 cr` sống), Ngày 2 (`10/10` giả thuyết, `167 cr` sống từ 4 Probe) và backlog 8 ca lỗi/vùng xám từ Ngày 3 (`Judge V2 Kappa = 1,000`).
2. **Động cơ tự sửa 3 tầng (`repair_pipeline/remediation_engine.py`):**
   - **Tầng 0 (`0 credit`):** Tự vá tất định 5/8 ca lỗi gồm rò nháp tiếng Anh Probe 3 (`VID-04`), lệch thương hiệu workspace Probe 4 (`VID-05`), trộn `N7/N15` (`VID-06`), thẻ `[...]` Eleven v4 (`VID-07`) và va chạm Safe-Zone (`VID-08`).
   - **Tầng 1 (`17 cr`):** Sửa cục bộ lời thoại vi phạm Luật 75/2025 (`VID-02`) bằng đúng chuẩn chi phí Probe 1, giữ nguyên media sạch.
   - **Tầng 2 (Cầu dao `max_retries = 2`, trần `120 cr`, cấm lặp `NO_PROGRESS_LOOP`):** Phúc khảo ca vùng xám `VID-12` (`88 cr`) và ngắt mạch `OPEN` chuyển hàng đợi duyệt tay HITL cho `VID-01` (vượt trần `120 cr` nếu tự sinh lại ảnh `300 cr`).
   - Tổng chi phí sửa cả 8 ca: `105 cr` so với `2.512 cr` chạy lại toàn đồ thị (`8 × 314 cr`) -> tiết kiệm **`95,82%`**.
3. **Sổ cái lũy đẳng SQLite WAL (`repair_pipeline/ledger.py`):** Bọc `contextlib.closing()` an toàn trên Windows, tính khóa `SHA-256` để trả lại biên nhận cũ ở `0 credit` khi gọi lặp.
4. **Đồ thị tự sửa chuẩn `pam.workflow` v1 (`assets/day4/cocoon-day4-self-correct-workflow.json`):** 9 bước / 8 cạnh (0 lỗi tĩnh, 0 chu trình vô hạn), sẵn sàng nạp kiểm chứng sống trên `dream.vita.day`.
5. **Hợp đồng bàn giao Ngày 5 đến Ngày 8 (`data/day4/day4_self_correct_contract.json`).**

## Kiểm thử và đóng gói cục bộ

```powershell
python -X utf8 -B -m repair_pipeline.build_artifacts
python -X utf8 -B -m pytest -v
cd web
npm ci
npm run build
```
