"use client";

import { Copy, Download, Expand, X } from "lucide-react";
import { useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { EmptyState, HudPanel, PageHeader } from "@/components/console/hud";
import { useScan } from "@/components/console/scan-provider";
import { useAppSelector } from "@/lib/hooks";

export default function ReportsPage() {
  const { result } = useScan();
  const apiBaseUrl = useAppSelector((state) => state.settings.apiBaseUrl.replace(/\/$/, ""));
  const [imageOpen, setImageOpen] = useState(false);
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">("idle");
  const evidenceJson = useMemo(() => (result ? JSON.stringify(result.scan, null, 2) : "{}"), [result]);

  async function copyEvidence() {
    try {
      await navigator.clipboard.writeText(evidenceJson);
      setCopyState("copied");
      window.setTimeout(() => setCopyState("idle"), 1600);
    } catch {
      setCopyState("failed");
      window.setTimeout(() => setCopyState("idle"), 2000);
    }
  }

  return (
    <>
      <PageHeader title="Reports" subtitle="Download the current scan report and inspect the supporting evidence." />
      <div className="grid gap-4 xl:grid-cols-2">
        <HudPanel title="Report Files" action={result ? "ready" : "waiting"}>
          {result ? (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-3">
                <Button asChild><a href={`${apiBaseUrl}${result.reports.robust}`}><Download className="h-4 w-4" /> Robust PDF</a></Button>
                <Button asChild variant="outline"><a href={`${apiBaseUrl}${result.reports.simple}`}><Download className="h-4 w-4" /> Simple PDF</a></Button>
              </div>
              <button
                type="button"
                onClick={() => setImageOpen(true)}
                className="group relative block w-full overflow-hidden rounded-lg border border-cyan-300/20 bg-black/50 text-left"
              >
                <img src={result.image.dataUrl} alt="Binary grayscale evidence" className="max-h-[420px] w-full object-cover opacity-85 transition group-hover:scale-[1.015] group-hover:opacity-100" />
                <span className="absolute right-3 top-3 inline-flex items-center gap-2 rounded-md border border-cyan-200/35 bg-black/75 px-3 py-2 font-mono text-[10px] uppercase text-cyan-50">
                  <Expand className="h-3.5 w-3.5" />
                  expand image
                </span>
              </button>
            </div>
          ) : (
            <EmptyState icon={Download} title="No report generated" detail="Run an analysis first. Robust and simple report links appear here after scan completion." />
          )}
        </HudPanel>
        <HudPanel title="Scan Data" action={copyState === "copied" ? "copied" : copyState === "failed" ? "copy failed" : undefined}>
          <div className="mb-3 flex justify-end">
            <Button type="button" variant="outline" size="sm" onClick={copyEvidence} disabled={!result}>
              <Copy className="h-4 w-4" />
              {copyState === "copied" ? "Copied" : "Copy JSON"}
            </Button>
          </div>
          <pre className="hash-safe max-h-[520px] overflow-auto whitespace-pre-wrap rounded-md bg-black/50 p-4 text-xs leading-5 text-cyan-100/75">{evidenceJson}</pre>
        </HudPanel>
      </div>
      {imageOpen && result ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 p-3 backdrop-blur-sm sm:p-6" role="dialog" aria-modal="true" aria-label="Expanded binary grayscale evidence">
          <div className="relative max-h-full w-full max-w-6xl overflow-hidden rounded-lg border border-cyan-300/30 bg-black shadow-[0_0_80px_rgba(34,211,238,.18)]">
            <div className="flex items-center justify-between border-b border-cyan-300/15 px-4 py-3">
              <div className="text-safe font-mono text-xs uppercase text-cyan-100/70">{result.scan.filename}</div>
              <Button type="button" variant="outline" size="sm" onClick={() => setImageOpen(false)} aria-label="Close image dialog">
                <X className="h-4 w-4" />
              </Button>
            </div>
            <div className="max-h-[82vh] overflow-auto p-3">
              <img src={result.image.dataUrl} alt="Expanded binary grayscale evidence" className="mx-auto max-w-none rounded-md border border-cyan-300/15" />
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
