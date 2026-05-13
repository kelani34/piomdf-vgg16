"use client";

import { useRouter } from "next/navigation";
import { Database, Download, RefreshCcw, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { EmptyState, HudPanel, PageHeader } from "@/components/console/hud";
import { setLastScan, setStagedFile } from "@/lib/features/scan-slice";
import { useAppDispatch, useAppSelector } from "@/lib/hooks";
import { useDeleteHistoryMutation, useGetHistoryQuery } from "@/lib/piomdf-api";
import type { HistoryRow, ScanResponse } from "@/lib/types";

const EMPTY_IMAGE =
  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='384' height='384' viewBox='0 0 384 384'%3E%3Crect width='384' height='384' fill='%2302080a'/%3E%3Cpath d='M48 192h288M192 48v288' stroke='%2367e8f9' stroke-opacity='.25'/%3E%3Ctext x='192' y='198' text-anchor='middle' fill='%23cffafe' fill-opacity='.55' font-family='monospace' font-size='14'%3Epreview unavailable%3C/text%3E%3C/svg%3E";

function errorDetail(error: unknown) {
  if (!error || typeof error !== "object") return "Unknown history error.";
  if ("data" in error) {
    const data = (error as { data?: unknown }).data;
    if (typeof data === "string") return data;
    if (data && typeof data === "object" && "detail" in data) return String((data as { detail?: unknown }).detail);
  }
  if ("error" in error) return String((error as { error?: unknown }).error);
  return JSON.stringify(error);
}

function toNumber(value: unknown, fallback = 0) {
  const next = Number(value);
  return Number.isFinite(next) ? next : fallback;
}

function restorePayload(row: HistoryRow): ScanResponse {
  const confidence = toNumber(row.confidence);
  return {
    scanId: row.id,
    scan: {
      filename: row.filename || "restored scan",
      file_size_bytes: toNumber(row.file_size_bytes),
      sha256: row.sha256 || "",
      classification: row.classification || "Unknown",
      confidence,
      model_path: row.model_path,
      obfuscation: {
        overall_entropy: toNumber(row.overall_entropy),
        entropy_category: row.overall_entropy && toNumber(row.overall_entropy) >= 7.5 ? "High" : "N/A",
        high_entropy_blocks: 0,
        total_blocks: 0,
        obfuscation_risk_level: row.obfuscation_risk_level || "N/A",
      },
    },
    image: {
      dataUrl: row.image_data_url || EMPTY_IMAGE,
      width: toNumber(row.image_width, 384),
      height: toNumber(row.image_height, 384),
    },
    timeline: [
      {
        title: "Restored Scan",
        detail: `${row.filename || "Scan"} restored from history.`,
        status: "complete",
        channel: "history",
        state: "ok",
      },
      {
        title: "Report Links",
        detail: row.robust_report_path || row.simple_report_path ? "Saved report links are available." : "No saved report links were found.",
        status: row.robust_report_path || row.simple_report_path ? "ready" : "missing",
        channel: "reports",
        state: row.robust_report_path || row.simple_report_path ? "ok" : "warn",
      },
    ],
    reports: {
      simple: row.simple_report_path || "",
      robust: row.robust_report_path || "",
    },
    model: {
      loaded: Boolean(row.model_path),
      path: row.model_path || "n/a",
    },
  };
}

function ReportButtons({ row, apiBaseUrl }: { row: HistoryRow; apiBaseUrl: string }) {
  return (
    <div className="flex flex-wrap gap-2">
      {row.robust_report_path ? (
        <Button asChild variant="outline" size="sm" className="h-8 px-2 text-[10px]">
          <a href={`${apiBaseUrl}${row.robust_report_path}`}><Download className="h-3 w-3" /> Robust</a>
        </Button>
      ) : null}
      {row.simple_report_path ? (
        <Button asChild variant="outline" size="sm" className="h-8 px-2 text-[10px]">
          <a href={`${apiBaseUrl}${row.simple_report_path}`}><Download className="h-3 w-3" /> Simple</a>
        </Button>
      ) : null}
      {!row.robust_report_path && !row.simple_report_path ? <span className="text-cyan-100/40">n/a</span> : null}
    </div>
  );
}

export default function HistoryPage() {
  const router = useRouter();
  const dispatch = useAppDispatch();
  const historyLimit = useAppSelector((state) => state.settings.historyLimit);
  const apiBaseUrl = useAppSelector((state) => state.settings.apiBaseUrl);
  const { data, isFetching, error } = useGetHistoryQuery(historyLimit);
  const [deleteHistory, deleteState] = useDeleteHistoryMutation();

  function restore(row: HistoryRow) {
    dispatch(setLastScan(restorePayload(row)));
    dispatch(setStagedFile(row.filename ? { name: row.filename, size: toNumber(row.file_size_bytes) } : null));
    router.push("/");
  }

  async function remove(row: HistoryRow) {
    await deleteHistory(row.id).unwrap();
  }

  return (
    <>
      <PageHeader title="Scan History" subtitle="Review previous scans, restore a result, or download saved reports." />
      <HudPanel title="Recent Scans" action={isFetching || deleteState.isLoading ? "updating" : undefined}>
        {error ? (
          <EmptyState icon={Database} title="History unavailable" detail={`Could not read ${apiBaseUrl}/history. ${errorDetail(error)}`} />
        ) : data?.rows?.length ? (
          <>
            <div className="space-y-3 md:hidden">
              {data.rows.map((row) => (
                <article key={row.id} className="rounded-lg border border-cyan-300/15 bg-black/30 p-3">
                  <div className="text-safe font-mono text-xs text-cyan-50">{row.filename || "n/a"}</div>
                  <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-cyan-100/65">
                    <div>verdict: {row.classification || "n/a"}</div>
                    <div>risk: {row.obfuscation_risk_level || "n/a"}</div>
                    <div>confidence: {row.confidence ?? "n/a"}</div>
                    <div>{row.created_at || "n/a"}</div>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Button size="sm" onClick={() => restore(row)}><RefreshCcw className="h-4 w-4" /> Restore</Button>
                    <ReportButtons row={row} apiBaseUrl={apiBaseUrl} />
                    <Button size="sm" variant="destructive" onClick={() => remove(row)} disabled={deleteState.isLoading}>
                      <Trash2 className="h-4 w-4" /> Delete
                    </Button>
                  </div>
                </article>
              ))}
            </div>
            <div className="hidden overflow-auto rounded-lg border border-cyan-300/15 md:block">
              <table className="w-full min-w-[1120px] table-fixed text-left font-mono text-xs">
                <thead className="bg-cyan-950/30 text-cyan-100/70">
                  <tr>
                    <th className="w-[180px] p-3">created</th>
                    <th className="p-3">filename</th>
                    <th className="w-[120px] p-3">verdict</th>
                    <th className="w-[120px] p-3">confidence</th>
                    <th className="w-[120px] p-3">risk</th>
                    <th className="w-[180px] p-3">reports</th>
                    <th className="w-[180px] p-3">actions</th>
                  </tr>
                </thead>
                <tbody>
                  {data.rows.map((row) => (
                    <tr key={row.id} className="border-t border-cyan-300/10 text-cyan-50/80">
                      <td className="text-safe p-3 align-top">{row.created_at ?? "n/a"}</td>
                      <td className="hash-safe p-3 align-top">{row.filename ?? "n/a"}</td>
                      <td className="text-safe p-3 align-top">{row.classification ?? "n/a"}</td>
                      <td className="text-safe p-3 align-top">{row.confidence ?? "n/a"}</td>
                      <td className="text-safe p-3 align-top">{row.obfuscation_risk_level ?? "n/a"}</td>
                      <td className="p-3 align-top"><ReportButtons row={row} apiBaseUrl={apiBaseUrl} /></td>
                      <td className="p-3 align-top">
                        <div className="flex flex-wrap gap-2">
                          <Button size="sm" className="h-8 px-2 text-[10px]" onClick={() => restore(row)}>
                            <RefreshCcw className="h-3 w-3" /> Restore
                          </Button>
                          <Button size="sm" variant="destructive" className="h-8 px-2 text-[10px]" onClick={() => remove(row)} disabled={deleteState.isLoading}>
                            <Trash2 className="h-3 w-3" /> Delete
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          <EmptyState icon={Database} title="No scans yet" detail="Run a scan from the overview page. Completed scans will appear here with report links." />
        )}
      </HudPanel>
    </>
  );
}
