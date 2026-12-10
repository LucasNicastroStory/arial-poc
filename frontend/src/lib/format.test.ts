import { describe, expect, it } from "vitest";
import { formatIsoDate, formatMoney } from "./format";

describe("format", () => {
  it("groups money from strings without floats", () => {
    expect(formatMoney("1250000.00")).toBe("1,250,000.00");
    expect(formatMoney("9319.66")).toBe("9,319.66");
    expect(formatMoney("1079183.97")).toBe("1,079,183.97");
    expect(formatMoney("0.10")).toBe("0.10");
    expect(formatMoney("-465.98")).toBe("-465.98");
    expect(formatMoney("12345678901234567.89")).toBe("12,345,678,901,234,567.89");
  });
  it("formats calendar dates in UTC", () => {
    expect(formatIsoDate("2026-12-15")).toBe("15 Dec 2026");
    expect(formatIsoDate(null)).toBe("—");
  });
});
