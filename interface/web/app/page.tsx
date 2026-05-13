"use client";

import { Activity, Binary, FileSearch, Zap } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EmptyState, HudPanel, MetricTile, MiniChart, PageHeader, RadialCore, Timeline } from "@/components/console/hud";
import { D3ForceGraph, SignalBarChart } from "@/components/console/charts";
import { useScan } from "@/components/console/scan-provider";
import { formatBytes, riskScore } from "@/lib/api";

export default function DashboardPage() {
  const [file, setFile] = useState<File | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);
  const { loading, error, submit, result, signals, stageFile } = useScan();

  function handleFile(nextFile: File | null) {
    setFile(nextFile);
    stageFile(nextFile);
  }

  async function handleSubmit() {
    if (!file) return;
    setLocalError(null);
    try {
      await submit(file);
    } catch (scanError) {
      setLocalError(scanError instanceof Error ? scanError.message : "Scan failed");
    }
  }

  return (
    <>
      <PageHeader
        title="Analysis Overview"
        subtitle="Upload a file, review the verdict, inspect the byte image, and export the report from one workspace."
      />
      <div className="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <MetricTile label="Verdict" value={result?.scan.classification || "Standby"} tone={result?.scan.classification === "Malicious" ? "red" : "cyan"} />
        <MetricTile label="Confidence" value={result ? `${(result.scan.confidence * 100).toFixed(2)}%` : "0.00%"} />
        <MetricTile label="Risk Index" value={`${riskScore(result)}/100`} tone="amber" />
        <MetricTile label="Obfuscation" value={result?.scan.obfuscation.obfuscation_risk_level || "N/A"} tone="violet" />
      </div>

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(280px,420px)_minmax(360px,1fr)_minmax(280px,420px)]">
        <HudPanel title="File Upload" action={loading ? "scanning" : "ready"}>
          <label className="flex min-h-56 cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed border-cyan-300/35 bg-cyan-950/10 p-6 text-center transition hover:bg-cyan-950/20">
            <FileSearch className="mb-4 h-12 w-12 text-cyan-100/80" />
            <span className="text-safe max-w-full text-sm font-semibold leading-5 text-cyan-50">{file ? file.name : "Select PE, ELF, APK, or raw binary"}</span>
            <span className="mt-2 text-xs text-cyan-100/45">{file ? formatBytes(file.size) : "PE, ELF, APK, or raw binary"}</span>
            <input className="hidden" type="file" onChange={(event) => handleFile(event.target.files?.[0] || null)} />
          </label>
          <Button className="mt-4 w-full" onClick={handleSubmit} disabled={!file || loading}>
            {loading ? <Activity className="h-4 w-4 animate-spin" /> : <Zap className="h-4 w-4" />}
            {loading ? "Scanning file" : "Start Scan"}
          </Button>
          {error || localError ? <p className="text-safe mt-3 rounded-md border border-rose-400/40 bg-rose-500/10 p-3 text-xs text-rose-100">{localError || error}</p> : null}
        </HudPanel>
        <HudPanel title="Risk Summary"><RadialCore result={result} /></HudPanel>
        <HudPanel title="Signals"><SignalBarChart signals={signals} /></HudPanel>
      </div>

      <HudPanel title="Scan Timeline" action={result ? "complete" : "waiting"}>
        {result ? <Timeline events={result.timeline} /> : <EmptyState icon={Binary} title="No scan yet" detail="Upload a file to view the scan timeline, graph, byte image, and report outputs." />}
      </HudPanel>

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(280px,420px)]">
        <HudPanel title="Scan Map" action={result ? "ready" : "waiting"}>
          <D3ForceGraph result={result} />
        </HudPanel>
        <div className="space-y-4">
          <HudPanel title="Byte Image">
            {result ? (
              <img src={result.image.dataUrl} alt="Binary grayscale preview" className="aspect-square w-full rounded-lg border border-cyan-300/20 object-cover" />
            ) : (
              <div className="flex aspect-square items-center justify-center rounded-lg border border-cyan-300/15 bg-black/30 text-cyan-100/40"><Binary className="h-14 w-14" /></div>
            )}
          </HudPanel>
          <HudPanel title="Signal Trend"><MiniChart values={signals.map(([, value]) => value)} /></HudPanel>
        </div>
      </div>
      <Badge variant="outline" className="font-mono text-cyan-100">status // {result ? "scan complete" : "waiting"}</Badge>
    </>
  );
}
