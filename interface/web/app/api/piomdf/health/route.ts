import { copyResponseHeaders, requireUserId, targetUrl } from "@/app/api/piomdf/_proxy";

export async function GET() {
  const authState = await requireUserId();
  if ("error" in authState) return authState.error;

  const response = await fetch(targetUrl("/health"), { cache: "no-store" });
  return new Response(await response.text(), {
    status: response.status,
    headers: copyResponseHeaders(response),
  });
}
