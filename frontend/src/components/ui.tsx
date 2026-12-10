import type { ReactNode } from "react";
import { ApiError } from "../api/client";
import { STATUS_LABELS } from "../lib/format";

const TONE: Record<string, string> = {
  ACTIVE: "ok",
  ACTIVATED: "ok",
  DATA_REVIEW: "info",
  CLASSIFYING: "busy",
  EXTRACTING: "busy",
  IN_PROGRESS: "info",
  CLASSIFICATION_REVIEW: "warn",
  INCOMPLETE: "warn",
  DECLINED: "muted",
  UPLOADED: "muted",
  WAITING: "muted",
};

export function StatusChip({ status }: { status: string }) {
  return (
    <span className={`chip ${TONE[status] ?? "muted"}`} data-testid="status">
      {STATUS_LABELS[status] ?? status}
    </span>
  );
}

export function Notice({
  tone,
  title,
  children,
}: {
  tone: "warn" | "info" | "error" | "ok";
  title?: string;
  children?: ReactNode;
}) {
  return (
    <div className={`notice ${tone}`} role={tone === "error" ? "alert" : "status"}>
      {title ? <strong>{title}</strong> : null}
      {children ? <div>{children}</div> : null}
    </div>
  );
}

export function ErrorNotice({ error }: { error: unknown }) {
  if (!error) return null;
  const message =
    error instanceof ApiError ? (error.detail ?? error.title) : "Something went wrong. Try again.";
  return <Notice tone="error">{message}</Notice>;
}

export function Loading({ what }: { what: string }) {
  return <p className="empty">Loading {what}…</p>;
}
