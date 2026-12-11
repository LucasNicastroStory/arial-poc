import type { User } from "../api/client";
import { ROLE_LABELS } from "../lib/format";

export function UsersPanel({ users, failed }: { users: User[] | undefined; failed: boolean }) {
  return (
    <section className="panel" aria-labelledby="users-title">
      <div className="panel-head">
        <h2 id="users-title">Seed users</h2>
        <p className="summary muted">
          {users ? `${users.length} loaded` : failed ? "Unavailable" : "Loading"}
        </p>
      </div>
      {users && users.length > 0 ? (
        <div className="table-wrap" tabIndex={0} role="region" aria-labelledby="users-title">
          <table>
            <thead>
              <tr>
                <th scope="col">Name</th>
                <th scope="col">Role</th>
                <th scope="col">Email</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{u.name}</td>
                  <td>{ROLE_LABELS[u.role] ?? u.role}</td>
                  <td className="mono">{u.email}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="empty">
          {failed
            ? "Users could not be loaded. Check that the service and database are up."
            : "No users yet."}
        </p>
      )}
    </section>
  );
}
