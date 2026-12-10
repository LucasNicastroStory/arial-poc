import { useState, type FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";
import { api, type Intake } from "../../api/client";
import { ErrorNotice } from "../../components/ui";

/** Decline with a required reason (Constitution I: every decision point offers decline). */
export function DeclineForm({
  intakeId,
  onDone,
}: {
  intakeId: string;
  onDone: (i: Intake) => void;
}) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const decline = useMutation({
    mutationFn: () => api.decline(intakeId, reason.trim()),
    onSuccess: (i) => {
      setOpen(false);
      onDone(i);
    },
  });
  if (!open) {
    return (
      <div className="actions end">
        <button type="button" className="ghost danger" onClick={() => setOpen(true)}>
          Decline intake
        </button>
      </div>
    );
  }
  const submit = (e: FormEvent) => {
    e.preventDefault();
    decline.mutate();
  };
  return (
    <form className="panel decline" onSubmit={submit}>
      <h2>Decline this intake</h2>
      <p className="sub">
        The package returns to the queue. The reason is kept in the audit history.
      </p>
      <label className="field">
        <span>Reason</span>
        <textarea
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          required
          minLength={3}
          rows={2}
        />
      </label>
      <ErrorNotice error={decline.error} />
      <div className="actions">
        <button
          type="submit"
          className="danger"
          disabled={reason.trim().length < 3 || decline.isPending}
        >
          Decline
        </button>
        <button type="button" className="ghost" onClick={() => setOpen(false)}>
          Cancel
        </button>
      </div>
    </form>
  );
}
