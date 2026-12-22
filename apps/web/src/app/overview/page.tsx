import Link from "next/link";
import type { Metadata } from "next";
import type { Kpi, Observation } from "@atlas/types";
import { Badge, Callout, Card, CardTitle, NotAvailableCard, SourceList, StatCard, formatValue } from "@atlas/ui";
import { CpiLines, CwNeed, DwNeed, EmploymentLine, PopulationBySize, SystemsBySize, TriLines, WithdrawalsByUse } from "@/components/panels";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { Tour } from "@/components/Tour";
import { api } from "@/lib/api";

export const metadata: Metadata = { title: "National Overview", description: "Executive dashboard for U.S. water and wastewater systems: public water systems, population served, water use, infrastructure needs, prices, workforce and reported discharges, each with its source." };

const GROUPS = ["Drinking water", "Wastewater", "Water use", "Infrastructure economics", "Workforce", "Environment"];

export default async function Overview() {
  const o = await api<{ sector: any; kpis: Kpi[]; comparison: Observation[]; not_available: { label: string; reason: string }[]; coverage: any; datasets: any[] }>("/overview");

  return (
    <div className="space-y-6">
      <PageHeader title="National Overview" crumbs={crumbsFor("/overview")}
        description={<>U.S. water and wastewater systems at a glance. Every figure is a dated observation from a named public source; open <em>Definition and source</em> on any card to see how it was measured and what it does not cover.</>}
        badges={<><Badge tone="accent">Public statistics</Badge><Badge>{o.coverage.observations.toLocaleString()} observations · {o.coverage.first_year}–{o.coverage.last_year}</Badge><Badge>{o.coverage.datasets_loaded} of {o.coverage.datasets_registered} registered datasets loaded</Badge></>} />
      <Tour />

      <Card id="tour-sector">
        <div className="grid gap-4 lg:grid-cols-[1fr_auto]">
          <div>
            <h2 className="text-base font-semibold">What is the Water and Wastewater Systems Sector?</h2>
            <p className="mt-1 max-w-[80ch] text-[0.95rem]">{o.sector.description}</p>
            <p className="mt-2 text-sm text-muted">Sector Risk Management Agency: {o.sector.srma}</p>
          </div>
          <dl className="grid grid-cols-3 gap-4 self-start text-center lg:w-80">
            {[[o.sector.number, "of 16 infrastructure sectors"], [o.coverage.chemicals_profiled, "substances profiled"], [o.coverage.datasets_loaded, "datasets loaded"]].map(([v, l]) => (
              <div key={l as string} className="rounded-md bg-surface-2 px-2 py-3"><dd className="num text-xl font-semibold">{v}</dd><dt className="text-xs text-muted">{l}</dt></div>
            ))}
          </dl>
        </div>
      </Card>

      {GROUPS.map((g) => {
        const ks = o.kpis.filter((k) => k.group === g);
        if (!ks.length) return null;
        return (
          <section key={g} aria-labelledby={`g-${g}`} id={g === "Drinking water" ? "tour-kpis" : undefined}>
            <h2 id={`g-${g}`} className="mb-2 text-lg font-semibold">{g}</h2>
            <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{ks.map((k) => <StatCard key={k.id} kpi={k} />)}</div>
          </section>
        );
      })}

      <Callout tone="caution" title="Different programs count different things">
        EPA counts water systems as reported by state primacy agencies; USGS estimates the population on public supply; Census and BLS business statistics cover private employers only, while most utilities are run by local governments. The Atlas shows each program under its own name and period and never mixes them in one series.
      </Callout>

      <div className="grid gap-5 xl:grid-cols-2" id="tour-charts">
        <SystemsBySize />
        <PopulationBySize />
        <WithdrawalsByUse action={<Link className="link text-sm" href="/consumption">Water Consumption</Link>} />
        <DwNeed />
        <CwNeed />
        <CpiLines />
        <EmploymentLine />
        <TriLines action={<Link className="link text-sm" href="/environment">Environmental Intelligence</Link>} />
      </div>

      <section aria-labelledby="na">
        <h2 id="na" className="mb-1 text-lg font-semibold">Not yet available</h2>
        <p className="mb-3 text-sm text-muted">These indicators are part of the dashboard design but have no verified data loaded. They are shown as missing, never as zero.</p>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{o.not_available.map((n) => <NotAvailableCard key={n.label} label={n.label} reason={n.reason} />)}</div>
      </section>

      <Card>
        <CardTitle sub="Which datasets feed this dashboard" action={<Link className="link text-sm" href="/data">Data and methodology</Link>}>Data coverage</CardTitle>
        <ul className="grid grid-cols-1 gap-x-6 gap-y-1.5 text-sm sm:grid-cols-2">
          {o.datasets.map((d) => (
            <li key={d.slug} className="flex min-w-0 flex-wrap items-baseline justify-between gap-x-3 gap-y-1 border-b border-line/60 py-1">
              <span className="min-w-0 truncate">{d.name}</span>
              {d.loaded ? <Badge tone="positive">{formatValue(d.row_count, undefined, { compact: false })} rows · {d.retrieved_at}</Badge> : <Badge tone="caution">Not loaded</Badge>}
            </li>
          ))}
        </ul>
        <div className="mt-4"><SourceList sources={o.sector.sources} title="Sector definition sources" /></div>
      </Card>
    </div>
  );
}
