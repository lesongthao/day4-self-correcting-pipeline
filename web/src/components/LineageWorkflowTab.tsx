import { useMemo, useState } from "react";
import { CheckCircle2, Download, FileJson, GitBranch } from "lucide-react";
import { downloadJsonFile, formatVi } from "@/lib/repairUtils";
import type { Day4Contract, RepairReport, WorkflowDoc } from "@/types";

interface LineageWorkflowTabProps {
  report: RepairReport;
  contract: Day4Contract;
  workflow: WorkflowDoc;
}

export function LineageWorkflowTab({ report, contract, workflow }: LineageWorkflowTabProps) {
  const nodes = workflow.workflow.graph.nodes;
  const edges = workflow.workflow.graph.edges;
  const [selectedId, setSelectedId] = useState<string>(nodes[0]?.id ?? "");

  const selectedNode = useMemo(
    () => nodes.find((n) => n.id === selectedId) ?? nodes[0] ?? null,
    [nodes, selectedId],
  );
  const nodeMap = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);

  const milestones = [
    {
      day: "Ngày 1",
      title: `Cocoon Bí Đao (${report.upstream.day1.sku_codes.length} SKU, ${report.upstream.day1.net_credit_spent} cr sống)`,
      detail: `Đồ thị 17 bước Fail-Closed, 12 luật Luật 75/2025, ảnh sống Seedream 5.5 (ΔE00 = ${formatVi(report.upstream.day1.live_image_delta_e00, 3)}) và audio 0:07 Eleven v4.`,
    },
    {
      day: "Ngày 2",
      title: `Giải mã Harness (${report.upstream.day2.confirmed_count}/10 giả thuyết, ${formatVi(report.upstream.day2.probe_credits_spent)} cr)`,
      detail: `Chạy sống 4/4 Probe: ngắn mạch if 0 cr, cô lập refs, phát hiện rò CoT Probe 3 và Agent đắt gấp 2,93 lần Node Viết (${formatVi(report.upstream.day2.agent_credits)} so với ${formatVi(report.upstream.day2.text_credits)} cr).`,
    },
    {
      day: "Ngày 3",
      title: `Kiểm định Video 3 tầng (Judge V2 Kappa ${formatVi(report.upstream.day3.judge_v2_kappa, 3)})`,
      detail: `Chấm 12 ca thực chiến, hiệu chuẩn Wilson CI và Paired Bootstrap (p = ${formatVi(report.upstream.day3.paired_bootstrap_p_value ?? 0.001, 4)}), xuất backlog ${report.upstream.day3.backlog_count} ca lỗi sang Ngày 4.`,
    },
    {
      day: "Ngày 4",
      title: `Đường ống Tự sửa 0-Credit-First (tiết kiệm ${formatVi(report.summary_metrics.credit_saving_pct, 2)}%)`,
      detail: `Tự vá ${report.summary_metrics.zero_credit_repaired}/8 ca ở 0 credit, sửa sạch ${report.summary_metrics.repaired_verified_pass}/8 ca, ngắt mạch HITL ${report.summary_metrics.hitl_escalated} ca vượt trần.`,
    },
  ];

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-gray-200 bg-white shadow-xs dark:border-gray-700 dark:bg-gray-800">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 px-5 py-4 dark:border-gray-700">
          <div>
            <h2 className="text-base font-semibold text-gray-900 dark:text-white">
              Đồ thị tự sửa lỗi 9 bước chuẩn pam.workflow v1 ({report.workflow_meta.node_count} node /{" "}
              {report.workflow_meta.edge_count} cạnh)
            </h2>
            <p className="mt-0.5 text-xs text-gray-600 dark:text-gray-400">
              0 lỗi lược đồ tĩnh, không chu trình vô hạn, ước tính {report.workflow_meta.estimated_live_credits}.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => downloadJsonFile(report.workflow_meta.filename, workflow)}
              className="inline-flex cursor-pointer items-center gap-x-2 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-emerald-700"
            >
              <Download className="size-3.5" />
              Tải {report.workflow_meta.filename}
            </button>
            <button
              type="button"
              onClick={() => downloadJsonFile("day4-self-correct-contract.json", contract)}
              className="inline-flex cursor-pointer items-center gap-x-2 rounded-lg border border-gray-200 bg-white px-3.5 py-2 text-xs font-medium text-gray-800 hover:bg-gray-50 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-200"
            >
              <FileJson className="size-3.5" />
              Xuất hợp đồng Ngày 4
            </button>
          </div>
        </div>

        <div className="grid gap-5 p-5 lg:grid-cols-12">
          <div className="min-w-0 overflow-x-auto rounded-lg border border-gray-200 bg-gray-50 p-3 lg:col-span-8 dark:border-gray-700 dark:bg-gray-900/60">
            <svg viewBox="0 0 2060 540" className="h-[310px] w-full min-w-[700px]">
              {edges.map((edge) => {
                const s = nodeMap.get(edge.source);
                const t = nodeMap.get(edge.target);
                if (!s || !t) return null;
                const x1 = s.position.x + 225;
                const y1 = s.position.y + 34;
                const x2 = t.position.x;
                const y2 = t.position.y + 34;
                const color =
                  edge.port === "else" ? "#dc2626" : edge.port === "then" ? "#059669" : "#6b7280";
                return (
                  <g key={edge.id}>
                    <path
                      d={`M ${x1} ${y1} C ${(x1 + x2) / 2} ${y1}, ${(x1 + x2) / 2} ${y2}, ${x2} ${y2}`}
                      fill="none"
                      stroke={color}
                      strokeWidth={2.5}
                    />
                    {edge.port ? (
                      <text
                        x={(x1 + x2) / 2}
                        y={(y1 + y2) / 2 - 8}
                        textAnchor="middle"
                        fontSize={12}
                        fontWeight={600}
                        fill={color}
                      >
                        {edge.port === "then" ? "Có" : "Không"}
                      </text>
                    ) : null}
                  </g>
                );
              })}
              {nodes.map((node) => {
                const isSel = node.id === selectedNode?.id;
                return (
                  <g
                    key={node.id}
                    transform={`translate(${node.position.x}, ${node.position.y})`}
                    onClick={() => setSelectedId(node.id)}
                    className="cursor-pointer"
                  >
                    <rect
                      width={225}
                      height={68}
                      rx={10}
                      fill={isSel ? "#059669" : "#ffffff"}
                      stroke={isSel ? "#047857" : "#d1d5db"}
                      strokeWidth={isSel ? 2.5 : 1.5}
                    />
                    <text
                      x={12}
                      y={22}
                      fontSize={11}
                      fontWeight={700}
                      fill={isSel ? "#d1fae5" : "#059669"}
                    >
                      {node.type.toUpperCase()} ({node.id})
                    </text>
                    <text
                      x={12}
                      y={46}
                      fontSize={12}
                      fontWeight={600}
                      fill={isSel ? "#ffffff" : "#111827"}
                    >
                      {node.label.length > 26 ? `${node.label.slice(0, 26)}...` : node.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          <div className="flex min-w-0 flex-col gap-2 rounded-lg bg-gray-50 p-4 lg:col-span-4 dark:bg-gray-900/60">
            <div className="flex items-center gap-2 text-xs font-semibold text-gray-900 dark:text-white">
              <GitBranch className="size-4 text-emerald-600 dark:text-emerald-400" />
              Chi tiết bước: {selectedNode?.id}
            </div>
            <div className="text-xs text-gray-600 dark:text-gray-400">{selectedNode?.label}</div>
            <pre className="max-h-64 overflow-auto rounded-lg border border-gray-200 bg-white p-3 text-[11px] leading-relaxed text-gray-800 dark:border-gray-700 dark:bg-gray-800 dark:text-gray-200">
              {selectedNode ? JSON.stringify(selectedNode.config, null, 2) : ""}
            </pre>
          </div>
        </div>
      </section>

      <section className="rounded-lg border border-gray-200 bg-white p-5 shadow-xs dark:border-gray-700 dark:bg-gray-800">
        <h2 className="text-base font-semibold text-gray-900 dark:text-white">
          Mạch dữ liệu xuyên suốt từ Ngày 1 đến Ngày 4 và bàn giao Ngày 5 đến Ngày 8
        </h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {milestones.map((ms) => (
            <div
              key={ms.day}
              className="flex flex-col gap-2 rounded-lg border border-gray-200 bg-gray-50 p-4 dark:border-gray-700 dark:bg-gray-900/60"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex rounded-md bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
                  {ms.day}
                </span>
                <CheckCircle2 className="size-4 text-emerald-600 dark:text-emerald-400" />
              </div>
              <div className="text-sm font-semibold text-gray-900 dark:text-white">{ms.title}</div>
              <p className="text-xs leading-relaxed text-gray-600 dark:text-gray-400">{ms.detail}</p>
            </div>
          ))}
        </div>
        <p className="mt-4 rounded-lg bg-gray-50 p-3.5 text-xs leading-relaxed text-gray-700 dark:bg-gray-900/60 dark:text-gray-200">
          <strong className="text-gray-900 dark:text-white">Định hướng bàn giao Ngày 5 đến Ngày 8:</strong>{" "}
          {contract.downstream_handoff.day5_to_day8}
        </p>
      </section>
    </div>
  );
}
