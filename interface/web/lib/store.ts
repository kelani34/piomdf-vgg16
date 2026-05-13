import { configureStore } from "@reduxjs/toolkit";
import settingsReducer from "@/lib/features/settings-slice";
import scanReducer from "@/lib/features/scan-slice";
import { piomdfApi } from "@/lib/piomdf-api";

export const store = configureStore({
  reducer: {
    settings: settingsReducer,
    scan: scanReducer,
    [piomdfApi.reducerPath]: piomdfApi.reducer,
  },
  middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(piomdfApi.middleware),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
