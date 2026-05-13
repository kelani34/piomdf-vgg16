import { createSlice, type PayloadAction } from "@reduxjs/toolkit";
import type { ScanResponse } from "@/lib/types";

type ScanState = {
  lastScan: ScanResponse | null;
  stagedFile: {
    name: string;
    size: number;
  } | null;
};

const initialState: ScanState = {
  lastScan: null,
  stagedFile: null,
};

const scanSlice = createSlice({
  name: "scan",
  initialState,
  reducers: {
    setLastScan(state, action: PayloadAction<ScanResponse>) {
      state.lastScan = action.payload;
    },
    clearLastScan(state) {
      state.lastScan = null;
    },
    setStagedFile(state, action: PayloadAction<{ name: string; size: number } | null>) {
      state.stagedFile = action.payload;
    },
  },
});

export const { setLastScan, clearLastScan, setStagedFile } = scanSlice.actions;
export default scanSlice.reducer;
