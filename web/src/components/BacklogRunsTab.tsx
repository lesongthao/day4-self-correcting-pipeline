import { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Search } from "lucide-react";
import { formatVi } from "@/lib/repairUtils";
import type { RemediationRun } from "@/types";

interface BacklogRunsTabProps {
  runs: RemediationRun[];
}

export function BacklogRunsTab({ runs }: BacklogRunsTabProps) {
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [query, setQuery] = useState<string>("");
  const [selectedId, setSelectedId] = useState<string>(runs[0]?.case_id ?? "VID-01");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return runs.filter((r) => {
      if (statusFilter !== "ALL" && r.final_status !== statusFilter) return false;
      if (!q) return true;
      return (
        r.case_id.toLowerCase().includes(q) ||
        r.title.toLowerCase().includes(q) ||
        r.repair_tier.toLowerCase().includes(q) ||
        r.sku_id.toLowerCase().includes(q)
      );
    });
  }, [runs, statusFilter, query]);

  const active = useMemo(
    () => runs.find((r) => r.case_id === selectedId) ?? filtered[0] ?? runs[0],
    [runs, filtered, selectedId],
  );

  return (
    <section className="rounded-lg border border-gray-200 bg-white shadow-xs dark:border-gray-700 dark:bg-gray-800">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 px-5 py-4 dark:border-gray-700">
        <div>
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">
            Kết quả tự sửa 8 ca backlog từ Ngày 3
          </h2>
          <p className="mt-0.5 text-xs text-gray-600 dark:text-gray-400">
            Đối chiếu trực tiếp bản gốc bị chặn, chiến lược sửa theo tầng, bản sau khi vá và biên nhận credit.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 sm:flex-nowrap">
          <div className="relative">
            <Search className="pointer-events-none absolute top-2.5 left-3 size-4 text-gray-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Tìm mã VID, SKU, tầng..."
              className="w-52 rounded-lg border border-gray-300 bg-gray-50 py-2 pr-3 pl-9 text-xs text-gray-900 dark:border-gray-600 dark:bg-gray-700 dark:text-white"
            />
          </div>
          <select
            aria-label="Lọc theo trạng thái sau sửa"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-gray-300 bg-gray-50 px-3 py-2 text-xs text-gray-900 dark:border-gray-600 dark:bg-gray-700 dark:text-white"
          >
            <option value="ALL">Tất cả ({runs.length})</option>
            <option value="REPAIRED_VERIFIED_PASS">Đã sửa đạt chuẩn</option>
            <option value="HITL_APPROVAL_REQUIRED">Ngắt mạch chuyển HITL</option>
          </select>
        </div>
      </div>

      <div className="grid lg:grid-cols-12">
        <div className="min-w-0 overflow-x-auto border-b border-gray-200 lg:col-span-7 lg:border-r lg:border-b-0 dark:border-gray-700">
          <table className="w-full text-left text-xs text-gray-600 dark:text-gray-200">
            <thead className="bg-gray-50 text-gray-700 dark:bg-gray-700/60 dark:text-gray-200">
              <tr>
                <th className="px-4 py-3 font-semibold">Mã ca</th>
                <th className="px-4 py-3 font-semibold">Tầng xử lý</th>
                <th className="px-4 py-3 font-semibold">Phí sửa</th>
                <th className="px-4 py-3 font-semibold">Trạng thái</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
              {filtered.map((run) => {
                const isSel = run.case_id === active?.case_id;
                return (
                  <tr
                    key={run.case_id}
                    onClick={() => setSelectedId(run.case_id)}
                    className={`cursor-pointer ${
                      isSel
                        ? "bg-emerald-50/80 dark:bg-emerald-900/20"
                        : "hover:bg-gray-50 dark:hover:bg-gray-700/40"
                    }`}
                  >
                    <td className="px-4 py-3">
                      <div className="font-semibold text-gray-900 dark:text-white">{run.case_id}</div>
                      <div className="text-[11px] text-gray-500 dark:text-gray-400">{run.sku_id}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-gray-900 dark:text-white">{run.repair_tier}</div>
                      <div className="mt-0.5 text-[11px] text-gray-500 dark:text-gray-400">
                        {run.origin}
                      </div>
                    </td>
                    <td className="tabular-nums px-4 py-3 font-semibold whitespace-nowrap text-gray-900 dark:text-white">
                      {formatVi(run.repair_credit_cost)} cr
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      {run.final_status === "REPAIRED_VERIFIED_PASS" ? (
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-md bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
                          <CheckCircle2 className="size-3" />
                          Đạt sau sửa
                        </span>
                      ) : (
                        <span className="inline-flex shrink-0 items-center gap-1 rounded-md bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">
                          <AlertTriangle className="size-3" />
                          Chờ duyệt HITL
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <div className="min-w-0 space-y-4 p-5 lg:col-span-5">
          {active ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-gray-900 px-2 py-0.5 text-xs font-semibold text-white dark:bg-white dark:text-gray-900">
                    {active.case_id}
                  </span>
                  <span className="tabular-nums text-xs text-gray-500 dark:text-gray-400">
                    Khóa lũy đẳng: {active.idempotency_key}
                  </span>
                </div>
                <span
                  className={`inline-flex rounded-md px-2 py-0.5 text-xs font-semibold ${
                    active.circuit_breaker.state === "OPEN"
                      ? "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300"
                      : "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300"
                  }`}
                >
                  Cầu dao: {active.circuit_breaker.state}
                </span>
              </div>

              <h3 className="text-sm font-semibold text-gray-900 dark:text-white">{active.title}</h3>

              <div className="rounded-lg border border-red-200 bg-red-50/70 p-3 text-xs dark:border-red-900/50 dark:bg-red-950/30">
                <div className="font-semibold text-red-800 dark:text-red-300">
                  Trước khi sửa (điểm Ngày 3: {active.initial_score}/100)
                </div>
                <p className="mt-1 leading-relaxed text-red-900/90 dark:text-red-200">
                  {active.original_script}
                </p>
              </div>

              <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-xs dark:border-emerald-900/50 dark:bg-emerald-950/30">
                <div className="font-semibold text-emerald-800 dark:text-emerald-300">
                  Sau khi tự sửa ({active.repair_tier})
                </div>
                <p className="mt-1 leading-relaxed text-emerald-900/90 dark:text-emerald-200">
                  {active.patched_script}
                </p>
              </div>

              <div className="space-y-1.5 rounded-lg bg-gray-50 p-3 text-xs text-gray-700 dark:bg-gray-900/60 dark:text-gray-200">
                <div>
                  <strong className="text-gray-900 dark:text-white">Chiến lược xử lý:</strong>{" "}
                  {active.repair_strategy}
                </div>
                <div>
                  <strong className="text-gray-900 dark:text-white">Điều chỉnh hình ảnh:</strong>{" "}
                  {active.visual_patch}
                </div>
                <div className="tabular-nums">
                  <strong className="text-gray-900 dark:text-white">Chi phí đối chiếu:</strong>{" "}
                  {formatVi(active.repair_credit_cost)} cr so với {formatVi(active.naive_rerun_cost)} cr
                  chạy lại cả đồ thị.
                </div>
              </div>
            </>
          ) : null}
        </div>
      </div>
    </section>
  );
}
