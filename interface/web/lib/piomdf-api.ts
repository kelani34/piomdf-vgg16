import { createApi, fetchBaseQuery, type BaseQueryFn, type FetchArgs, type FetchBaseQueryError } from "@reduxjs/toolkit/query/react";
import type { RootState } from "@/lib/store";
import type { HealthResponse, HistoryResponse, ScanResponse } from "@/lib/types";

const dynamicBaseQuery: BaseQueryFn<string | FetchArgs, unknown, FetchBaseQueryError> = async (args, api, extraOptions) => {
  const state = api.getState() as RootState;
  const baseUrl = state.settings.apiBaseUrl.replace(/\/$/, "");
  const rawBaseQuery = fetchBaseQuery({ baseUrl });
  return rawBaseQuery(args, api, extraOptions);
};

export const piomdfApi = createApi({
  reducerPath: "piomdfApi",
  baseQuery: dynamicBaseQuery,
  tagTypes: ["Health", "History", "Scan"],
  endpoints: (builder) => ({
    getHealth: builder.query<HealthResponse, void>({
      query: () => "/health",
      providesTags: ["Health"],
    }),
    getHistory: builder.query<HistoryResponse, number | void>({
      query: (limit = 25) => `/history?limit=${limit}`,
      providesTags: ["History"],
    }),
    deleteHistory: builder.mutation<{ deleted: boolean; id: number | string }, number | string>({
      query: (id) => ({
        url: `/history/${id}`,
        method: "DELETE",
      }),
      invalidatesTags: ["History"],
    }),
    scanSample: builder.mutation<ScanResponse, { file: File; reportMode: "robust" | "simple" }>({
      query: ({ file, reportMode }) => {
        const formData = new FormData();
        formData.append("file", file);
        return {
          url: `/scan?report_mode=${reportMode}`,
          method: "POST",
          body: formData,
        };
      },
      invalidatesTags: ["History", "Scan"],
    }),
  }),
});

export const { useDeleteHistoryMutation, useGetHealthQuery, useGetHistoryQuery, useScanSampleMutation } = piomdfApi;
