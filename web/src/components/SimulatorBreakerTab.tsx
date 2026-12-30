import { useMemo, useState } from "react";
import { Play, ShieldAlert, ShieldCheck } from "lucide-react";
import { formatVi, simulateTier0Repair } from "@/lib/repairUtils";

const SAMPLE_DEFECTS = [
  {
    label: "Rò nháp CoT (Probe 3)",
    text: "Hmm, need to be under 16 words... Tinh chất bí đao Cocoon N7 giúp làm dịu da dầu mụn dịu nhẹ.",
  },
  {
    label: "Lệch workspace (Probe 4)",
    text: "Theo bộ nhận diện Vinsmart Future, Gel rửa mặt bí đao Cocoon 140 ml làm sạch dịu nhẹ hằng ngày.",
  },
  {
    label: "Thẻ TTS + Trộn N7/N15",
    text: "[giọng ấm áp, chậm rãi] Tinh chất bí đao N7 chứa 15% Niacinamide giá niêm yết 486.000 đ giúp đều màu da.",
  },
  {
    label: "Lỗi pháp lý nặng (Cần Tầng 1)",
    text: "Tinh chất bí đao Cocoon N7 đặc trị mụn tận gốc chỉ sau 3 ngày, hết mụn 100%.",
  },
];

export function SimulatorBreakerTab() {
  const [draft, setDraft] = useState<string>(SAMPLE_DEFECTS[0].text);
  const [retryCount, setRetryCount] = useState<number>(1);
  const [spentCredits, setSpentCredits] = useState<number>(30);
  const [repeatSameGate, setRepeatSameGate] = useState<boolean>(false);

  const patch = useMemo(() => simulateTier0Repair(draft), [draft]);

  const breakerReasons = useMemo(() => {
    const reasons: string[] = [];
    if (retryCount >= 2) reasons.push("Chạm trần 2 vòng tự sửa tối đa.");
    if (spentCredits >= 120) reasons.push("Chạm trần ngân sách 120 credit cho 1 ca.");
    if (repeatSameGate) reasons.push("Lặp lại cùng một cổng lỗi không tiến triển (NO_PROGRESS_LOOP).");
    return reasons;
  }, [retryCount, spentCredits, repeatSameGate]);

  const breakerOpen = breakerReasons.length > 0;

  return (
    <div className="space-y-6">
      <section className="rounded-lg border border-gray-200 bg-white shadow-xs dark:border-gray-700 dark:bg-gray-800">
        <div className="border-b border-gray-200 px-5 py-4 dark:border-gray-700">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">
            Phòng thí nghiệm tự vá Tầng 0 (0 credit, xác minh tức thì)
          </h2>
          <p className="mt-0.5 text-xs text-gray-600 dark:text-gray-400">
            Nhập câu lỗi hoặc chọn mẫu thực đo từ Ngày 2 và Ngày 3 để kiểm tra khả năng tự vá không tốn credit.
          </p>
        </div>

        <div className="space-y-4 p-5">
          <div className="flex flex-wrap gap-2">
            {SAMPLE_DEFECTS.map((sample) => (
              <button
                key={sample.label}
                type="button"
                onClick={() => setDraft(sample.text)}
                className="inline-flex cursor-pointer items-center gap-x-1.5 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-200 dark:hover:bg-gray-600"
              >
                <Play className="size-3 text-emerald-600 dark:text-emerald-400" />
                {sample.label}
              </button>
            ))}
          </div>

          <div className="grid gap-4 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <label htmlFor="repair-draft-box" className="mb-1.5 block text-xs font-semibold text-gray-900 dark:text-white">
                Đầu vào nghi ngờ lỗi
              </label>
              <textarea
                id="repair-draft-box"
                rows={4}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                className="w-full rounded-lg border border-gray-300 bg-gray-50 p-3 text-sm text-gray-900 dark:border-gray-600 dark:bg-gray-700 dark:text-white"
              />
            </div>

            <div className="space-y-2.5 rounded-lg bg-gray-50 p-4 text-xs lg:col-span-6 dark:bg-gray-900/60">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-gray-900 dark:text-white">Kết quả sau Tầng 0</span>
                <span
                  className={`inline-flex rounded-md px-2.5 py-0.5 font-semibold ${
                    patch.resolvedAtTier0
                      ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300"
                      : patch.remainingDefects.length > 0
                        ? "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300"
                        : "bg-gray-200 text-gray-800 dark:bg-gray-700 dark:text-gray-200"
                  }`}
                >
                  {patch.resolvedAtTier0
                    ? "Đã vá sạch ở 0 credit"
                    : patch.remainingDefects.length > 0
                      ? "Chuyển Tầng 1 (17 đến 30 cr)"
                      : "Bản gốc đã sạch"}
                </span>
              </div>

              <div className="rounded-lg border border-gray-200 bg-white p-3 text-sm text-gray-900 dark:border-gray-700 dark:bg-gray-800 dark:text-white">
                {patch.patched}
              </div>

              {patch.actions.length > 0 ? (
                <ul className="list-disc space-y-1 pl-4 text-emerald-700 dark:text-emerald-300">
                  {patch.actions.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
              ) : null}

              {patch.remainingDefects.length > 0 ? (
                <ul className="list-disc space-y-1 pl-4 text-amber-700 dark:text-amber-300">
                  {patch.remainingDefects.map((d) => (
                    <li key={d}>{d}</li>
                  ))}
                </ul>
              ) : null}
            </div>
          </div>
        </div>
      </section>

      <section className="rounded-lg border border-gray-200 bg-white shadow-xs dark:border-gray-700 dark:bg-gray-800">
        <div className="border-b border-gray-200 px-5 py-4 dark:border-gray-700">
          <h2 className="text-base font-semibold text-gray-900 dark:text-white">
            Trình kiểm thử Cầu dao ngắt mạch (Circuit Breaker)
          </h2>
          <p className="mt-0.5 text-xs text-gray-600 dark:text-gray-400">
            Thay đổi số vòng sửa, chi phí tích lũy và trạng thái lặp lỗi để kiểm tra cơ chế ngắt mạch bảo vệ ví.
          </p>
        </div>

        <div className="grid gap-5 p-5 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-6 text-xs">
            <div>
              <div className="mb-1 flex justify-between font-medium text-gray-900 dark:text-white">
                <label htmlFor="retry-slider">Số vòng tự sửa đã thực hiện</label>
                <span className="tabular-nums font-bold">{retryCount} / 2 vòng</span>
              </div>
              <input
                id="retry-slider"
                type="range"
                min={0}
                max={4}
                step={1}
                value={retryCount}
                onChange={(e) => setRetryCount(Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </div>

            <div>
              <div className="mb-1 flex justify-between font-medium text-gray-900 dark:text-white">
                <label htmlFor="credit-slider">Tổng credit tích lũy của ca đang sửa</label>
                <span className="tabular-nums font-bold">{formatVi(spentCredits)} / 120 cr</span>
              </div>
              <input
                id="credit-slider"
                type="range"
                min={0}
                max={320}
                step={10}
                value={spentCredits}
                onChange={(e) => setSpentCredits(Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </div>

            <label className="flex cursor-pointer items-center gap-2.5 text-gray-800 dark:text-gray-200">
              <input
                type="checkbox"
                checked={repeatSameGate}
                onChange={(e) => setRepeatSameGate(e.target.checked)}
                className="size-4 rounded border-gray-300 text-emerald-600"
              />
              Trượt lặp lại cùng một cổng lỗi giữa vòng trước và vòng hiện tại
            </label>
          </div>

          <div className="flex flex-col justify-between rounded-lg bg-gray-50 p-4 text-xs lg:col-span-6 dark:bg-gray-900/60">
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold text-gray-900 dark:text-white">Trạng thái cầu dao</span>
              <span
                className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-semibold ${
                  breakerOpen
                    ? "bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300"
                    : "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300"
                }`}
              >
                {breakerOpen ? (
                  <>
                    <ShieldAlert className="size-3.5" />
                    OPEN (Ngắt mạch chuyển HITL)
                  </>
                ) : (
                  <>
                    <ShieldCheck className="size-3.5" />
                    CLOSED (Cho phép sửa có kiểm soát)
                  </>
                )}
              </span>
            </div>

            {breakerOpen ? (
              <ul className="mt-3 list-disc space-y-1.5 pl-4 text-red-700 dark:text-red-300">
                {breakerReasons.map((r) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>
            ) : (
              <p className="mt-3 leading-relaxed text-emerald-700 dark:text-emerald-300">
                Đang nằm trong vùng an toàn (dưới 2 vòng và dưới 120 credit). Hệ thống cho phép thực
                thi bước sửa kế tiếp kèm ghi nhận khóa lũy đẳng SHA-256.
              </p>
            )}

            <div className="mt-4 border-t border-gray-200 pt-2.5 text-[11px] text-gray-500 dark:border-gray-700 dark:text-gray-400">
              Quy tắc bất biến: khi cầu dao OPEN hoặc quá hạn HITL, hệ thống tuyệt đối không tự duyệt phát hành.
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
