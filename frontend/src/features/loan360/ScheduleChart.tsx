import { useState } from "react";
import type { ScheduleRow } from "../../api/client";
import { INSTALLMENT_LABELS, formatIsoDate, formatMoney } from "../../lib/format";

const W = 960;
const PAD_L = 64;
const PAD_R = 16;
const BAR_H = 200;
const BAL_H = 120;
const PLOT_W = W - PAD_L - PAD_R;

// Chart geometry only: amounts become numbers to place pixels. Every figure shown as text stays
// the exact decimal string from the API (Constitution II).
const n = (v: string) => Number(v);

function compact(v: number): string {
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(v >= 10_000_000 ? 0 : 1)}M`;
  if (v >= 1_000) return `${(v / 1_000).toFixed(v >= 10_000 ? 0 : 1)}k`;
  return v.toFixed(0);
}

/** A bar whose top corners are rounded and whose baseline end is square. */
function topRounded(x: number, y: number, w: number, h: number, r: number): string {
  const rr = Math.max(0, Math.min(r, w / 2, h));
  return `M${x},${y + h}V${y + rr}Q${x},${y} ${x + rr},${y}H${x + w - rr}Q${x + w},${y} ${
    x + w
  },${y + rr}V${y + h}Z`;
}

/**
 * Principal and interest per installment, and the contractual balance below on its own axis
 * (FR-206). A balloon far larger than the regular payment is drawn as a broken bar with its amount,
 * so the interest and principal split of the regular payments stays readable.
 */
export function ScheduleChart({ rows }: { rows: ScheduleRow[] }) {
  const [hover, setHover] = useState<number | null>(null);
  if (rows.length === 0) return null;
  const regular = Math.max(...rows.filter((r) => !r.balloon).map((r) => n(r.payment)), 0);
  const tallest = Math.max(...rows.map((r) => n(r.payment)));
  const broken = regular > 0 && tallest > regular * 3;
  const top = (broken ? regular : tallest) * 1.15;
  const band = PLOT_W / rows.length;
  const barW = Math.max(2, Math.min(24, band * 0.72));
  const y = (v: number) => BAR_H - (Math.min(v, top) / top) * BAR_H;
  const maxBal = Math.max(...rows.map((r) => n(r.opening_balance)));
  const by = (v: number) => BAL_H - (v / maxBal) * BAL_H;
  const x = (i: number) => PAD_L + i * band + (band - barW) / 2;
  const cx = (i: number) => PAD_L + i * band + band / 2;
  const ticks = [0, top / 2, top];
  const labelEvery = rows.length > 36 ? 12 : 6;
  const shown = hover === null ? null : rows[hover];
  const line = rows
    .map(
      (r, i) => `${i === 0 ? "M" : "L"}${cx(i).toFixed(1)},${by(n(r.closing_balance)).toFixed(1)}`,
    )
    .join("");
  const balloon = rows.find((r) => r.balloon);

  return (
    <figure className="chart" aria-label="Schedule chart">
      <figcaption className="chart-head">
        <span className="chart-title">Principal and interest in each payment</span>
        <span className="legend" aria-hidden="true">
          <span className="key principal" /> Principal <span className="key interest" /> Interest
        </span>
      </figcaption>
      <div className="chart-body" onMouseLeave={() => setHover(null)}>
        <svg
          viewBox={`0 -14 ${W} ${BAR_H + 38}`}
          role="img"
          aria-label={`Principal and interest for each of ${rows.length} installments${
            balloon ? `, with a balloon of ${formatMoney(balloon.payment)} at the end` : ""
          }. The schedule table below lists every value.`}
        >
          {ticks.map((t) => (
            <g key={t}>
              <line className="grid" x1={PAD_L} x2={W - PAD_R} y1={y(t)} y2={y(t)} />
              <text className="tick" x={PAD_L - 8} y={y(t) + 4} textAnchor="end">
                {compact(t)}
              </text>
            </g>
          ))}
          {rows.map((r, i) => {
            const p = n(r.principal);
            const it = n(r.interest);
            const clipped = broken && r.balloon;
            const hp = clipped ? BAR_H * 0.9 : BAR_H - y(p);
            const hi = clipped ? 0 : BAR_H - y(p + it) - hp;
            const gap = hi > 3 && hp > 3 ? 2 : 0;
            return (
              <g key={r.number} className={hover === i ? "bar hovered" : "bar"}>
                {hi > 0 ? (
                  <path
                    className="interest"
                    d={topRounded(x(i), BAR_H - hp - hi, barW, hi - gap, 4)}
                  />
                ) : null}
                <path
                  className="principal"
                  d={
                    hi > 0
                      ? `M${x(i)},${BAR_H}V${BAR_H - hp}H${x(i) + barW}V${BAR_H}Z`
                      : topRounded(x(i), BAR_H - hp, barW, hp, 4)
                  }
                />
                {clipped ? (
                  <>
                    <path
                      className="break"
                      d={`M${x(i) - 3},${BAR_H * 0.45}l${barW + 6},-6M${x(i) - 3},${
                        BAR_H * 0.45 + 6
                      }l${barW + 6},-6`}
                    />
                    <text className="direct" x={x(i) - 6} y={BAR_H * 0.1 - 6} textAnchor="end">
                      Balloon {formatMoney(r.payment)}
                    </text>
                  </>
                ) : null}
                {(i + 1) % labelEvery === 0 || i === 0 || i === rows.length - 1 ? (
                  <text className="tick" x={cx(i)} y={BAR_H + 16} textAnchor="middle">
                    {r.number}
                  </text>
                ) : null}
                <rect
                  className="hit"
                  x={PAD_L + i * band}
                  y={0}
                  width={band}
                  height={BAR_H}
                  onMouseEnter={() => setHover(i)}
                />
              </g>
            );
          })}
          <line className="axis" x1={PAD_L} x2={W - PAD_R} y1={BAR_H} y2={BAR_H} />
        </svg>
        <p className="chart-title sub-chart">Contractual balance after each payment</p>
        <svg
          viewBox={`0 -14 ${W} ${BAL_H + 22}`}
          role="img"
          aria-label="Remaining contractual balance after each installment, falling to zero at maturity."
        >
          {[0, maxBal].map((t) => (
            <g key={t}>
              <line className="grid" x1={PAD_L} x2={W - PAD_R} y1={by(t)} y2={by(t)} />
              <text className="tick" x={PAD_L - 8} y={by(t) + 4} textAnchor="end">
                {compact(t)}
              </text>
            </g>
          ))}
          <path className="balance" d={line} />
          {shown && hover !== null ? (
            <>
              <line className="crosshair" x1={cx(hover)} x2={cx(hover)} y1={0} y2={BAL_H} />
              <circle className="marker" cx={cx(hover)} cy={by(n(shown.closing_balance))} r={4} />
            </>
          ) : null}
          {rows.map((r, i) => (
            <rect
              key={r.number}
              className="hit"
              x={PAD_L + i * band}
              y={0}
              width={band}
              height={BAL_H}
              onMouseEnter={() => setHover(i)}
            />
          ))}
        </svg>
        {shown ? (
          <div className="tooltip" role="status" style={{ left: `${(cx(hover ?? 0) / W) * 100}%` }}>
            <strong>
              #{shown.number} · {formatIsoDate(shown.due_date)}
              {shown.balloon ? " · Balloon" : ""}
            </strong>
            <span>Payment {formatMoney(shown.payment)}</span>
            <span>
              Principal {formatMoney(shown.principal)} ({shown.principal_pct}%)
            </span>
            <span>
              Interest {formatMoney(shown.interest)} ({shown.interest_pct}%)
            </span>
            <span>Balance after {formatMoney(shown.closing_balance)}</span>
            <span>{INSTALLMENT_LABELS[shown.status]}</span>
          </div>
        ) : null}
      </div>
    </figure>
  );
}
