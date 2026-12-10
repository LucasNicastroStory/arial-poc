// Typed client for the ARIAL API. Types are generated from docs/openapi.json (pnpm gen:api).
import type { components } from "./schema";

type S = components["schemas"];
export type Health = S["Health"];
export type User = S["UserOut"];
export type Me = S["MeOut"];
export type QueuePackage = S["QueuePackageOut"];
export type Intake = S["IntakeOut"];
export type IntakeDocument = S["DocumentOut"];
export type Field = S["FieldOut"];
export type Flag = S["FlagOut"];
export type Highlight = S["HighlightOut"];
export type Loan360 = S["Loan360Out"];
export type Portfolio = S["PortfolioOut"];
export type PortfolioRow = S["PortfolioRowOut"];
export type Stage = PortfolioRow["stage"];
export type Panel = S["PanelOut"];
export type Term = S["TermOut"];
export type Source = S["SourceOut"];
export type Schedule = S["ScheduleOut"];
export type ScheduleRow = S["ScheduleRowOut"];
export type Payments = S["PaymentsOut"];
export type Payoff = S["PayoffOut"];
export type Brief = S["BriefOut"];
export type Contact = S["ContactOut"];
export type ContactIn = S["ContactIn"];
export type ContactPatch = S["ContactPatch"];
export type Alert = S["AlertOut"];
export type Outreach = S["OutreachOut"];
export type OutreachPatch = S["OutreachPatch"];
export type CallIn = S["CallIn"];
export type Communication = S["CommunicationOut"];
export type Timeline = S["TimelineOut"];
export type AuditEvent = S["AuditEventOut"];
export type Resolution = S["ResolutionIn"];
export type DocType = S["DocTypeIn"]["doc_type"];
export type DefaultPreview = S["DefaultPreviewOut"];
export type DefaultCase = S["DefaultCaseOut"];
export type DefaultCaseSummary = S["DefaultCaseSummary"];
export type Evidence = S["EvidenceOut"];
export type DefaultNotice = S["NoticeOut"];
export type Role = User["role"];
export type UpDown = "up" | "down";

const BASE = "/api/v1";
let actingUser: string | null = null;

/** The demo user every request runs as (X-User-Id, FR-905). */
export function setActingUser(id: string | null): void {
  actingUser = id;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly title: string,
    readonly detail: string | undefined,
  ) {
    super(detail ?? title);
    this.name = "ApiError";
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (actingUser) headers["X-User-Id"] = actingUser;
  let payload: BodyInit | undefined;
  if (body instanceof FormData) {
    payload = body;
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  if (method !== "GET") headers["Idempotency-Key"] = crypto.randomUUID();
  const res = await fetch(`${BASE}${path}`, { method, headers, body: payload });
  const text = await res.text();
  const data: unknown = text ? JSON.parse(text) : null;
  if (!res.ok) {
    const problem = (data ?? {}) as { title?: string; detail?: string };
    throw new ApiError(
      res.status,
      problem.title ?? `Request failed (${res.status})`,
      problem.detail,
    );
  }
  return data as T;
}

const get = <T>(path: string) => request<T>("GET", path);
const post = <T>(path: string, body?: unknown) => request<T>("POST", path, body);

export const api = {
  health: () => get<Health>("/health"),
  users: () => get<User[]>("/users"),
  me: () => get<Me>("/me"),
  asOf: () => get<{ as_of: string }>("/system/as-of"),
  setAsOf: (asOf: string) => request<{ as_of: string }>("PUT", "/system/as-of", { as_of: asOf }),

  queue: () => get<QueuePackage[]>("/intake-queue"),
  startFromQueue: (key: string) => post<Intake>(`/intake-queue/${key}/start`),
  createIntake: () => post<Intake>("/intakes"),
  intake: (id: string) => get<Intake>(`/intakes/${id}`),
  upload: (id: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return post<IntakeDocument>(`/intakes/${id}/documents`, form);
  },
  submit: (id: string) => post<Intake>(`/intakes/${id}/submit`),
  retry: (id: string) => post<Intake>(`/intakes/${id}/retry`),
  addLateFiles: (id: string) => post<Intake>(`/intakes/${id}/late-files`),
  confirmType: (id: string, docId: string, docType: DocType) =>
    request<Intake>("PATCH", `/intakes/${id}/documents/${docId}`, { doc_type: docType }),
  fields: (id: string) => get<Field[]>(`/intakes/${id}/fields`),
  resolve: (id: string, flagId: string, body: Resolution) =>
    post<Field[]>(`/intakes/${id}/flags/${flagId}/resolve`, body),
  activate: (id: string) => post<Loan360>(`/intakes/${id}/activate`),
  decline: (id: string, reason: string) => post<Intake>(`/intakes/${id}/decline`, { reason }),

  portfolio: () => get<Portfolio>("/loans"),
  loan: (id: string) => get<Loan360>(`/loans/${id}`),
  schedule: (id: string) => get<Schedule>(`/loans/${id}/schedule`),
  payments: (id: string) => get<Payments>(`/loans/${id}/payments`),
  payoff: (id: string) => get<Payoff>(`/loans/${id}/payoff`),
  brief: (id: string) => get<Brief>(`/loans/${id}/brief`),
  contacts: (id: string) => get<Contact[]>(`/loans/${id}/contacts`),
  addContact: (id: string, body: ContactIn) => post<Contact>(`/loans/${id}/contacts`, body),
  editContact: (id: string, contactId: string, body: ContactPatch) =>
    request<Contact>("PATCH", `/loans/${id}/contacts/${contactId}`, body),

  workQueue: () => get<Alert[]>("/alerts"),
  loanAlerts: (id: string) => get<Alert[]>(`/loans/${id}/alerts`),
  evaluate: () => post<{ as_of: string; loans: number }>("/alerts/evaluate"),
  snooze: (alertId: string, until: string, reason: string) =>
    post<Alert>(`/alerts/${alertId}/snooze`, { until, reason }),
  dismiss: (alertId: string, reason: string) =>
    post<Alert>(`/alerts/${alertId}/dismiss`, { reason }),
  draft: (loanId: string, contactId: string, alertId: string | null) =>
    post<Outreach>(`/loans/${loanId}/outreach/drafts`, {
      contact_id: contactId,
      alert_id: alertId,
    }),
  editOutreach: (id: string, body: OutreachPatch) =>
    request<Outreach>("PATCH", `/outreach/${id}`, body),
  send: (id: string) => post<Outreach>(`/outreach/${id}/send`),
  logCall: (loanId: string, body: CallIn) => post<Communication>(`/loans/${loanId}/calls`, body),
  communications: (id: string) => get<Communication[]>(`/loans/${id}/communications`),
  timeline: (id: string) => get<Timeline>(`/loans/${id}/timeline`),
  audit: (id: string) => get<AuditEvent[]>(`/loans/${id}/audit`),

  defaultPreview: (loanId: string) => get<DefaultPreview>(`/loans/${loanId}/default-cases/preview`),
  initiateDefault: (loanId: string, reason: string) =>
    post<DefaultCase>(`/loans/${loanId}/default-cases`, { reason }),
  defaultCases: (status?: string) =>
    get<DefaultCaseSummary[]>(`/default-cases${status ? `?status=${status}` : ""}`),
  defaultCase: (id: string) => get<DefaultCase>(`/default-cases/${id}`),
  withdrawDefault: (id: string, reason: string) =>
    post<DefaultCase>(`/default-cases/${id}/withdraw`, { reason }),
  decideDefault: (id: string, decision: "APPROVE" | "REJECT", reason: string) =>
    post<DefaultCase>(`/default-cases/${id}/decision`, { decision, reason }),
  noticeSent: (id: string, method: string, sentOn: string) =>
    post<DefaultCase>(`/default-cases/${id}/notice-sent`, { method, sent_on: sentOn }),
};

/** Page image URL; the image request carries the acting user through a query-less fetch. */
export async function pageImage(documentId: string, page: number): Promise<string> {
  const headers: Record<string, string> = {};
  if (actingUser) headers["X-User-Id"] = actingUser;
  const res = await fetch(`${BASE}/documents/${documentId}/pages/${page}`, { headers });
  if (!res.ok) throw new ApiError(res.status, "Page image unavailable", undefined);
  return URL.createObjectURL(await res.blob());
}

export async function downloadFile(path: string, filename: string): Promise<void> {
  const headers: Record<string, string> = {};
  if (actingUser) headers["X-User-Id"] = actingUser;
  const res = await fetch(`${BASE}${path}`, { headers });
  if (!res.ok) throw new ApiError(res.status, "Download failed", undefined);
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
