import { useState, type FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";
import { api, type Field, type Flag } from "../../api/client";
import { ErrorNotice } from "../../components/ui";

type Mode = "idle" | "correct" | "accept";

/** Confirm, correct, or accept with a reason (FR-108). Unsupported terms can only be corrected. */
export function ResolveForm({
  intakeId,
  field,
  flag,
  onResolved,
}: {
  intakeId: string;
  field: Field;
  flag: Flag;
  onResolved: (fields: Field[]) => void;
}) {
  const [mode, setMode] = useState<Mode>("idle");
  const [value, setValue] = useState(field.value);
  const [reason, setReason] = useState("");
  const resolve = useMutation({
    mutationFn: (body: Parameters<typeof api.resolve>[2]) => api.resolve(intakeId, flag.id, body),
    onSuccess: (fields) => {
      setMode("idle");
      onResolved(fields);
    },
  });
  const allowed = flag.allowed_resolutions;
  const label = field.label.toLowerCase();

  const submitCorrect = (e: FormEvent) => {
    e.preventDefault();
    resolve.mutate({ action: "CORRECT", value });
  };
  const submitAccept = (e: FormEvent) => {
    e.preventDefault();
    resolve.mutate({ action: "ACCEPT", reason });
  };

  return (
    <div className="resolve">
      {mode === "idle" ? (
        <div className="actions">
          {allowed.includes("CONFIRM") ? (
            <button
              type="button"
              className="small"
              onClick={() => resolve.mutate({ action: "CONFIRM" })}
              disabled={resolve.isPending}
              aria-label={`Confirm ${label}`}
            >
              Confirm
            </button>
          ) : null}
          {allowed.includes("CORRECT") ? (
            <button
              type="button"
              className="small secondary"
              onClick={() => setMode("correct")}
              aria-label={`Correct ${label}`}
            >
              Correct
            </button>
          ) : null}
          {allowed.includes("ACCEPT") ? (
            <button
              type="button"
              className="small secondary"
              onClick={() => setMode("accept")}
              aria-label={`Accept ${label} with a reason`}
            >
              Accept with reason
            </button>
          ) : null}
          {!allowed.includes("ACCEPT") ? (
            <p className="sub">
              Unsupported terms cannot be accepted. Correct the value if it was misread, or decline
              the intake.
            </p>
          ) : null}
        </div>
      ) : mode === "correct" ? (
        <form onSubmit={submitCorrect} className="inline-form">
          <label className="field">
            <span>Corrected {label}</span>
            <input value={value} onChange={(e) => setValue(e.target.value)} required />
          </label>
          <button type="submit" className="small" disabled={resolve.isPending}>
            Save
          </button>
          <button type="button" className="small ghost" onClick={() => setMode("idle")}>
            Cancel
          </button>
        </form>
      ) : (
        <form onSubmit={submitAccept} className="inline-form">
          <label className="field">
            <span>Reason for accepting</span>
            <input
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              required
              minLength={3}
            />
          </label>
          <button
            type="submit"
            className="small"
            disabled={reason.trim().length < 3 || resolve.isPending}
          >
            Accept
          </button>
          <button type="button" className="small ghost" onClick={() => setMode("idle")}>
            Cancel
          </button>
        </form>
      )}
      <ErrorNotice error={resolve.error} />
    </div>
  );
}
