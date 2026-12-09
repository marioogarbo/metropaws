"use client";

import { useRef, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { ArrowDown, ArrowUp, ImageUp, Loader2, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { Section, Toggle } from "@/components/admin/settings-panel";
import type { PaymentQrMethod } from "@/app/admin/(protected)/settings/actions";

const QR_ENDPOINT = "/api/admin/payment-qr-methods";
const ACCEPTED_IMAGE_TYPES = "image/png,image/jpeg,image/webp";

const INK = "text-[oklch(0.24_0.055_258)]";
const MUTED = "text-[oklch(0.48_0.020_258)]";
const BORDER = "border-[oklch(0.91_0.008_258)]";
const FOCUS_RING =
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[oklch(0.72_0.115_82)] focus-visible:ring-offset-1";
const PRIMARY_BUTTON = cn(
  "rounded-lg px-3 py-1.5 text-sm font-semibold transition-colors duration-150",
  "bg-[oklch(0.24_0.055_258)] text-[oklch(0.97_0.010_80)]",
  "hover:bg-[oklch(0.32_0.050_258)] active:bg-[oklch(0.20_0.045_258)]",
  "disabled:opacity-40 disabled:cursor-not-allowed",
  FOCUS_RING,
);
const ICON_BUTTON = cn(
  "inline-flex h-9 w-9 items-center justify-center rounded-lg",
  MUTED,
  "hover:bg-[oklch(0.95_0.008_258)] hover:text-[oklch(0.24_0.055_258)]",
  "disabled:opacity-30 disabled:cursor-not-allowed",
  FOCUS_RING,
);
const TEXT_INPUT = cn(
  "w-full rounded-lg border bg-[oklch(0.97_0.010_80)] px-3 py-2 text-sm",
  INK,
  BORDER,
  "focus:outline-none focus:ring-2 focus:ring-[oklch(0.72_0.115_82)] focus:border-[oklch(0.72_0.115_82)]",
);

interface PayByQrPanelProps {
  initialMethods: PaymentQrMethod[];
  paymentsEnabled: boolean;
}

/** Sends a request through the same-origin proxy; throws the backend's detail on failure. */
async function sendToBackend<T>(path: string, init: RequestInit): Promise<T> {
  const res = await fetch(`${QR_ENDPOINT}${path}`, init);
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = (body as { detail?: unknown }).detail;
    throw new Error(typeof detail === "string" ? detail : "Couldn't save the change.");
  }
  return body as T;
}

function formWith(entries: Record<string, string | Blob>): FormData {
  const form = new FormData();
  for (const [key, value] of Object.entries(entries)) form.append(key, value);
  return form;
}

function moved<T>(items: T[], from: number, to: number): T[] {
  const next = [...items];
  const [item] = next.splice(from, 1);
  next.splice(to, 0, item);
  return next;
}

export function PayByQrPanel({ initialMethods, paymentsEnabled }: PayByQrPanelProps) {
  const router = useRouter();
  const [methods, setMethods] = useState(initialMethods);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  function run(busyKey: string, change: () => Promise<void>, success: string) {
    setBusyId(busyKey);
    startTransition(async () => {
      try {
        await change();
        toast.success(success);
        router.refresh();
      } catch (error) {
        toast.error(error instanceof Error ? error.message : "Couldn't save the change.");
      } finally {
        setBusyId(null);
      }
    });
  }

  function replaceInList(updated: PaymentQrMethod) {
    setMethods((current) => current.map((m) => (m.id === updated.id ? updated : m)));
  }

  function setActive(method: PaymentQrMethod, isActive: boolean) {
    run(
      method.id,
      async () => {
        const updated = await sendToBackend<PaymentQrMethod>(`/${method.id}`, {
          method: "PUT",
          body: formWith({ is_active: String(isActive) }),
        });
        replaceInList(updated);
      },
      isActive ? `${method.label} is showing in the app.` : `${method.label} is hidden from the app.`,
    );
  }

  function replaceImage(method: PaymentQrMethod, image: File) {
    run(
      method.id,
      async () => {
        const updated = await sendToBackend<PaymentQrMethod>(`/${method.id}`, {
          method: "PUT",
          body: formWith({ image }),
        });
        replaceInList(updated);
      },
      `${method.label} QR code replaced.`,
    );
  }

  function move(index: number, offset: number) {
    const reordered = moved(methods, index, index + offset);
    const previous = methods;
    setMethods(reordered);
    run(
      reordered[index + offset].id,
      async () => {
        try {
          await sendToBackend("/order", {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ids: reordered.map((m) => m.id) }),
          });
        } catch (error) {
          setMethods(previous);
          throw error;
        }
      },
      "Order saved.",
    );
  }

  function remove(method: PaymentQrMethod) {
    if (!window.confirm(`Delete the ${method.label} QR code? Members will stop seeing it.`)) return;
    run(
      method.id,
      async () => {
        await sendToBackend(`/${method.id}`, { method: "DELETE" });
        setMethods((current) => current.filter((m) => m.id !== method.id));
      },
      `${method.label} QR code deleted.`,
    );
  }

  function add(entries: { label: string; accountName: string; image: File }) {
    return new Promise<boolean>((resolve) => {
      setBusyId("new");
      startTransition(async () => {
        try {
          const created = await sendToBackend<PaymentQrMethod>("", {
            method: "POST",
            body: formWith({
              label: entries.label,
              account_name: entries.accountName,
              image: entries.image,
            }),
          });
          setMethods((current) => [...current, created]);
          toast.success(`${created.label} QR code added.`);
          router.refresh();
          resolve(true);
        } catch (error) {
          toast.error(error instanceof Error ? error.message : "Couldn't upload the QR code.");
          resolve(false);
        } finally {
          setBusyId(null);
        }
      });
    });
  }

  return (
    <Section title="Pay by QR">
      <div className={cn("px-6 py-5 border-b", BORDER)}>
        <p className={cn("text-sm leading-relaxed", MUTED)}>
          While online payment is off, the app shows these QR codes with the exact amount to pay.
          The member sends their proof of payment to MetroPaws, and you activate the plan from the
          member&apos;s page once the money is in the account.
        </p>
        {paymentsEnabled && (
          <p className={cn("text-sm leading-relaxed mt-2 font-medium", INK)}>
            Online payment is ON, so members don&apos;t see these right now.
          </p>
        )}
      </div>

      {methods.length === 0 ? (
        <p className={cn("px-6 py-5 text-sm border-b", MUTED, BORDER)}>
          No QR codes yet. Until you add one, members are told to contact MetroPaws to pay.
        </p>
      ) : (
        <ol>
          {methods.map((method, index) => (
            <QrMethodRow
              key={method.id}
              method={method}
              busy={busyId === method.id}
              disabled={isPending}
              canMoveUp={index > 0}
              canMoveDown={index < methods.length - 1}
              onMove={(offset) => move(index, offset)}
              onToggle={(isActive) => setActive(method, isActive)}
              onReplace={(image) => replaceImage(method, image)}
              onDelete={() => remove(method)}
            />
          ))}
        </ol>
      )}

      <AddQrForm busy={busyId === "new"} disabled={isPending} onAdd={add} />
    </Section>
  );
}

interface QrMethodRowProps {
  method: PaymentQrMethod;
  busy: boolean;
  disabled: boolean;
  canMoveUp: boolean;
  canMoveDown: boolean;
  onMove: (offset: number) => void;
  onToggle: (isActive: boolean) => void;
  onReplace: (image: File) => void;
  onDelete: () => void;
}

function QrMethodRow(props: QrMethodRowProps) {
  const { method, busy, disabled } = props;
  const fileInput = useRef<HTMLInputElement>(null);

  return (
    <li className={cn("flex flex-wrap items-center gap-4 px-6 py-4 border-b", BORDER)}>
      <a
        href={method.image_url}
        target="_blank"
        rel="noreferrer"
        className={cn("shrink-0 rounded-lg border bg-white p-1", BORDER, FOCUS_RING)}
        aria-label={`Open the ${method.label} QR code full size`}
      >
        {/* A plain img: the image host (Supabase) is not configured for next/image. */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={method.image_url}
          alt={`${method.label} QR code`}
          className={cn("h-16 w-16 object-contain", !method.is_active && "opacity-40")}
        />
      </a>

      <div className="min-w-0 flex-1">
        <p className={cn("text-sm font-semibold", INK)}>{method.label}</p>
        <p className={cn("text-sm truncate", MUTED)}>{method.account_name}</p>
        {!method.is_active && <p className={cn("text-sm", MUTED)}>Hidden from the app</p>}
      </div>

      <div className="flex items-center gap-1">
        <div className="w-5 flex items-center justify-center">
          {busy && <Loader2 size={12} className={cn("animate-spin", MUTED)} />}
        </div>
        <button
          type="button"
          className={ICON_BUTTON}
          onClick={() => props.onMove(-1)}
          disabled={disabled || !props.canMoveUp}
          aria-label={`Move ${method.label} up`}
        >
          <ArrowUp size={15} />
        </button>
        <button
          type="button"
          className={ICON_BUTTON}
          onClick={() => props.onMove(1)}
          disabled={disabled || !props.canMoveDown}
          aria-label={`Move ${method.label} down`}
        >
          <ArrowDown size={15} />
        </button>
        <button
          type="button"
          className={ICON_BUTTON}
          onClick={() => fileInput.current?.click()}
          disabled={disabled}
          aria-label={`Replace the ${method.label} QR image`}
          title="Replace image"
        >
          <ImageUp size={15} />
        </button>
        <input
          ref={fileInput}
          type="file"
          accept={ACCEPTED_IMAGE_TYPES}
          className="hidden"
          onChange={(event) => {
            const image = event.target.files?.[0];
            if (image) props.onReplace(image);
            event.target.value = "";
          }}
        />
        <button
          type="button"
          className={ICON_BUTTON}
          onClick={props.onDelete}
          disabled={disabled}
          aria-label={`Delete the ${method.label} QR code`}
          title="Delete"
        >
          <Trash2 size={15} />
        </button>
        <div className="ml-2">
          <Toggle
            checked={method.is_active}
            onChange={props.onToggle}
            disabled={disabled}
            label={`Show ${method.label} in the app`}
          />
        </div>
      </div>
    </li>
  );
}

interface AddQrFormProps {
  busy: boolean;
  disabled: boolean;
  onAdd: (entries: { label: string; accountName: string; image: File }) => Promise<boolean>;
}

function AddQrForm({ busy, disabled, onAdd }: AddQrFormProps) {
  const formRef = useRef<HTMLFormElement>(null);
  const [label, setLabel] = useState("");
  const [accountName, setAccountName] = useState("");
  const [image, setImage] = useState<File | null>(null);

  const ready = label.trim() !== "" && accountName.trim() !== "" && image !== null;

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!ready) return;
    const added = await onAdd({ label: label.trim(), accountName: accountName.trim(), image });
    if (!added) return;
    setLabel("");
    setAccountName("");
    setImage(null);
    formRef.current?.reset();
  }

  return (
    <form ref={formRef} onSubmit={submit} className="px-6 py-5 flex flex-col gap-3">
      <p className={cn("text-sm font-semibold", INK)}>Add a QR code</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="flex flex-col gap-1.5">
          <span className={cn("text-sm", MUTED)}>Name shown to members</span>
          <input
            className={TEXT_INPUT}
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            placeholder="e.g. GCash"
            disabled={disabled}
          />
        </label>
        <label className="flex flex-col gap-1.5">
          <span className={cn("text-sm", MUTED)}>Account name</span>
          <input
            className={TEXT_INPUT}
            value={accountName}
            onChange={(e) => setAccountName(e.target.value)}
            placeholder="As it appears when the member scans"
            disabled={disabled}
          />
        </label>
      </div>
      <label className="flex flex-col gap-1.5">
        <span className={cn("text-sm", MUTED)}>QR image (PNG, JPG or WebP)</span>
        <input
          type="file"
          accept={ACCEPTED_IMAGE_TYPES}
          onChange={(e) => setImage(e.target.files?.[0] ?? null)}
          disabled={disabled}
          className={cn("text-sm", INK, "file:mr-3 file:rounded-lg file:border-0 file:px-3 file:py-1.5 file:text-sm file:font-semibold file:bg-[oklch(0.95_0.008_258)]")}
        />
      </label>
      <div>
        <button type="submit" className={cn(PRIMARY_BUTTON, "min-w-24")} disabled={disabled || !ready}>
          {busy ? <Loader2 size={12} className="animate-spin mx-auto" /> : "Upload"}
        </button>
      </div>
    </form>
  );
}
