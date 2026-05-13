import { copyResponseHeaders, requireUserId, targetUrl } from "@/app/api/piomdf/_proxy";

export async function DELETE(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const authState = await requireUserId();
  if ("error" in authState) return authState.error;

  const { id } = await params;
  const response = await fetch(targetUrl(`/history/${encodeURIComponent(id)}`), {
    method: "DELETE",
    headers: {
      "X-PIOMDF-User": authState.userId,
    },
  });
  return new Response(await response.text(), {
    status: response.status,
    headers: copyResponseHeaders(response),
  });
}
