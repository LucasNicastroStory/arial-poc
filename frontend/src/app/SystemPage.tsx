import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { HealthPanel } from "./HealthPanel";
import { UsersPanel } from "./UsersPanel";

/** The F0 shell page: component health and the seed users. */
export function SystemPage() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.health, refetchInterval: 10_000 });
  const users = useQuery({ queryKey: ["users"], queryFn: api.users });
  return (
    <>
      <h1 className="page-title">System</h1>
      <div className="grid">
        <HealthPanel
          health={health.data}
          serviceReachable={!health.isError}
          checking={health.isPending}
        />
        <UsersPanel users={users.data} failed={users.isError} />
      </div>
    </>
  );
}
