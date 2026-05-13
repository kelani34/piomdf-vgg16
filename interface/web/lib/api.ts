import { DEFAULT_API_URL } from "@/lib/features/settings-slice";
import type { ScanResponse } from "@/lib/types";

export type { HealthResponse, HistoryResponse, ScanResponse, TimelineEvent } from "@/lib/types";

export const API_URL = DEFAULT_API_URL;

export function formatBytes(value: number) {
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  return `${(value / 1024 / 1024).toFixed(1)} MB`;
}

export function shortHash(value?: string) {
  if (!value) return "no-sample";
  return value.length > 28 ? `${value.slice(0, 12)}...${value.slice(-12)}` : value;
}

export function riskScore(result: ScanResponse | null) {
  if (!result) return 0;
  const obfuscation = result.scan.obfuscation;
  const density = obfuscation.total_blocks ? obfuscation.high_entropy_blocks / obfuscation.total_blocks : 0;
  let score = Math.round(result.scan.confidence * 55);
  if (result.scan.classification === "Malicious") score += 25;
  if (result.scan.classification === "Unknown") score += 10;
  if (obfuscation.overall_entropy >= 7.5) score += 10;
  if (density >= 0.5) score += 10;
  return Math.max(0, Math.min(score, 100));
}
