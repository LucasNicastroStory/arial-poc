import { useRef, useState, type ChangeEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type DocType, type Intake } from "../../api/client";
import { useActingUser } from "../../app/ActingUser";
import { ErrorNotice, Loading, Notice, StatusChip } from "../../components/ui";
import { DOC_LABELS, formatConfidence } from "../../lib/format";
import { DeclineForm } from "./DeclineForm";

const EDITABLE = ["UPLOADED", "INCOMPLETE"];
const DOC_TYPES = Object.keys(DOC_LABELS).filter((t) => t !== "NOTICE_OF_DEFAULT") as DocType[];

export function IntakePage() {
  const { id = "" } = useParams();
  const { can } = useActingUser();
  const writer = can("INTAKE_WRITE");
  const queryClient = useQueryClient();
  const intake = useQuery({
    queryKey: ["intake", id],
    queryFn: () => api.intake(id),
    refetchInterval: (q) => (q.state.data?.processing ? 1000 : false),
  });
  const refresh = (data?: Intake) => {
    if (data) queryClient.setQueryData(["intake", id], data);
    void queryClient.invalidateQueries({ queryKey: ["intake", id] });
    void queryClient.invalidateQueries({ queryKey: ["queue"] });
  };
  const submit = useMutation({ mutationFn: () => api.submit(id), onSuccess: refresh });
  const retry = useMutation({ mutationFn: () => api.retry(id), onSuccess: refresh });
  const late = useMutation({ mutationFn: () => api.addLateFiles(id), onSuccess: refresh });
  const confirmType = useMutation({
    mutationFn: ({ docId, docType }: { docId: string; docType: DocType }) =>
      api.confirmType(id, docId, docType),
    onSuccess: refresh,
  });
  const [uploadErrors, setUploadErrors] = useState<string[]>([]);
  const [uploading, setUploading] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  if (intake.isPending) return <Loading what="the intake" />;
  if (intake.isError) return <ErrorNotice error={intake.error} />;
  const it = intake.data;
  const pending = it.documents.filter((d) => d.state === "PENDING").length;
  const failed = it.documents.filter((d) => d.state === "FAILED").length;
  const editable = EDITABLE.includes(it.status);

  const onFiles = async (e: ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files ?? []);
    e.target.value = "";
    setUploading(true);
    const errors: string[] = [];
    for (const file of files) {
      try {
        await api.upload(id, file); // one file per request (25 MB limit, FR-101)
      } catch (err) {
        errors.push(err instanceof Error ? err.message : `${file.name}: upload failed`);
      }
    }
    setUploadErrors(errors);
    setUploading(false);
    refresh();
  };

  return (
    <>
      <div className="page-head">
        <div>
          <p className="crumbs">
            <Link to="/intake">Intake queue</Link>
          </p>
          <h1 className="page-title">{it.borrower ?? "New intake"}</h1>
          <p className="lede">
            {it.loan_number ? <span className="mono">Loan {it.loan_number}</span> : null}{" "}
            <StatusChip status={it.status} />
          </p>
        </div>
        <div className="actions">
          {it.status === "DATA_REVIEW" ? (
            <Link className="button" to={`/intakes/${id}/review`}>
              Open data review
            </Link>
          ) : null}
          {it.status === "ACTIVE" && it.loan_id ? (
            <Link className="button" to={`/loans/${it.loan_id}`}>
              View loan
            </Link>
          ) : null}
        </div>
      </div>

      <ErrorNotice error={submit.error ?? retry.error ?? late.error ?? confirmType.error} />
      {uploadErrors.length ? (
        <Notice tone="error" title="Some files were not added">
          <ul>
            {uploadErrors.map((e) => (
              <li key={e}>{e}</li>
            ))}
          </ul>
        </Notice>
      ) : null}

      {it.processing ? (
        <Notice
          tone="info"
          title={it.status === "CLASSIFYING" ? "Classifying documents" : "Extracting fields"}
        >
          Each document updates as it finishes.
        </Notice>
      ) : null}

      {it.status === "INCOMPLETE" && (it.completeness.missing ?? []).length ? (
        <Notice tone="warn" title="Package incomplete">
          <ul>
            {(it.completeness.missing ?? []).map((m) => (
              <li key={m.reason}>{m.reason}</li>
            ))}
          </ul>
        </Notice>
      ) : null}

      {it.late_files_available.length && writer ? (
        <div className="panel late">
          <div>
            <h2>Late-arriving files</h2>
            <p className="sub">
              {it.late_files_available
                .map((f) => `${f.filename} (${DOC_LABELS[f.doc_hint] ?? f.doc_hint})`)
                .join(", ")}
            </p>
          </div>
          <button
            type="button"
            onClick={() => late.mutate()}
            disabled={late.isPending || !editable}
          >
            Add to intake
          </button>
        </div>
      ) : null}

      {it.status === "DECLINED" ? (
        <Notice tone="info" title="Intake declined">
          {it.decline_reason}
        </Notice>
      ) : null}

      <section className="panel flush" aria-labelledby="docs-title">
        <div className="panel-head padded">
          <h2 id="docs-title">Documents ({it.documents.length})</h2>
          {writer && editable ? (
            <div className="actions">
              <input
                ref={fileInput}
                type="file"
                accept="application/pdf,.pdf"
                multiple
                className="sr-only"
                id="pdf-upload"
                onChange={(e) => void onFiles(e)}
              />
              <label htmlFor="pdf-upload" className="button secondary">
                {uploading ? "Uploading…" : "Add PDFs"}
              </label>
              <button
                type="button"
                onClick={() => submit.mutate()}
                disabled={!pending || submit.isPending}
              >
                {it.status === "INCOMPLETE" ? "Resubmit" : "Submit"}
              </button>
            </div>
          ) : null}
        </div>
        {it.documents.length ? (
          <table>
            <thead>
              <tr>
                <th scope="col">File</th>
                <th scope="col">Type</th>
                <th scope="col" className="num">
                  Confidence
                </th>
                <th scope="col">Progress</th>
              </tr>
            </thead>
            <tbody>
              {it.documents.map((d) => {
                const docFlag = it.document_flags.find(
                  (f) => f.document_id === d.id && f.status === "OPEN",
                );
                return (
                  <tr key={d.id} data-testid={`doc-${d.filename}`}>
                    <td>
                      <div className="strong">{d.filename}</div>
                      <div className="sub">
                        {d.page_count} {d.page_count === 1 ? "page" : "pages"}
                        {d.late_arrival ? " · arrived late" : ""}
                      </div>
                    </td>
                    <td>
                      {docFlag && writer ? (
                        <TypePicker
                          message={docFlag.message}
                          current={(d.doc_type ?? "OTHER") as DocType}
                          onConfirm={(docType) => confirmType.mutate({ docId: d.id, docType })}
                        />
                      ) : d.doc_type ? (
                        (DOC_LABELS[d.doc_type] ?? d.doc_type)
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="num">{formatConfidence(d.doc_type_confidence)}</td>
                    <td>
                      <DocState state={d.state} reason={d.failure_reason} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        ) : (
          <p className="empty padded">No files yet. Add the package's PDFs, then submit.</p>
        )}
      </section>

      {writer && failed ? (
        <div className="actions end">
          <button
            type="button"
            className="secondary"
            onClick={() => retry.mutate()}
            disabled={retry.isPending}
          >
            Retry failed steps
          </button>
        </div>
      ) : null}

      {writer && !["ACTIVE", "DECLINED", "CLASSIFYING", "EXTRACTING"].includes(it.status) ? (
        <DeclineForm intakeId={id} onDone={refresh} />
      ) : null}
    </>
  );
}

const STATE_TEXT: Record<string, string> = {
  PENDING: "Waiting",
  CLASSIFIED: "Classified",
  EXTRACTED: "Extracted",
  SKIPPED: "Not extracted (other)",
  FAILED: "Failed",
};

function DocState({ state, reason }: { state: string; reason: string | null }) {
  return (
    <div className={`docstate ${state.toLowerCase()}`}>
      <span>{STATE_TEXT[state] ?? state}</span>
      {reason ? <div className="sub">{reason}</div> : null}
    </div>
  );
}

function TypePicker({
  message,
  current,
  onConfirm,
}: {
  message: string;
  current: DocType;
  onConfirm: (t: DocType) => void;
}) {
  const [value, setValue] = useState<DocType>(current);
  return (
    <div className="typepicker">
      <div className="sub warn-text">{message}</div>
      <label>
        <span className="sr-only">Document type</span>
        <select value={value} onChange={(e) => setValue(e.target.value as DocType)}>
          {DOC_TYPES.map((t) => (
            <option key={t} value={t}>
              {DOC_LABELS[t]}
            </option>
          ))}
        </select>
      </label>
      <button type="button" className="small" onClick={() => onConfirm(value)}>
        Confirm type
      </button>
    </div>
  );
}
