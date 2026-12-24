# Day 4: Self-Correcting Creative Pipeline

Giải pháp **Phương án A** cho Day 4 (*Build a pipeline that can independently detect and correct defects in its own generated creatives*), khép kín mạch xuyên suốt từ **Challenge 0 → Day 1 (`rom&nd`) → Day 2 (Agent Harness) → Day 3 (Eval System) → Day 4 (Self-Correction)**.

## Kiến trúc 3 tầng ưu tiên 0 credit
- **Tầng 0 (Pre-Gen Auto-Sanitizer, `0 cr`):** Đồng bộ tỉ lệ node `Video` theo khung hình đầu, lọc chỉ dẫn diễn xuất `[...]` trước khi gửi TTS, rà/thay cụm claim quảng cáo rủi ro VN và chọn biến thể logo `dark_bg`/`light_bg`.
- **Tầng 1 (Deterministic Sandbox Auto-Repair, `0 cr`):** 6 toán tử chạy thật bằng `Pillow`, `NumPy` và `wave` sửa trực tiếp trên ảnh `rom&nd` (Day 1) và mẫu VSF/WAV (Challenge 0/Day 2):
  1. Căn khung Shopee Mall `1:1` (`48,0% → 86,0%` cạnh khung).
  2. Dịch chuyển bố cục thoát vùng nút TikTok `9:16` (`36,9% → 0,0%` bị che).
  3. Hiệu chỉnh sắc son `CIEDE2000 ΔE00` (`7,02 → 0,50`).
  4. Sửa tương phản chữ/logo VSF (`WCAG 1,1:1 → 19,1:1`) và khối màu lạc bảng (`100% → 0%`).
  5. Cắt bỏ viền đen letterbox `9:16` trên khung hình Veo (`29,0% → 0,0%`).
  6. Khử cắt biên WAV bằng soft-limiter `tanh` (`-0,45 dBFS → -1,80 dBFS`).
- **Tầng 2 (Partial Replay + Circuit Breaker `N <= 2`):** Với lỗi hình học nắp vòm không sửa pixel được (Ca 7, mô phỏng điểm VLM minh bạch), hệ thống giữ cache SHA-256 cho `4/5` node trước, thử 2 bản vá tham số/model, chạm trần `2/2` thì dừng hẳn và xuất ảnh khoanh vùng `HITL` + JSON `vita-qa-report/v2`.

## Chạy cục bộ

```powershell
python -X utf8 -B -m self_correct.build_demo
python -X utf8 -B -m pytest -q
cd web
npm ci
npm run dev
```

## Tệp Workflow tích hợp Vita Dream
`web/public/day4_self_correcting_workflow.json` tuân thủ schema `kind: "pam.workflow", version: 1` (12 node, đủ nhánh `then`/`else` ở cả 3 cổng `if`, không có chu trình), nhập trực tiếp qua nút **Workflow → + Tạo mới → Nhập JSON**.
