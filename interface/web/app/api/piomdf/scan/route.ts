import { copyResponseHeaders, requireUserId, targetUrl } from "@/app/api/piomdf/_proxy";

export async function POST(request: Request) {
  const authState = await requireUserId();
  if ("error" in authState) return authState.error;

  const source = new URL(request.url);
  const reportMode = source.searchParams.get("report_mode") || "robust";
  const response = await fetch(targetUrl(`/scan?report_mode=${encodeURIComponent(reportMode)}`), {
    method: "POST",
    body: await request.formData(),
    headers: {
      "X-PIOMDF-User": authState.userId,
    },
  });
  return new Response(await response.text(), {
    status: response.status,
    headers: copyResponseHeaders(response),
  });
}
