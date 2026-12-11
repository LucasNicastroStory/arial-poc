import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, setActingUser, type Me } from "../api/client";

const STORAGE_KEY = "arial.actingUser";
export const DEFAULT_USER = "u-ops-01"; // the demo opens with intake (04 section 8)

interface ActingUserValue {
  userId: string;
  setUserId: (id: string) => void;
  me: Me | undefined;
  can: (action: string) => boolean;
}

const Ctx = createContext<ActingUserValue | null>(null);

function initialUser(): string {
  try {
    return window.localStorage.getItem(STORAGE_KEY) ?? DEFAULT_USER;
  } catch {
    return DEFAULT_USER;
  }
}

export function ActingUserProvider({ children }: { children: ReactNode }) {
  const [userId, setUser] = useState(initialUser);
  setActingUser(userId);
  const queryClient = useQueryClient();
  const me = useQuery({ queryKey: ["me", userId], queryFn: api.me });

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, userId);
    } catch {
      // storage unavailable: the choice lasts for this page only
    }
  }, [userId]);

  const value = useMemo<ActingUserValue>(
    () => ({
      userId,
      setUserId: (id: string) => {
        setActingUser(id);
        setUser(id);
        void queryClient.invalidateQueries();
      },
      me: me.data,
      can: (action: string) => me.data?.actions.includes(action) ?? false,
    }),
    [userId, me.data, queryClient],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useActingUser(): ActingUserValue {
  const value = useContext(Ctx);
  if (!value) throw new Error("useActingUser outside ActingUserProvider");
  return value;
}
