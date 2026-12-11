const DATE = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

/** "2026-12-15" -> "15 Dec 2026". The as-of date is a calendar date, so it is read as UTC. */
export function formatIsoDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  if (!y || !m || !d) return iso;
  return DATE.format(new Date(Date.UTC(y, m - 1, d)));
}

/** "1250000.00" -> "1,250,000.00". String only: money is never turned into a float (Constitution II). */
export function formatMoney(value: string | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  const negative = value.startsWith("-");
  const [whole = "0", frac = ""] = (negative ? value.slice(1) : value).split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${negative ? "-" : ""}${grouped}.${frac.padEnd(2, "0").slice(0, 2)}`;
}

export function formatPercent(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  return `${value}%`;
}

export function formatConfidence(value: number | null | undefined): string {
  return value === null || value === undefined ? "—" : value.toFixed(2);
}

export function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return `${formatIsoDate(iso)} ${d.toISOString().slice(11, 16)} UTC`;
}

export const ROLE_LABELS: Record<string, string> = {
  ops_analyst: "Operations analyst",
  rm: "Relationship manager",
  collections: "Collections",
  credit_officer: "Credit officer",
  auditor: "Auditor",
};

export const DOC_LABELS: Record<string, string> = {
  NOTICE_OF_DEFAULT: "Notice of default",
  PROMISSORY_NOTE: "Promissory note",
  LOAN_AGREEMENT: "Loan agreement",
  LOAN_APPLICATION: "Loan application",
  GUARANTY: "Guaranty",
  SECURITY_AGREEMENT: "Security agreement",
  INSURANCE_CERTIFICATE: "Certificate of insurance",
  CLOSING_STATEMENT: "Closing statement",
  OTHER: "Other",
};

export const STATUS_LABELS: Record<string, string> = {
  UPLOADED: "Uploaded",
  CLASSIFYING: "Classifying",
  CLASSIFICATION_REVIEW: "Type review",
  INCOMPLETE: "Incomplete",
  EXTRACTING: "Extracting",
  DATA_REVIEW: "Data review",
  ACTIVE: "Active",
  DECLINED: "Declined",
  WAITING: "Waiting",
  IN_PROGRESS: "In progress",
  ACTIVATED: "Activated",
};

export const CONTACT_LABELS: Record<string, string> = {
  BORROWER_PRIMARY: "Borrower, primary",
  BORROWER_SECONDARY: "Borrower, secondary",
  SIGNER: "Signer",
  NOTICE_BORROWER: "Borrower notices",
  NOTICE_LENDER: "Lender notices",
  GUARANTOR: "Guarantor",
  INSURANCE_AGENT: "Insurance agent",
  BANK_RM: "Relationship manager",
};

export const STAGE_LABELS: Record<string, string> = {
  PAID_OFF: "Paid off",
  IN_DEFAULT: "In default",
  DEFAULT_PENDING_APPROVAL: "Default pending approval",
  DEFAULT_REVIEW: "Default review",
  DELINQUENT: "Delinquent",
  EARLY_DELINQUENCY: "Early delinquency",
  MATURING: "Maturing",
  ONBOARDING: "Onboarding",
  PERFORMING: "Performing",
};

/** Journey stages in BR-301 order, most severe first. */
export const STAGE_ORDER = [
  "PAID_OFF",
  "IN_DEFAULT",
  "DEFAULT_PENDING_APPROVAL",
  "DEFAULT_REVIEW",
  "DELINQUENT",
  "EARLY_DELINQUENCY",
  "MATURING",
  "ONBOARDING",
  "PERFORMING",
] as const;

export const INSTALLMENT_LABELS: Record<string, string> = {
  PAID: "Paid",
  PAID_LATE: "Paid late",
  PAST_DUE: "Past due",
  PARTIALLY_PAID: "Partly paid",
  DUE_TODAY: "Due today",
  UPCOMING: "Upcoming",
};

export const TXN_LABELS: Record<string, string> = {
  INSTALLMENT_PAYMENT: "Installment payment",
  LATE_CHARGE_PAYMENT: "Late charge payment",
};

export const SEVERITY_LABELS: Record<string, string> = {
  CRITICAL: "Critical",
  HIGH: "High",
  WARNING: "Warning",
  INFO: "Info",
};

export const ALERT_STATUS_LABELS: Record<string, string> = {
  OPEN: "Open",
  SNOOZED: "Snoozed",
  ACTIONED: "Actioned",
  DISMISSED: "Dismissed",
  SUPERSEDED: "Superseded",
  RESOLVED: "Resolved",
};

export const OUTCOME_LABELS: Record<string, string> = {
  REACHED: "Reached",
  LEFT_VOICEMAIL: "Left voicemail",
  NO_ANSWER: "No answer",
  PROMISE_TO_PAY: "Promise to pay",
  DISPUTE: "Dispute",
};

export const DEFAULT_STATUS_LABELS: Record<string, string> = {
  PENDING_APPROVAL: "Pending approval",
  APPROVED: "Approved",
  REJECTED: "Rejected",
  WITHDRAWN: "Withdrawn",
};

/** Must match NOTICE_METHODS in the default service. */
export const NOTICE_METHODS = [
  "Certified mail",
  "Courier",
  "Hand delivery",
  "Email and certified mail",
] as const;
