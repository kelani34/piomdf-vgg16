import { createSlice, type PayloadAction } from "@reduxjs/toolkit";

export const DEFAULT_API_URL = process.env.NEXT_PUBLIC_PIOMDF_API_URL || "/api/piomdf";

export type ReportMode = "robust" | "simple";

type SettingsState = {
  apiBaseUrl: string;
  reportMode: ReportMode;
  historyLimit: number;
  enableAnimations: boolean;
};

const initialState: SettingsState = {
  apiBaseUrl: DEFAULT_API_URL,
  reportMode: "robust",
  historyLimit: 25,
  enableAnimations: true,
};

const settingsSlice = createSlice({
  name: "settings",
  initialState,
  reducers: {
    setSettings(state, action: PayloadAction<Partial<SettingsState>>) {
      Object.assign(state, action.payload);
    },
    setReportMode(state, action: PayloadAction<ReportMode>) {
      state.reportMode = action.payload;
    },
  },
});

export const { setSettings, setReportMode } = settingsSlice.actions;
export default settingsSlice.reducer;
