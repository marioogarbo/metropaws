"use client";

import { useState, useTransition } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import {
  activatePetPlanAction,
  fetchPetPlanOptionsAction,
  type PlanOption,
} from "@/app/admin/(protected)/users/[id]/actions";

/**
 * Activate a plan the member paid for outside the app — the only way to a
 * plan while online payment is switched off. The amount comes from the
 * server, the same figure checkout would charge, so the admin collects the
 * right sum before confirming. Activating REPLACES the pet's current benefits.
 */

const BLOCKED_REASONS: Record<string, string> = {
  current_plan: "Already on this plan",
  lower_plan: "Lower than the current plan",
  benefits_used: "Benefits already used this term",
};

const peso = new Intl.NumberFormat("en-PH", {
  style: "currency",
  currency: "PHP",
  maximumFractionDigits: 0,
});

type Step = "closed" | "choosing" | "confirming";

export function PetPlanActivation({
  memberId,
  petId,
  petName,
}: {
  memberId: string;
  petId: string;
  petName: string;
}) {
  const [step, setStep] = useState<Step>("closed");
  const [options, setOptions] = useState<PlanOption[]>([]);
  const [selectedPlanId, setSelectedPlanId] = useState<string | null>(null);
  const [reference, setReference] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  const selected = options.find((option) => option.planId === selectedPlanId) ?? null;
  const canReview = selected !== null && reference.trim().length > 0;

  function open() {
    setError(null);
    startTransition(async () => {
      const result = await fetchPetPlanOptionsAction(memberId, petId);
      if (result.error) {
        setError(result.error);
        return;
      }
      setOptions(result.options);
      setStep("choosing");
    });
  }

  function close() {
    setStep("closed");
    setSelectedPlanId(null);
    setReference("");
    setError(null);
  }

  function activate() {
    if (!selected) return;
    setError(null);
    startTransition(async () => {
      const result = await activatePetPlanAction({
        memberId,
        petId,
        planId: selected.planId,
        paymentReference: reference,
      });
      if (result.error) {
        setError(result.error);
        setStep("choosing");
        return;
      }
      toast.success(`${selected.planName} activated for ${petName}.`);
      close();
    });
  }

  if (step === "closed") {
    return (
      <div className="px-5 py-4 border-t border-[oklch(0.92_0.010_258)]">
        <button
          type="button"
          onClick={open}
          disabled={isPending}
          className="inline-flex items-center gap-2 rounded-lg border border-[oklch(0.88_0.010_258)] px-3 py-2 text-xs font-medium text-[oklch(0.24_0.055_258)] transition-colors hover:border-[oklch(0.72_0.115_82)] disabled:opacity-60"
        >
          {isPending && <Loader2 size={12} className="animate-spin" />}
          Activate plan paid in person
        </button>
        {error && (
          <p role="alert" className="mt-2 text-xs text-red-600">
            {error}
          </p>
        )}
      </div>
    );
  }

  return (
    <div className="px-5 py-4 border-t border-[oklch(0.92_0.010_258)] space-y-3">
      {step === "choosing" ? (
        <>
          <p className="text-[oklch(0.72_0.115_82)] text-[10px] font-semibold uppercase tracking-widest">
            Plan paid in person
          </p>
          <div role="radiogroup" aria-label={`Plan for ${petName}`} className="space-y-1.5">
            {options.map((option) => {
              const active = option.planId === selectedPlanId;
              return (
                <button
                  key={option.planId}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  disabled={!option.eligible || isPending}
                  onClick={() => setSelectedPlanId(option.planId)}
                  className={cn(
                    "w-full flex items-center justify-between gap-3 rounded-lg border px-3 py-2 text-left transition-colors",
                    "disabled:cursor-not-allowed disabled:opacity-50",
                    active
                      ? "border-[oklch(0.24_0.055_258)] bg-[oklch(0.24_0.055_258)] text-white"
                      : "border-[oklch(0.90_0.010_258)] bg-[oklch(0.97_0.010_80)] text-[oklch(0.24_0.055_258)] hover:border-[oklch(0.72_0.115_82)]",
                  )}
                >
                  <span className="text-xs font-medium">
                    {option.planName}
                    {!option.eligible && (
                      <span className="block text-[10px] font-normal">
                        {BLOCKED_REASONS[option.eligibility] ?? "Not available now"}
                      </span>
                    )}
                  </span>
                  <span className="text-xs font-semibold tabular-nums">
                    {peso.format(option.amountPhp)}
                  </span>
                </button>
              );
            })}
          </div>
          <label className="block">
            <span className="mb-1 block text-[11px] font-medium text-[oklch(0.48_0.020_258)]">
              Payment reference
            </span>
            <input
              type="text"
              value={reference}
              maxLength={100}
              disabled={isPending}
              onChange={(event) => setReference(event.target.value)}
              placeholder="e.g. GoTyme ref no., or CASH-05DEC"
              className="w-full rounded-lg border border-[oklch(0.90_0.010_258)] bg-[oklch(0.97_0.010_80)] px-3 py-2 text-xs text-[oklch(0.24_0.055_258)] placeholder:text-[oklch(0.68_0.015_258)] focus:border-transparent focus:outline-none focus:ring-2 focus:ring-[oklch(0.72_0.115_82)]"
            />
          </label>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setStep("confirming")}
              disabled={!canReview || isPending}
              className="rounded-lg bg-[oklch(0.24_0.055_258)] px-3 py-2 text-xs font-medium text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Review
            </button>
            <button
              type="button"
              onClick={close}
              disabled={isPending}
              className="px-3 py-2 text-xs text-[oklch(0.48_0.020_258)] hover:text-[oklch(0.24_0.055_258)]"
            >
              Cancel
            </button>
          </div>
        </>
      ) : (
        selected && (
          <>
            <p className="text-xs text-[oklch(0.24_0.055_258)]">
              Activate <strong>{selected.planName}</strong> for <strong>{petName}</strong>.
              Confirm you received <strong>{peso.format(selected.amountPhp)}</strong>
              {selected.discountPhp > 0 && " (Pack Discount applied)"}, reference{" "}
              <strong>{reference.trim()}</strong>.
            </p>
            <p className="text-[11px] text-[oklch(0.48_0.020_258)]">
              This replaces {petName}&apos;s current benefits with a fresh one-year term.
            </p>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={activate}
                disabled={isPending}
                className="inline-flex items-center gap-2 rounded-lg bg-[oklch(0.24_0.055_258)] px-3 py-2 text-xs font-medium text-white hover:opacity-90 disabled:opacity-40"
              >
                {isPending && <Loader2 size={12} className="animate-spin" />}
                Activate plan
              </button>
              <button
                type="button"
                onClick={() => setStep("choosing")}
                disabled={isPending}
                className="px-3 py-2 text-xs text-[oklch(0.48_0.020_258)] hover:text-[oklch(0.24_0.055_258)]"
              >
                Back
              </button>
            </div>
          </>
        )
      )}
      {error && (
        <p role="alert" className="text-xs text-red-600">
          {error}
        </p>
      )}
    </div>
  );
}
