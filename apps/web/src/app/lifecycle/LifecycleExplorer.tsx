"use client";
import Link from "next/link";
import { Card, CardTitle, cx } from "@atlas/ui";
import { useUrlState } from "@/lib/urlstate";
import { VIEWS, type Stage } from "./data";

const W = 176, H = 74, GX = 34, GY = 50, PAD = 10;
const KIND: Record<Stage["kind"], { slot: number; label: string }> = {
  source: { slot: 1, label: "Source" }, process: { slot: 2, label: "Treatment process" }, storage: { slot: 4, label: "Storage" }, network: { slot: 5, label: "Pipes and pumps" },
  use: { slot: 7, label: "Use" }, return: { slot: 3, label: "Return or recovery" }, side: { slot: 6, label: "Supporting system" },
};
const x = (s: Stage) => PAD + s.col * (W + GX), y = (s: Stage) => PAD + s.row * (H + GY);

/** Point where the segment from the centre of `a` towards the centre of `b` leaves the box of `a`. */
function edge(a: Stage, b: Stage): [number, number] {
  const ax = x(a) + W / 2, ay = y(a) + H / 2, dx = x(b) + W / 2 - ax, dy = y(b) + H / 2 - ay;
  const t = Math.min(dx ? (W / 2 + 4) / Math.abs(dx) : Infinity, dy ? (H / 2 + 4) / Math.abs(dy) : Infinity);
  return [ax + dx * t, ay + dy * t];
}
function wrap(label: string): string[] {
  const words = label.split(" "), lines: string[] = [""];
  for (const w of words) { if ((lines[lines.length - 1] + " " + w).trim().length > 18) lines.push(w); else lines[lines.length - 1] = (lines[lines.length - 1] + " " + w).trim(); }
  return lines.slice(0, 3);
}

export function LifecycleExplorer() {
  const [s, set] = useUrlState({ view: "drinking-water", stage: "" });
  const view = VIEWS.find((v) => v.key === s.view) ?? VIEWS[0];
  const main = view.stages.filter((st) => view.flows.some((f) => !f.dashed && (f.from === st.id || f.to === st.id)));
  const sel = view.stages.find((st) => st.id === s.stage) ?? view.stages[0];
  const idx = view.stages.indexOf(sel);
  const byId = (id: string) => view.stages.find((st) => st.id === id)!;
  const width = PAD * 2 + view.cols * W + (view.cols - 1) * GX, height = PAD * 2 + view.rows * H + (view.rows - 1) * GY;
  const kinds = Array.from(new Set(view.stages.map((st) => st.kind)));

  return (
    <div className="space-y-5">
      <div role="tablist" aria-label="Lifecycle diagram" className="no-print flex flex-wrap gap-2">
        {VIEWS.map((v) => <button key={v.key} role="tab" type="button" aria-selected={v.key === view.key} onClick={() => set({ view: v.key, stage: "" })}
          className={cx("rounded-full border px-3.5 py-1.5 text-sm font-medium", v.key === view.key ? "border-transparent bg-accent text-accent-fg" : "border-line bg-surface text-muted hover:text-fg")}>{v.title}</button>)}
      </div>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_380px]">
        <Card className="min-w-0">
          <CardTitle sub={view.blurb}>{view.title}</CardTitle>
          <div className="max-w-full overflow-x-auto">
            <svg viewBox={`0 0 ${width} ${height}`} role="group" aria-label={`${view.title}: ${view.stages.length} stages. Select a stage for detail.`} className="mx-auto w-full min-w-[640px] max-w-[1040px]">
              <defs>
                <marker id="lc-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="var(--muted)" /></marker>
              </defs>
              {view.flows.map((f) => {
                const a = byId(f.from), b = byId(f.to), [x1, y1] = edge(a, b), [x2, y2] = edge(b, a);
                return (
                  <g key={`${f.from}>${f.to}`}>
                    <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="var(--muted)" strokeWidth={f.dashed ? 1.5 : 2.5} strokeDasharray={f.dashed ? "5 4" : undefined} markerEnd="url(#lc-arrow)" />
                    {f.label && <text x={(x1 + x2) / 2 + (Math.abs(x1 - x2) < 2 ? 8 : 0)} y={(y1 + y2) / 2 + (Math.abs(x1 - x2) < 2 ? 4 : -7)} textAnchor={Math.abs(x1 - x2) < 2 ? "start" : "middle"} className="fill-[var(--muted)] text-[13px]">{f.label}</text>}
                  </g>
                );
              })}
              {view.stages.map((st) => {
                const on = st.id === sel.id, lines = wrap(st.label);
                return (
                  <g key={st.id} role="button" tabIndex={0} aria-pressed={on} aria-label={`${st.label} (${KIND[st.kind].label})`} className="cursor-pointer outline-none [&:focus-visible>rect]:stroke-[var(--accent)] [&:focus-visible>rect]:stroke-[3px]"
                    onClick={() => set({ stage: st.id })} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); set({ stage: st.id }); } }}>
                    <rect x={x(st)} y={y(st)} width={W} height={H} rx="10" fill={on ? "var(--accent-soft)" : "var(--surface)"} stroke={on ? "var(--accent)" : "var(--line)"} strokeWidth={on ? 2.5 : 1.5} />
                    <rect x={x(st)} y={y(st)} width="7" height={H} rx="3" fill={`var(--series-${KIND[st.kind].slot})`} />
                    {lines.map((l, i) => <text key={i} x={x(st) + W / 2 + 3} y={y(st) + H / 2 + 5 + (i - (lines.length - 1) / 2) * 18} textAnchor="middle" className={cx("fill-[var(--fg)] text-[15px]", on && "font-semibold")}>{l}</text>)}
                  </g>
                );
              })}
            </svg>
          </div>
          <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted" aria-label="Legend">
            {kinds.map((k) => <li key={k} className="flex items-center gap-1.5"><span aria-hidden className="inline-block h-3 w-1.5 rounded-sm" style={{ background: `var(--series-${KIND[k].slot})` }} />{KIND[k].label}</li>)}
            <li className="flex items-center gap-1.5"><span aria-hidden className="inline-block w-5 border-t-2 border-dashed border-[var(--muted)]" />Optional or supporting link</li>
          </ul>
          <p className="mt-2 text-xs text-muted">A conceptual teaching diagram of a generic system. It describes no real utility and gives no design values, doses or setpoints.</p>
        </Card>

        <Card aria-live="polite">
          <p className="text-xs font-semibold uppercase tracking-wide text-muted">{KIND[sel.kind].label}{main.includes(sel) ? ` · step ${main.indexOf(sel) + 1} of ${main.length}` : ""}</p>
          <h2 className="mt-0.5 text-lg font-semibold">{sel.label}</h2>
          <p className="mt-2 text-[0.95rem]">{sel.what}</p>
          <h3 className="mt-3 text-sm font-semibold">Why it matters</h3>
          <p className="text-sm text-muted">{sel.why}</p>
          <h3 className="mt-3 text-sm font-semibold">What operators watch</h3>
          <ul className="list-disc pl-5 text-sm text-muted">{sel.watch.map((w) => <li key={w}>{w}</li>)}</ul>
          <h3 className="mt-3 text-sm font-semibold">Learn more in the Atlas</h3>
          <ul className="mt-1 space-y-1 text-sm">{sel.links.map(([h, t]) => <li key={h + t}><Link className="link" href={h}>{t}</Link></li>)}</ul>
          <div className="no-print mt-4 flex justify-between gap-2 border-t border-line pt-3">
            <button type="button" disabled={idx === 0} onClick={() => set({ stage: view.stages[idx - 1].id })} className="rounded-md border border-line px-3 py-1.5 text-sm disabled:opacity-40">Previous stage</button>
            <button type="button" disabled={idx === view.stages.length - 1} onClick={() => set({ stage: view.stages[idx + 1].id })} className="rounded-md border border-line px-3 py-1.5 text-sm disabled:opacity-40">Next stage</button>
          </div>
        </Card>
      </div>

      <Card>
        <CardTitle sub="The same stages as a list, for screen readers and printing">All stages</CardTitle>
        <ol className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2 xl:grid-cols-3">
          {view.stages.map((st, i) => <li key={st.id}><button type="button" className="link text-left font-medium" onClick={() => set({ stage: st.id })}>{i + 1}. {st.label}</button><span className="block text-muted">{st.why}</span></li>)}
        </ol>
        <p className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm">
          <Link className="link" href={view.course[0]}>{view.course[1]}</Link>
          {view.path && <Link className="link" href={`/graph?path=${view.path}`}>Follow this journey in the knowledge graph</Link>}
          <Link className="link" href="/simulation">Experiment with a fictional system in the Simulation Laboratory</Link>
        </p>
      </Card>
    </div>
  );
}
