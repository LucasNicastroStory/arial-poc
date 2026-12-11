import { expect, type APIRequestContext, type Page } from "@playwright/test";

const OPS = { "X-User-Id": "u-ops-01" };

type Body = Record<string, unknown>;

async function json(r: Awaited<ReturnType<APIRequestContext["get"]>>): Promise<Body> {
  expect(r.ok(), await r.text()).toBeTruthy();
  return (await r.json()) as Body;
}

/** Loan C must be active for demo steps 7 and 8. Activate it through the API if needed. */
export async function ensureLoanC(request: APIRequestContext): Promise<string> {
  const portfolio = await json(await request.get("/api/v1/loans", { headers: OPS }));
  const rows = portfolio.rows as { id: string; loan_number: string }[];
  const found = rows.find((r) => r.loan_number === "4100-0117");
  if (found) return found.id;
  const wait = async (id: string) => {
    for (let i = 0; i < 50; i++) {
      const it = await json(await request.get(`/api/v1/intakes/${id}`, { headers: OPS }));
      if (!it.processing) return it;
      await new Promise((r) => setTimeout(r, 200));
    }
    throw new Error("intake did not finish");
  };
  const intake = await json(await request.post("/api/v1/intake-queue/C/start", { headers: OPS }));
  const id = intake.id as string;
  await request.post(`/api/v1/intakes/${id}/submit`, { headers: OPS });
  await wait(id);
  await request.post(`/api/v1/intakes/${id}/late-files`, { headers: OPS });
  await request.post(`/api/v1/intakes/${id}/submit`, { headers: OPS });
  await wait(id);
  const fields = (await (
    await request.get(`/api/v1/intakes/${id}/fields`, { headers: OPS })
  ).json()) as { flags: { id: string; code: string; status: string }[] }[];
  for (const f of fields.flatMap((x) => x.flags).filter((x) => x.status === "OPEN")) {
    const data =
      f.code === "LOW_CONFIDENCE"
        ? { action: "CONFIRM" }
        : { action: "ACCEPT", reason: "Same entity, trade name variant" };
    await request.post(`/api/v1/intakes/${id}/flags/${f.id}/resolve`, { headers: OPS, data });
  }
  const loan = await json(await request.post(`/api/v1/intakes/${id}/activate`, { headers: OPS }));
  return loan.id as string;
}

export async function actAs(page: Page, user: string) {
  await page.goto("/system");
  await page.getByLabel("Acting user").selectOption(user);
}
