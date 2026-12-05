"use server";

import { cookies } from "next/headers";
import { revalidatePath } from "next/cache";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "https://metropaws-backend.onrender.com";

const NOT_AUTHENTICATED = "Not authenticated.";

type AdminResponse = { ok: true; res: Response } | { ok: false; error: string };

async function adminFetch(path: string, init: RequestInit = {}): Promise<AdminResponse> {
  const cookieStore = await cookies();
  const token = cookieStore.get("admin_token")?.value;
  if (!token) return { ok: false, error: NOT_AUTHENTICATED };

  const res = await fetch(`${BACKEND_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...init.headers,
    },
  });
  return { ok: true, res };
}

async function errorDetail(res: Response, fallback: string): Promise<string> {
  const body = await res.json().catch(() => ({}));
  return (body as { detail?: string })?.detail ?? fallback;
}

/**
 * Set one member's direct-to-provider access.
 *
 * `enabled` is tri-state and null is a real value, not "unchanged": it clears
 * the override so the member follows the global switch again.
 */
export async function updateMemberDirectPayAction(
  memberId: string,
  enabled: boolean | null,
  note: string,
): Promise<{ error: string | null }> {
  const result = await adminFetch(`/admin/members/${memberId}/direct-pay`, {
    method: "PUT",
    body: JSON.stringify({
      direct_pay_enabled: enabled,
      direct_pay_note: note.trim() || null,
    }),
  });
  if (!result.ok) return { error: result.error };
  if (!result.res.ok) return { error: await errorDetail(result.res, "Failed to save.") };

  revalidatePath(`/admin/users/${memberId}`);
  return { error: null };
}

export interface PlanOption {
  planId: string;
  planName: string;
  amountPhp: number;
  discountPhp: number;
  eligible: boolean;
  eligibility: string;
}

interface PlanQuoteRaw {
  plan_id: string;
  final_php: number;
  discount_php: number;
  eligible: boolean;
  eligibility: string;
}

interface PlanRaw {
  id: string;
  name: string;
}

/** Each active plan with the amount to collect for this pet, priced by the server. */
export async function fetchPetPlanOptionsAction(
  memberId: string,
  petId: string,
): Promise<{ options: PlanOption[]; error: string | null }> {
  const [quotes, plans] = await Promise.all([
    adminFetch(`/admin/members/${memberId}/pets/${petId}/plan-quotes`),
    adminFetch("/plans"),
  ]);
  if (!quotes.ok) return { options: [], error: quotes.error };
  if (!plans.ok) return { options: [], error: plans.error };
  if (!quotes.res.ok || !plans.res.ok) {
    return { options: [], error: "Couldn't load plan prices. Try again." };
  }

  const planNames = new Map(
    ((await plans.res.json()) as PlanRaw[]).map((plan) => [plan.id, plan.name]),
  );
  const options = ((await quotes.res.json()) as PlanQuoteRaw[]).map((quote) => ({
    planId: quote.plan_id,
    planName: planNames.get(quote.plan_id) ?? "Plan",
    amountPhp: quote.final_php,
    discountPhp: quote.discount_php,
    eligible: quote.eligible,
    eligibility: quote.eligibility,
  }));
  return { options, error: null };
}

export interface ManualActivation {
  memberId: string;
  petId: string;
  planId: string;
  paymentReference: string;
}

/** Activate a plan the member paid for outside the app (cash, bank or e-wallet). */
export async function activatePetPlanAction(
  activation: ManualActivation,
): Promise<{ error: string | null }> {
  const { memberId, petId, planId, paymentReference } = activation;
  const result = await adminFetch(`/admin/members/${memberId}/pets/${petId}/activate-plan`, {
    method: "POST",
    body: JSON.stringify({ plan_id: planId, payment_reference: paymentReference.trim() }),
  });
  if (!result.ok) return { error: result.error };
  if (!result.res.ok) {
    return { error: await errorDetail(result.res, "Couldn't activate the plan.") };
  }

  revalidatePath(`/admin/users/${memberId}`);
  return { error: null };
}
