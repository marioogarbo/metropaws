"use server";

import { cookies } from "next/headers";
import { revalidatePath } from "next/cache";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "https://metropaws-backend.onrender.com";

async function getToken(): Promise<string | null> {
  const cookieStore = await cookies();
  return cookieStore.get("admin_token")?.value ?? null;
}

export type ResendInvoiceState = {
  error: string | null;
  email?: string | null;
  invoiceNo?: string;
};

export async function resendInvoiceAction(
  paymentId: string,
): Promise<ResendInvoiceState> {
  const token = await getToken();
  if (!token) return { error: "Not authenticated." };

  try {
    const res = await fetch(
      `${BACKEND_URL}/admin/payments/${paymentId}/resend-invoice`,
      {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store",
      },
    );

    if (!res.ok) {
      if (res.status === 401) return { error: "Session expired. Please log in again." };
      const body = await res.json().catch(() => null);
      return {
        error:
          (body as { detail?: string } | null)?.detail ??
          "Couldn't send the receipt. Please try again.",
      };
    }

    const body = (await res.json().catch(() => null)) as
      | { email?: string | null; invoice_no?: string }
      | null;
    return { error: null, email: body?.email ?? null, invoiceNo: body?.invoice_no };
  } catch {
    return { error: "Network error. Please try again." };
  }
}

export type ProofReviewState = { error: string | null };

async function reviewProof(
  proofId: string,
  verb: "confirm" | "reject",
  body: Record<string, string | null>,
): Promise<ProofReviewState> {
  const token = await getToken();
  if (!token) return { error: "Not authenticated." };

  try {
    const res = await fetch(
      `${BACKEND_URL}/admin/payment-proofs/${encodeURIComponent(proofId)}/${verb}`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(body),
        cache: "no-store",
      },
    );
    if (!res.ok) {
      if (res.status === 401) return { error: "Session expired. Please log in again." };
      const detail = (await res.json().catch(() => null)) as { detail?: unknown } | null;
      return {
        error:
          typeof detail?.detail === "string"
            ? detail.detail
            : "Couldn't save that. Please try again.",
      };
    }
  } catch {
    return { error: "Network error. Please try again." };
  }

  revalidatePath("/admin/payments");
  return { error: null };
}

/** The money arrived: activate the plan at the amount the member was quoted. */
export async function confirmPaymentProofAction(
  proofId: string,
  paymentReference: string,
): Promise<ProofReviewState> {
  return reviewProof(proofId, "confirm", {
    payment_reference: paymentReference.trim() || null,
  });
}

/** The money did not arrive. The member sees `reason` in the app. */
export async function rejectPaymentProofAction(
  proofId: string,
  reason: string,
): Promise<ProofReviewState> {
  return reviewProof(proofId, "reject", { reason: reason.trim() });
}
