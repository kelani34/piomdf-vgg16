import { auth } from "@/auth";

const API_URL = (process.env.PIOMDF_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export async function requireUserId() {
  const session = await auth();
  const userId = session?.user?.id || session?.user?.email;
  if (!userId) {
    return { error: Response.json({ detail: "Unauthorized" }, { status: 401 }) };
  }
  return { userId };
}

export function targetUrl(path: string) {
  return `${API_URL}${path}`;
}

export function copyResponseHeaders(response: Response) {
  const headers = new Headers();
  const contentType = response.headers.get("content-type");
  const contentDisposition = response.headers.get("content-disposition");
  if (contentType) headers.set("content-type", contentType);
  if (contentDisposition) headers.set("content-disposition", contentDisposition);
  return headers;
}
