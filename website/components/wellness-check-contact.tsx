"use client";

import { useId } from "react";
import { cn } from "@/lib/utils";

export type ContactChannel = "mobile" | "email";

export interface ContactDetails {
  ownerName: string;
  channel: ContactChannel;
  contact: string;
  consentGiven: boolean;
}

export interface ContactErrors {
  contact: string | null;
}

interface WellnessCheckContactProps {
  displayName: string;
  details: ContactDetails;
  errors: ContactErrors;
  onChange: (patch: Partial<ContactDetails>) => void;
  onSubmit: () => void;
  onSkip: () => void;
}

const CHANNEL_LABEL: Record<ContactChannel, string> = {
  mobile: "Mobile",
  email: "Email",
};

/**
 * The offer between the last question and the score.
 *
 * This is the moment of maximum willingness: the effort is spent and the reward
 * is one tap away. It is never a gate. "Skip, show my score" is a visual peer of
 * the primary button rather than a grey whisper, because a stranger at a booth
 * with a staff member at their shoulder reads a toll gate as a bait and switch.
 *
 * The copy promises a callback and nothing else. MetroPaws cannot send email at
 * the moment and has no SMS path, so "we will text you the plan" would be a
 * promise we could not keep. The takeaway the visitor actually gets is the PDF.
 */
export function WellnessCheckContact({
  displayName,
  details,
  errors,
  onChange,
  onSubmit,
  onSkip,
}: WellnessCheckContactProps) {
  const groupId = useId();
  const contactId = `${groupId}-contact`;
  const isMobile = details.channel === "mobile";

  return (
    <form
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
      className="rounded-xl border border-(--color-ink-faint) bg-(--color-surface) p-6 md:p-8"
    >
      <p className="text-sm font-semibold uppercase tracking-widest text-(--color-gold-deep)">
        Your score is ready
      </p>
      <h2 className="mt-3 text-xl md:text-2xl font-bold text-(--color-navy) tracking-tight leading-tight text-balance">
        Want our team to walk you through {displayName}&rsquo;s plan?
      </h2>
      <p className="mt-4 text-sm text-(--color-ink-muted) leading-relaxed max-w-[58ch]">
        Leave a number or an email and someone from MetroPaws will follow up
        about the areas worth strengthening and what membership covers. Your
        score and plan appear either way, and you can print or save them.
      </p>

      <div className="mt-6">
        <label
          htmlFor={`${groupId}-owner`}
          className="block text-sm font-semibold text-(--color-navy)"
        >
          Your name{" "}
          <span className="font-normal text-(--color-ink-muted)">(optional)</span>
        </label>
        <input
          id={`${groupId}-owner`}
          type="text"
          value={details.ownerName}
          maxLength={80}
          autoComplete="name"
          onChange={(event) => onChange({ ownerName: event.target.value })}
          className={[
            "mt-2 w-full min-h-11 rounded-lg border border-(--color-ink-faint) bg-(--color-cream)",
            "px-3 py-3 text-sm text-(--color-ink) leading-normal",
            "placeholder:text-(--color-ink-faint)",
            "focus:outline-none focus:ring-2 focus:ring-(--color-gold) focus:border-transparent",
          ].join(" ")}
        />
      </div>

      <div className="mt-5">
        {/* One field, not two. A mobile keyboard in a noisy hall makes typing an
            email painful, and asking for both is two fields where one will do. */}
        <div
          role="radiogroup"
          aria-label="How we should reach you"
          className="relative inline-grid grid-cols-2 items-center rounded-full border border-(--color-ink-faint) bg-(--color-cream) p-1"
        >
          <span
            aria-hidden="true"
            className={cn(
              "pointer-events-none absolute top-1 left-1 h-[calc(100%-0.5rem)] w-[calc(50%-0.25rem)] rounded-full bg-(--color-navy)",
              "transition-transform duration-200 ease-out motion-reduce:transition-none",
              !isMobile && "translate-x-full",
            )}
          />
          {(["mobile", "email"] as const).map((channel) => {
            const active = details.channel === channel;
            return (
              <button
                key={channel}
                type="button"
                role="radio"
                aria-checked={active}
                tabIndex={active ? 0 : -1}
                onClick={() => onChange({ channel })}
                className={cn(
                  "relative z-10 min-h-11 rounded-full px-5 text-sm font-semibold",
                  "transition-colors duration-150 ease-out motion-reduce:transition-none",
                  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-(--color-gold)",
                  active ? "text-(--color-surface)" : "text-(--color-ink-muted)",
                )}
              >
                {CHANNEL_LABEL[channel]}
              </button>
            );
          })}
        </div>

        <label htmlFor={contactId} className="sr-only">
          {isMobile ? "Mobile number" : "Email address"}
        </label>
        <input
          id={contactId}
          type={isMobile ? "tel" : "email"}
          inputMode={isMobile ? "tel" : "email"}
          autoComplete={isMobile ? "tel" : "email"}
          value={details.contact}
          maxLength={isMobile ? 20 : 254}
          placeholder={isMobile ? "0917 123 4567" : "you@example.com"}
          aria-invalid={Boolean(errors.contact)}
          aria-describedby={errors.contact ? `${contactId}-error` : undefined}
          onChange={(event) => onChange({ contact: event.target.value })}
          className={[
            "mt-3 w-full min-h-11 rounded-lg border bg-(--color-cream)",
            "px-3 py-3 text-sm text-(--color-ink) leading-normal",
            "placeholder:text-(--color-ink-faint)",
            "focus:outline-none focus:ring-2 focus:ring-(--color-gold) focus:border-transparent",
            errors.contact
              ? "border-(--color-destructive)"
              : "border-(--color-ink-faint)",
          ].join(" ")}
        />
        {errors.contact ? (
          <p
            id={`${contactId}-error`}
            role="alert"
            className="mt-2 text-sm font-medium text-(--color-destructive)"
          >
            {errors.contact}
          </p>
        ) : null}
      </div>

      {/* The 16px box is under the 44px floor, so the wrapping label is the
          real target. Never pre-ticked: consent has to be freely given. */}
      <label className="mt-5 flex min-h-11 cursor-pointer items-start gap-3 py-2">
        <input
          type="checkbox"
          checked={details.consentGiven}
          onChange={(event) => onChange({ consentGiven: event.target.checked })}
          className="mt-0.5 h-4 w-4 shrink-0 cursor-pointer accent-(--color-gold)"
        />
        <span className="text-sm leading-relaxed text-(--color-ink-muted)">
          MetroPaws may contact me about this result and about membership. See
          the{" "}
          <a
            href="/privacy-policy"
            className="font-semibold text-(--color-navy) underline underline-offset-4"
          >
            Privacy Policy
          </a>
          .
        </span>
      </label>
      <p className="mt-3 text-sm leading-relaxed text-(--color-ink-muted)">
        Anything you enter here is saved alongside your result. The box above is
        your permission for us to get in touch about it.
      </p>

      <button
        type="submit"
        className={[
          "mt-6 inline-flex w-full min-h-11 items-center justify-center rounded-lg",
          "bg-(--color-gold) px-6 py-3 text-sm font-semibold text-(--color-navy)",
          "transition-all duration-150 ease-out hover:brightness-105 motion-reduce:transition-none",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-(--color-gold)",
          "focus-visible:ring-offset-2 focus-visible:ring-offset-(--color-surface)",
        ].join(" ")}
      >
        Show my score
      </button>

      <button
        type="button"
        onClick={onSkip}
        className={[
          "mt-3 inline-flex w-full min-h-11 items-center justify-center rounded-lg px-4",
          "text-sm font-semibold text-(--color-navy) underline underline-offset-4",
          "transition-colors duration-150 ease-out hover:bg-(--color-navy)/5 motion-reduce:transition-none",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-(--color-gold)",
        ].join(" ")}
      >
        Skip, show my score
      </button>
    </form>
  );
}
