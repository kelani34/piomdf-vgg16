"use client";

import { useMemo } from "react";
import { useAppDispatch, useAppSelector } from "@/lib/hooks";
import { setLastScan, setStagedFile } from "@/lib/features/scan-slice";
import { useScanSampleMutation } from "@/lib/piomdf-api";

export function useScan() {
  const dispatch = useAppDispatch();
  const result = useAppSelector((state) => state.scan.lastScan);
  const stagedFile = useAppSelector((state) => state.scan.stagedFile);
  const reportMode = useAppSelector((state) => state.settings.reportMode);
  const [scanSample, scanState] = useScanSampleMutation();

  const signals = useMemo(() => {
    if (!result) {
      return [
        ["Model Confidence", 0],
        ["Entropy Pressure", 0],
        ["High-Entropy Density", 0],
        ["Composite Risk", 0],
      ] as const;
    }
    const obfuscation = result.scan.obfuscation;
    const density = obfuscation.total_blocks ? obfuscation.high_entropy_blocks / obfuscation.total_blocks : 0;
    const composite =
      Math.min(100, Math.round(result.scan.confidence * 55) + (result.scan.classification === "Malicious" ? 25 : 0));
    return [
      ["Model Confidence", result.scan.confidence * 100],
      ["Entropy Pressure", Math.min((obfuscation.overall_entropy / 8) * 100, 100)],
      ["High-Entropy Density", Math.min(density * 100, 100)],
      ["Composite Risk", composite],
    ] as const;
  }, [result]);

  function stageFile(file: File | null) {
    dispatch(setStagedFile(file ? { name: file.name, size: file.size } : null));
  }

  async function submit(file: File) {
    const response = await scanSample({ file, reportMode }).unwrap();
    dispatch(setLastScan(response));
    return response;
  }

  return {
    stagedFile,
    result,
    loading: scanState.isLoading,
    error: scanState.error ? JSON.stringify(scanState.error) : null,
    reportMode,
    signals,
    stageFile,
    submit,
  };
}
