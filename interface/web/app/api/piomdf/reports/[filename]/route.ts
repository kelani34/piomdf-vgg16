import { copyResponseHeaders, requireUserId, targetUrl } from "@/app/api/piomdf/_proxy";

export async function GET(_request: Request, { params }: { params: Promise<{ filename: string }> }) {
  const authState = await requireUserId();
  if ("error" in authState) return authState.error;

  const { filename } = await params;
  const response = await fetch(targetUrl(`/reports/${encodeURIComponent(filename)}`), { cache: "no-store" });
  return new Response(response.body, {
    status: response.status,
    headers: copyResponseHeaders(response),
  });
}
