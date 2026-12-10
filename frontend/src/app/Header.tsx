import { useState, type FormEvent } from "react";
import { NavLink } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { formatIsoDate, ROLE_LABELS } from "../lib/format";
import { useActingUser } from "./ActingUser";

export function Header() {
  const { userId, setUserId, me, can } = useActingUser();
  const users = useQuery({ queryKey: ["users"], queryFn: api.users });
  const asOf = useQuery({ queryKey: ["as-of"], queryFn: api.asOf });
  const demo = me?.demo_mode ?? true;

  return (
    <header className="topbar">
      <div className="brand">
        <span className="wordmark">ARIAL</span>
        <nav aria-label="Main">
          {can("INTAKE_READ") ? <NavLink to="/intake">Intake queue</NavLink> : null}
          {can("WORK_QUEUE") || can("DEFAULT_DECIDE") ? (
            <NavLink to="/work">My work</NavLink>
          ) : null}
          <NavLink to="/loans">Portfolio</NavLink>
          <NavLink to="/system">System</NavLink>
        </nav>
      </div>
      <div className="header-controls">
        <div className="asof">
          <span className="asof-label">As of</span>
          <span className="asof-date" data-testid="as-of">
            {asOf.data ? formatIsoDate(asOf.data.as_of) : "—"}
          </span>
          {demo && asOf.data ? <AsOfControl current={asOf.data.as_of} /> : null}
        </div>
        {demo ? (
          <label className="switcher">
            <span className="sr-only">Acting user</span>
            <select
              value={userId}
              onChange={(e) => setUserId(e.target.value)}
              aria-label="Acting user"
            >
              {(users.data ?? []).map((u) => (
                <option key={u.id} value={u.id}>
                  {u.name}, {ROLE_LABELS[u.role] ?? u.role}
                </option>
              ))}
            </select>
          </label>
        ) : null}
      </div>
    </header>
  );
}

function AsOfControl({ current }: { current: string }) {
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState(current);
  const queryClient = useQueryClient();
  const save = useMutation({
    mutationFn: (date: string) => api.setAsOf(date),
    onSuccess: () => {
      setOpen(false);
      void queryClient.invalidateQueries();
    },
  });
  if (!open) {
    return (
      <button
        type="button"
        className="link-button on-dark"
        onClick={() => {
          setValue(current);
          setOpen(true);
        }}
      >
        Change
      </button>
    );
  }
  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate(value);
  };
  return (
    <form className="asof-form" onSubmit={submit}>
      <label>
        <span className="sr-only">New as-of date</span>
        <input type="date" value={value} required onChange={(e) => setValue(e.target.value)} />
      </label>
      <button type="submit" className="small" disabled={save.isPending}>
        Set
      </button>
      <button type="button" className="small ghost" onClick={() => setOpen(false)}>
        Cancel
      </button>
    </form>
  );
}
