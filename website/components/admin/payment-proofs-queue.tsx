"use client";

import { useState, useTransition } from "react";
import Link from "next/link";
import { ImageOff, Loader2, ReceiptText } from "lucide-react";
import { toast } from "sonner";
import {
  confirmPaymentProofAction,
  rejectPaymentProofAction,
} from "@/app/admin/(protected)/payments/actions";

/**
 * Proofs of payment members sent after paying for a plan by QR. While one is
 * here the member's app says "waiting for confirmation" instead of showing
 * the QR codes, so they don't pay twice. Check the company account, then
 * confirm (activates the plan at the QUOTED amount) or reject with a reason
 * the member will read.
 */

export interface AdminPaymentProof {
  id: string;
  member_id: string;
  member_first_name: string;
  member_last_name: string;
  member_email: string | null;
  /** Null once the member removed the pet after sending the proof. */
  pet_name: string | null;
  plan_name: string;
  quoted_amount_centavos: number;
  quoted_discount_centavos: number;
  reference_number: string | null;
  screenshot_url: string | null;
  created_at: string;
}

const CENTAVOS_PER_PESO = 100;
const REFERENCE_MAX_LENGTH = 100;
const REASON_MAX_LENGTH = 500;

const peso = new Intl.NumberFormat("en-PH", {
  style: "currency",
  currency: "PHP",
  minimumFractionDigits: 2,
});

function formatCentavos(centavos: number): string {
  return peso.format(centavos / CENTAVOS_PER_PESO);
}

function formatSubmitted(iso: string): string {
  return new Date(iso).toLocaleString("en-PH", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

const FIELD_CLASS =
  "w-full rounded-lg border border-[oklch(0.90_0.010_258)] bg-[oklch(0.97_0.010_80)] px-3 py-2 text-sm text-[oklch(0.24_0.055_258)] placeholder:text-[oklch(0.68_0.015_258)] focus:border-transparent focus:outline-none focus:ring-2 focus:ring-[oklch(0.72_0.115_82)]";
const PRIMARY_BUTTON =
  "inline-flex items-center gap-2 rounded-lg bg-[oklch(0.24_0.055_258)] px-3 py-2 text-sm font-medium text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40";
const QUIET_BUTTON =
  "px-3 py-2 text-sm text-[oklch(0.48_0.020_258)] hover:text-[oklch(0.24_0.055_258)] disabled:opacity-40";

export function PaymentProofsQueue({
  proofs,
  fetchError,
}: {
  proofs: AdminPaymentProof[];
  fetchError: boolean;
}) {
  if (fetchError) {
    return (
      <p role="alert" className="mb-8 text-sm text-red-600">
        Couldn&apos;t load the proofs of payment waiting to be checked. Refresh to try again.
      </p>
    );
  }
  if (proofs.length === 0) return null;

  return (
    <section aria-labelledby="proofs-heading" className="mb-10">
      <div className="mb-3 flex items-baseline justify-between gap-4">
        <h2
          id="proofs-heading"
          className="text-base font-semibold text-[oklch(0.24_0.055_258)]"
        >
          Proof of payment to check
          <span className="ml-2 tabular-nums text-[oklch(0.48_0.020_258)]">{proofs.length}</span>
        </h2>
        <p className="text-sm text-[oklch(0.48_0.020_258)]">
          Oldest first. Check each amount arrived in the company account.
        </p>
      </div>
      <ul className="space-y-3">
        {proofs.map((proof) => (
          <ProofCard key={proof.id} proof={proof} />
        ))}
      </ul>
    </section>
  );
}

type Mode = "idle" | "confirming" | "rejecting";

function ProofCard({ proof }: { proof: AdminPaymentProof }) {
  const [mode, setMode] = useState<Mode>("idle");
  const [reference, setReference] = useState(proof.reference_number ?? "");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const memberName = `${proof.member_first_name} ${proof.member_last_name}`;
  const petName = proof.pet_name ?? "Removed pet";
  const amount = formatCentavos(proof.quoted_amount_centavos);

  function reset(next: Mode) {
    setError(null);
    setMode(next);
  }

  function confirm() {
    setError(null);
    startTransition(async () => {
      const result = await confirmPaymentProofAction(proof.id, reference);
      if (result.error) {
        setError(result.error);
        return;
      }
      toast.success(`${proof.plan_name} activated for ${petName}.`);
    });
  }

  function reject() {
    setError(null);
    startTransition(async () => {
      const result = await rejectPaymentProofAction(proof.id, reason);
      if (result.error) {
        setError(result.error);
        return;
      }
      toast.success(`${memberName} will see why in the app.`);
    });
  }

  return (
    <li className="rounded-xl border border-[oklch(0.88_0.010_258)] bg-[oklch(0.99_0.005_80)] p-5">
      <div className="flex flex-col gap-5 sm:flex-row">
        <Screenshot url={proof.screenshot_url} petName={petName} />
        <div className="min-w-0 flex-1 space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-[oklch(0.24_0.055_258)]">
                {petName} · {proof.plan_name}
              </p>
              <p className="truncate text-sm text-[oklch(0.48_0.020_258)]">
                <Link
                  href={`/admin/users/${proof.member_id}`}
                  className="underline-offset-2 hover:underline"
                >
                  {memberName}
                </Link>
                {proof.member_email && ` · ${proof.member_email}`}
              </p>
            </div>
            <div className="text-right">
              <p className="text-lg font-bold tabular-nums text-[oklch(0.24_0.055_258)]">
                {amount}
              </p>
              <p className="text-xs text-[oklch(0.48_0.020_258)]">
                {proof.quoted_discount_centavos > 0
                  ? `Quoted with ${formatCentavos(proof.quoted_discount_centavos)} Pack Discount`
                  : "Amount quoted in the app"}
              </p>
            </div>
          </div>

          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
            <dt className="text-[oklch(0.48_0.020_258)]">Reference</dt>
            <dd className="font-mono text-[oklch(0.24_0.055_258)]">
              {proof.reference_number ?? (
                <span className="font-sans text-[oklch(0.48_0.020_258)]">None given</span>
              )}
            </dd>
            <dt className="text-[oklch(0.48_0.020_258)]">Sent</dt>
            <dd className="text-[oklch(0.24_0.055_258)]">{formatSubmitted(proof.created_at)}</dd>
          </dl>

          {mode === "idle" && (
            <div className="flex items-center gap-2">
              <button type="button" onClick={() => reset("confirming")} className={PRIMARY_BUTTON}>
                Payment received
              </button>
              <button type="button" onClick={() => reset("rejecting")} className={QUIET_BUTTON}>
                Reject
              </button>
            </div>
          )}

          {mode === "confirming" && (
            <ReviewPanel
              actionLabel="Activate plan"
              canSubmit={reference.trim().length > 0}
              isPending={isPending}
              onSubmit={confirm}
              onCancel={() => reset("idle")}
            >
              <label className="block">
                <span className="mb-1 block text-xs font-medium text-[oklch(0.48_0.020_258)]">
                  Reference in the company account
                </span>
                <input
                  type="text"
                  value={reference}
                  maxLength={REFERENCE_MAX_LENGTH}
                  disabled={isPending}
                  onChange={(event) => setReference(event.target.value)}
                  placeholder="e.g. GCash ref no."
                  className={FIELD_CLASS}
                />
              </label>
              <p className="text-sm text-[oklch(0.24_0.055_258)]">
                Activate <strong>{proof.plan_name}</strong> for <strong>{petName}</strong>{" "}
                and record <strong>{amount}</strong> as paid. This replaces any current benefits
                with a fresh one-year term.
              </p>
            </ReviewPanel>
          )}

          {mode === "rejecting" && (
            <ReviewPanel
              actionLabel="Reject proof"
              canSubmit={reason.trim().length > 0}
              isPending={isPending}
              onSubmit={reject}
              onCancel={() => reset("idle")}
            >
              <label className="block">
                <span className="mb-1 block text-xs font-medium text-[oklch(0.48_0.020_258)]">
                  Why? The member reads this in the app.
                </span>
                <textarea
                  value={reason}
                  maxLength={REASON_MAX_LENGTH}
                  rows={2}
                  disabled={isPending}
                  onChange={(event) => setReason(event.target.value)}
                  placeholder="e.g. We haven't received ₱2,549.00 yet. Please check the reference number."
                  className={FIELD_CLASS}
                />
              </label>
            </ReviewPanel>
          )}

          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
        </div>
      </div>
    </li>
  );
}

interface ReviewPanelProps {
  actionLabel: string;
  canSubmit: boolean;
  isPending: boolean;
  onSubmit: () => void;
  onCancel: () => void;
  children: React.ReactNode;
}

/** One review step (confirm or reject): its fields, then act or cancel. */
function ReviewPanel({
  actionLabel,
  canSubmit,
  isPending,
  onSubmit,
  onCancel,
  children,
}: ReviewPanelProps) {
  return (
    <div className="space-y-3 border-t border-[oklch(0.92_0.010_258)] pt-4">
      {children}
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={onSubmit}
          disabled={isPending || !canSubmit}
          className={PRIMARY_BUTTON}
        >
          {isPending && <Loader2 size={14} className="animate-spin" />}
          {actionLabel}
        </button>
        <button type="button" onClick={onCancel} disabled={isPending} className={QUIET_BUTTON}>
          Cancel
        </button>
      </div>
    </div>
  );
}

function Screenshot({ url, petName }: { url: string | null; petName: string }) {
  if (!url) {
    return (
      <div className="flex h-36 w-full shrink-0 flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-[oklch(0.88_0.010_258)] text-xs text-[oklch(0.48_0.020_258)] sm:w-28">
        <ImageOff size={16} aria-hidden />
        No screenshot
      </div>
    );
  }
  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className="group relative block h-36 w-full shrink-0 overflow-hidden rounded-lg border border-[oklch(0.88_0.010_258)] bg-white sm:w-28"
    >
      {/* A plain img: the image host (Supabase) is not configured for next/image. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={url}
        alt={`Payment screenshot for ${petName}`}
        className="h-full w-full object-cover object-top"
      />
      <span className="absolute inset-x-0 bottom-0 flex items-center justify-center gap-1 bg-[oklch(0.24_0.055_258)]/80 py-1 text-[11px] font-medium text-white opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
        <ReceiptText size={12} aria-hidden />
        Open full size
      </span>
    </a>
  );
}
