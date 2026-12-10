import type { ReactNode } from "react";
import { ApiError } from "../api/client";
import {
  ALERT_STATUS_LABELS,
  DEFAULT_STATUS_LABELS,
  INSTALLMENT_LABELS,
  SEVERITY_LABELS,
  STAGE_LABELS,
  STATUS_LABELS,
  formatIsoDate as formatAsOf,
} from "../lib/format";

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

const STAGE_TONE: Record<string, string> = {
  PAID_OFF: "muted",
  IN_DEFAULT: "danger",
  DEFAULT_PENDING_APPROVAL: "danger",
  DEFAULT_REVIEW: "danger",
  DELINQUENT: "warn",
  EARLY_DELINQUENCY: "warn",
  MATURING: "info",
  ONBOARDING: "info",
  PERFORMING: "ok",
};

/** Journey stage (BR-301). The label always carries the meaning; tone only supports it. */
export function StageChip({ stage }: { stage: string }) {
  return (
    <span className={`chip ${STAGE_TONE[stage] ?? "muted"}`} data-testid="stage">
      {STAGE_LABELS[stage] ?? stage}
    </span>
  );
}

const INSTALLMENT_TONE: Record<string, string> = {
  PAID: "ok",
  PAID_LATE: "warn",
  PAST_DUE: "danger",
  PARTIALLY_PAID: "danger",
  DUE_TODAY: "info",
  UPCOMING: "muted",
};

export function InstallmentChip({ status }: { status: string }) {
  return (
    <span className={`chip ${INSTALLMENT_TONE[status] ?? "muted"}`}>
      {INSTALLMENT_LABELS[status] ?? status}
    </span>
  );
}

/** "Figures as of 15 Dec 2026" (FR-212). */
export function AsOfNote({ asOf, children }: { asOf: string; children?: ReactNode }) {
  return (
    <p className="asof-note">
      Figures as of <strong>{formatAsOf(asOf)}</strong>
      {children}
    </p>
  );
}

const SEVERITY_TONE: Record<string, string> = {
  CRITICAL: "danger",
  HIGH: "danger",
  WARNING: "warn",
  INFO: "info",
};

/** Severity always shows its word; colour only supports it. */
export function SeverityChip({ severity }: { severity: string }) {
  return (
    <span className={`chip ${SEVERITY_TONE[severity] ?? "muted"}`} data-testid="severity">
      {SEVERITY_LABELS[severity] ?? severity}
    </span>
  );
}

const ALERT_TONE: Record<string, string> = {
  OPEN: "info",
  SNOOZED: "muted",
  ACTIONED: "ok",
  DISMISSED: "muted",
  SUPERSEDED: "muted",
  RESOLVED: "ok",
};

export function AlertStatusChip({ status }: { status: string }) {
  return (
    <span className={`chip ${ALERT_TONE[status] ?? "muted"}`} data-testid="alert-status">
      {ALERT_STATUS_LABELS[status] ?? status}
    </span>
  );
}

const DEFAULT_TONE: Record<string, string> = {
  PENDING_APPROVAL: "warn",
  APPROVED: "danger",
  REJECTED: "muted",
  WITHDRAWN: "muted",
};

export function DefaultStatusChip({ status }: { status: string }) {
  return (
    <span className={`chip ${DEFAULT_TONE[status] ?? "muted"}`} data-testid="default-status">
      {DEFAULT_STATUS_LABELS[status] ?? status}
    </span>
  );
}
