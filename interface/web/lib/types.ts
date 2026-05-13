export type TimelineEvent = {
  title: string;
  detail: string;
  status: string;
  channel: string;
  state: "ok" | "warn" | "fail";
};

export type ScanResponse = {
  scanId?: number | string | null;
  scan: {
    filename: string;
    file_size_bytes: number;
    sha256: string;
    classification: string;
    confidence: number;
    model_path?: string;
    obfuscation: {
      overall_entropy: number;
      entropy_category: string;
      high_entropy_blocks: number;
      total_blocks: number;
      obfuscation_risk_level: string;
    };
  };
  image: { dataUrl: string; width: number; height: number };
  timeline: TimelineEvent[];
  reports: { simple: string; robust: string };
  model: { loaded: boolean; path: string; error?: string };
};

export type HistoryRow = {
  id: number | string;
  created_at?: string;
  user_id?: string;
  filename?: string;
  sha256?: string;
  file_size_bytes?: number;
  classification?: string;
  confidence?: number;
  obfuscation_risk_level?: string;
  overall_entropy?: number;
  model_path?: string;
  simple_report_path?: string;
  robust_report_path?: string;
  image_data_url?: string;
  image_width?: number;
  image_height?: number;
};

export type HealthResponse = {
  status: string;
  modelLoaded: boolean;
  modelPath: string;
  modelError?: string | null;
  historyConfigured?: boolean;
  historyConnected?: boolean;
  historyError?: string | null;
  historyTable?: string | null;
  reportStorageConfigured?: boolean;
};

export type HistoryResponse = {
  rows: HistoryRow[];
};
