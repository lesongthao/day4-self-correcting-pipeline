import {
  Activity,
  CheckCircle2,
  Database,
  ShieldAlert,
  ShieldCheck,
  Wrench,
} from "lucide-react";
import { formatVi } from "@/lib/repairUtils";
import type { RepairReport } from "@/types";

interface OpsOverviewTabProps {
  report: RepairReport;
  onJumpTab: (tabId: string) => void;
}

export function OpsOverviewTab({ report, onJumpTab }: OpsOverviewTabProps) {
  const m = report.summary_metrics;
  const cb = report.circuit_breaker_policy;

  return (
    <div className="space-y-6">
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-xs dark:border-gray-700 dark:bg-gray-800">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-gray-500 dark:text-gray-400">
              Backlog tiếp nhận từ Ngày 3
            </span>
            <Wrench className="size-4 text-emerald-600 dark:text-emerald-400" />
          </div>
          <div className="tabular-nums mt-2 text-2xl font-bold text-gray-900 dark:text-white">
            {m.backlog_processed} ca lỗi
          </div>
          <p className="mt-1 text-xs text-gray-600 dark:text-gray-400">
            {m.repaired_verified_pass} sửa đạt chuẩn, {m.hitl_escalated} chuyển duyệt HITL
          </p>
        </div>

        <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-xs dark:border-gray-700 dark:bg-gray-800">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-gray-500 dark:text-gray-400">
              Tự vá thành công ở 0 credit
            </span>
            <ShieldCheck className="size-4 text-emerald-600 dark:text-emerald-400" />
          </div>
          <div className="tabular-nums mt-2 text-2xl font-bold text-gray-900 dark:text-white">
            {m.zero_credit_repaired}/{m.backlog_processed} ca
          </div>
          <p className="mt-1 text-xs text-gray-600 dark:text-gray-400">
            CoT Probe 3, Brand Probe 4, thẻ TTS, N7/N15, Safe-Zone
          </p>
        </div>

        <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-xs dark:border-gray-700 dark:bg-gray-800">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-gray-500 dark:text-gray-400">
              Tiết kiệm so với chạy lại đồ thị
            </span>
            <Activity className="size-4 text-emerald-600 dark:text-emerald-400" />
          </div>
          <div className="tabular-nums mt-2 text-2xl font-bold text-emerald-700 dark:text-emerald-400">
            {formatVi(m.credit_saving_pct, 2)}%
          </div>
          <p className="tabular-nums mt-1 text-xs text-gray-600 dark:text-gray-400">
            {formatVi(m.total_repair_credits)} cr tự sửa so với {formatVi(m.naive_full_rerun_credits)} cr chạy lại
          </p>
        </div>

        <div className="rounded-lg border border-gray-200 bg-white p-5 shadow-xs dark:border-gray-700 dark:bg-gray-800">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-gray-500 dark:text-gray-400">
              Sổ cái chống chạy lặp SQLite
            </span>
            <Database className="size-4 text-emerald-600 dark:text-emerald-400" />
          </div>
          <div className="tabular-nums mt-2 text-2xl font-bold text-gray-900 dark:text-white">
            {m.idempotency_replay_hits}/{m.backlog_processed} khóa
          </div>
          <p className="mt-1 text-xs text-gray-600 dark:text-gray-400">
            SHA-256 WAL hoàn trả biên nhận cũ ở 0 credit
          </p>
        </div>
      </section>

      <section className="rounded-lg border border-gray-200 bg-white shadow-xs dark:border-gray-700 dark:bg-gray-800">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 px-5 py-4 dark:border-gray-700">
          <div>
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">
              Kiến trúc tự sửa lỗi 3 tầng ưu tiên 0-Credit-First
            </h2>
            <p className="mt-0.5 text-xs text-gray-600 dark:text-gray-400">
              Áp dụng trực tiếp phát hiện Ngày 2: ngắn mạch if 0 credit (H02/H06), chạy lại cục bộ 1 node (H04) và tránh gọi Agent (88 cr) khi Node Viết (30 cr) xử lý được.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => onJumpTab("backlog")}
              className="inline-flex cursor-pointer items-center gap-x-2 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-700"
            >
              Xem 8 ca trước và sau sửa
            </button>
            <button
              type="button"
              onClick={() => onJumpTab("simulator")}
              className="inline-flex cursor-pointer items-center gap-x-2 rounded-lg border border-gray-200 bg-white px-3.5 py-2 text-xs font-medium text-gray-800 hover:bg-gray-50 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-200 dark:hover:bg-gray-600"
            >
              Thử nghiệm cầu dao
            </button>
          </div>
        </div>

        <div className="grid gap-4 p-5 md:grid-cols-3">
          {report.repair_tiers.map((tier) => (
            <div
              key={tier.tier}
              className="flex flex-col gap-2 rounded-lg bg-gray-50 p-4 dark:bg-gray-900/60"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex shrink-0 items-center rounded-md bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
                  {tier.tier}
                </span>
                <span className="tabular-nums text-xs font-semibold text-gray-700 dark:text-gray-200">
                  {tier.cost}
                </span>
              </div>
              <h3 className="text-sm font-semibold text-gray-900 dark:text-white">{tier.name}</h3>
              <p className="text-xs leading-relaxed text-gray-600 dark:text-gray-400">{tier.scope}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-lg border border-gray-200 bg-white p-5 shadow-xs dark:border-gray-700 dark:bg-gray-800">
        <div className="flex items-center gap-2 text-base font-semibold text-gray-900 dark:text-white">
          <ShieldAlert className="size-4 text-amber-600 dark:text-amber-400" />
          Chính sách Cầu dao ngắt mạch (Circuit Breaker chống lặp vô hạn)
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
          <div className="rounded-lg bg-gray-50 p-3.5 dark:bg-gray-900/60">
            <div className="text-gray-500 dark:text-gray-400">Trần số vòng sửa</div>
            <div className="tabular-nums mt-1 text-base font-bold text-gray-900 dark:text-white">
              Tối đa {cb.max_retries} vòng
            </div>
            <div className="mt-0.5 text-gray-600 dark:text-gray-400">
              Vượt ngưỡng lập tức chuyển trạng thái OPEN
            </div>
          </div>
          <div className="rounded-lg bg-gray-50 p-3.5 dark:bg-gray-900/60">
            <div className="text-gray-500 dark:text-gray-400">Trần ngân sách 1 ca</div>
            <div className="tabular-nums mt-1 text-base font-bold text-gray-900 dark:text-white">
              {formatVi(cb.budget_cap_credits)} credit
            </div>
            <div className="mt-0.5 text-gray-600 dark:text-gray-400">
              Ngăn tự gọi lại ảnh 300 cr không duyệt tay
            </div>
          </div>
          <div className="rounded-lg bg-gray-50 p-3.5 dark:bg-gray-900/60">
            <div className="text-gray-500 dark:text-gray-400">Chống lặp vô ích</div>
            <div className="mt-1 flex items-center gap-1 text-base font-bold text-emerald-700 dark:text-emerald-400">
              <CheckCircle2 className="size-4" />
              Đang bật
            </div>
            <div className="mt-0.5 text-gray-600 dark:text-gray-400">
              Ngắt ngay nếu 2 vòng liền trượt cùng 1 cổng
            </div>
          </div>
          <div className="rounded-lg bg-gray-50 p-3.5 dark:bg-gray-900/60">
            <div className="text-gray-500 dark:text-gray-400">Hành vi khi quá hạn HITL</div>
            <div className="mt-1 text-sm font-bold text-gray-900 dark:text-white">
              Chờ duyệt, cấm tự duyệt
            </div>
            <div className="mt-0.5 text-gray-600 dark:text-gray-400">
              Giữ trạng thái an toàn Fail-Closed tuyệt đối
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
