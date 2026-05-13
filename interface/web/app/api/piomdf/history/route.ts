import { copyResponseHeaders, requireUserId, targetUrl } from "@/app/api/piomdf/_proxy";

export async function GET(request: Request) {
  const authState = await requireUserId();
  if ("error" in authState) return authState.error;

  const source = new URL(request.url);
  const limit = source.searchParams.get("limit") || "25";
  const response = await fetch(targetUrl(`/history?limit=${encodeURIComponent(limit)}`), {
    cache: "no-store",
    headers: {
      "X-PIOMDF-User": authState.userId,
    },
  });
  return new Response(await response.text(), {
    status: response.status,
    headers: copyResponseHeaders(response),
  });
}
