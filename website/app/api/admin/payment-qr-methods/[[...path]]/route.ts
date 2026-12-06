import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "https://metropaws-backend.onrender.com";

type RouteContext = { params: Promise<{ path?: string[] }> };

/**
 * Forwards the Settings page's Pay by QR changes to the backend.
 *
 * A route handler rather than a server action because QR images are uploaded
 * here, and server actions refuse request bodies over 1 MB by default — a
 * phone screenshot of a QR code is often bigger. The admin JWT lives in an
 * httpOnly cookie, so this same-origin route reads it and sends it as a Bearer
 * token. The body is passed through untouched, Content-Type (and its multipart
 * boundary) included.
 */
async function forward(request: NextRequest, { params }: RouteContext) {
  const token = (await cookies()).get("admin_token")?.value;
  if (!token) {
    return NextResponse.json({ detail: "Not authenticated." }, { status: 401 });
  }

  const { path = [] } = await params;
  const suffix = path.map(encodeURIComponent).join("/");
  const contentType = request.headers.get("Content-Type");
  const body = request.method === "DELETE" ? undefined : await request.arrayBuffer();

  const res = await fetch(
    `${BACKEND_URL}/admin/payment-qr-methods${suffix ? `/${suffix}` : ""}`,
    {
      method: request.method,
      headers: {
        Authorization: `Bearer ${token}`,
        ...(contentType ? { "Content-Type": contentType } : {}),
      },
      body,
      cache: "no-store",
    },
  );

  if (res.status === 204) return new NextResponse(null, { status: 204 });
  const payload = await res.json().catch(() => ({ detail: "Unexpected response." }));
  return NextResponse.json(payload, { status: res.status });
}

export const POST = forward;
export const PUT = forward;
export const DELETE = forward;
