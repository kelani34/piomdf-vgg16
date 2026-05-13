"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { HudPanel, PageHeader } from "@/components/console/hud";
import { useScan } from "@/components/console/scan-provider";
import { useAppDispatch, useAppSelector } from "@/lib/hooks";
import { setSettings } from "@/lib/features/settings-slice";
import { piomdfApi, useGetHealthQuery } from "@/lib/piomdf-api";

const settingsSchema = z.object({
  apiBaseUrl: z.string().min(1, "Enter an API path or URL."),
  reportMode: z.enum(["robust", "simple"]),
  historyLimit: z.number().int().min(1).max(100),
  enableAnimations: z.boolean(),
});

type SettingsFormValues = z.infer<typeof settingsSchema>;

export default function SettingsPage() {
  const dispatch = useAppDispatch();
  const settings = useAppSelector((state) => state.settings);
  const { result } = useScan();
  const { data: health, isFetching } = useGetHealthQuery();
  const form = useForm<SettingsFormValues>({
    resolver: zodResolver(settingsSchema),
    defaultValues: settings,
  });

  function onSubmit(values: SettingsFormValues) {
    dispatch(setSettings(values));
    dispatch(piomdfApi.util.invalidateTags(["Health", "History"]));
  }

  return (
    <>
      <PageHeader title="Settings" subtitle="Adjust scan defaults, report preferences, and connection checks." />
      <div className="grid gap-4 xl:grid-cols-[1fr_420px]">
        <HudPanel title="Preferences">
          <Form {...form}>
            <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-5">
              <FormField
                control={form.control}
                name="apiBaseUrl"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>API Path</FormLabel>
                    <FormControl><Input placeholder="/api/piomdf" {...field} /></FormControl>
                    <FormDescription>Used for scans, history, report downloads, and health checks.</FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={form.control}
                name="reportMode"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Default Report Mode</FormLabel>
                    <FormControl>
                      <select
                        className="flex h-10 w-full rounded-md border border-input bg-black/30 px-3 py-2 text-sm"
                        value={field.value}
                        onChange={field.onChange}
                      >
                        <option value="robust">Robust</option>
                        <option value="simple">Simple</option>
                      </select>
                    </FormControl>
                    <FormDescription>Choose the default report detail level.</FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={form.control}
                name="historyLimit"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>History Limit</FormLabel>
                    <FormControl><Input type="number" min={1} max={100} value={field.value} onChange={(event) => field.onChange(Number(event.target.value))} /></FormControl>
                    <FormDescription>Maximum number of rows to show. Valid range: 1-100.</FormDescription>
                    <FormMessage />
                  </FormItem>
                )}
              />
              <FormField
                control={form.control}
                name="enableAnimations"
                render={({ field }) => (
                  <FormItem className="flex items-center justify-between rounded-md border border-cyan-300/15 bg-black/25 p-3">
                    <div>
                      <FormLabel>Animations</FormLabel>
                      <FormDescription>Controls scanline and graph motion where supported.</FormDescription>
                    </div>
                    <FormControl>
                      <input type="checkbox" checked={field.value} onChange={(event) => field.onChange(event.target.checked)} className="h-5 w-5 accent-cyan-300" />
                    </FormControl>
                  </FormItem>
                )}
              />
              <Button type="submit">Save Settings</Button>
            </form>
          </Form>
        </HudPanel>
        <div className="space-y-4">
          <HudPanel title="Connection" action={isFetching ? "checking" : undefined}>
            <div className="space-y-2 font-mono text-sm text-cyan-100/70">
              <div>status: {health?.status ?? "unknown"}</div>
              <div>model: {health?.modelLoaded ? "loaded" : "unavailable"}</div>
              <div>history: {health?.historyConnected ? "connected" : health?.historyConfigured ? "configured, not reachable" : "not connected"}</div>
              <div>report storage: {health?.reportStorageConfigured ? "configured" : "local files"}</div>
              <div>table: {health?.historyTable ?? "n/a"}</div>
              <div>path: {health?.modelPath ?? "n/a"}</div>
              {health?.historyError ? <div className="text-amber-100">history error: {health.historyError}</div> : null}
              {health?.modelError ? <div className="text-amber-100">error: {health.modelError}</div> : null}
            </div>
          </HudPanel>
          <HudPanel title="Model State">
            <div className="font-mono text-sm text-cyan-100/70">{result?.model.loaded ? "loaded" : "unknown until scan"}</div>
          </HudPanel>
        </div>
      </div>
    </>
  );
}
