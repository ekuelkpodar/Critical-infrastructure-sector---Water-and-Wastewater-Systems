import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import type { Kpi } from "@atlas/types";
import { Badge, Callout, Card, Loading, StatCard } from "@atlas/ui";
import { EntityLines, TriLines } from "@/components/panels";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { StatExplorer } from "@/components/StatExplorer";
import { api } from "@/lib/api";

const DESC = "What industry reports discharging to rivers and sending to wastewater utilities, from EPA's Toxics Release Inventory, aggregated to state and national level.";
export const metadata: Metadata = { title: "Environmental Intelligence", description: DESC };

export default async function Page() {
  const o = await api<{ kpis: Kpi[] }>("/overview");
  const kpis = o.kpis.filter((k) => k.group === "Environment");
  return (
    <div className="space-y-6">
      <PageHeader title="Environmental Intelligence" crumbs={crumbsFor("/environment")} badges={<><Badge tone="accent">EPA Toxics Release Inventory</Badge><Badge>Aggregated to state and nation</Badge></>} description={DESC} />
      <Callout tone="caution" title="How to read TRI data">
        A reported quantity is not automatically a measure of human exposure, toxicity, environmental damage or a regulatory violation. Chemicals differ enormously in toxicity, most discharges are permitted and controlled, and only facilities that meet TRI thresholds report. TRI is not a measure of what wastewater utilities themselves discharge: that is recorded in permit monitoring data, which is not loaded. The Atlas adds up facility reports to state and national totals and does not store or show facility-level records.
      </Callout>
      {kpis.length === 0 ? <Card><p className="text-sm text-muted">The TRI snapshot is not loaded in this database. Run <code>atlas ingest tri</code> and approve it in the review queue.</p></Card> : (
        <>
          <section aria-label="Headline figures" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{kpis.map((k) => <StatCard key={k.id} kpi={k} />)}</section>
          <div className="grid gap-5 xl:grid-cols-2">
            <TriLines />
            <EntityLines qs="dataset=epa-tri-water&metric=tri-water-reporting-facilities" picks={[["tri:all-industries", "Facilities reporting"]]} unit="facilities" zeroBased heading="Facilities reporting to TRI"
              sub="Number of facilities in all industries filing TRI reports each year" chartTitle="TRI reporting facilities, all industries"
              footnote={<><Link className="link" href="/atlas?metric=tri-water-releases&entity=tri:all-industries">See state totals on the map</Link> (cells with fewer than three reporting facilities are suppressed).</>} />
          </div>
        </>
      )}
      <Card>
        <h2 className="text-base font-semibold">Keeping pollutants out of water</h2>
        <p className="mt-1 max-w-[80ch] text-sm text-muted">Protecting water starts upstream: source control and industrial pretreatment keep pollutants out of sewers, treatment removes what arrives, and permits set limits on what is discharged. Related reading:</p>
        <ul className="mt-2 flex flex-wrap gap-2 text-sm">
          {[["/wastewater", "How wastewater is collected and treated"], ["/lifecycle?view=wastewater", "The wastewater treatment train"], ["/regulations", "Clean Water Act programs and permits"], ["/substances", "Contaminants in the Water Quality Encyclopedia"]].map(([h, t]) => <li key={h}><Link href={h} className="rounded-full border border-line px-3 py-1 hover:border-accent">{t}</Link></li>)}
        </ul>
      </Card>
      <section aria-labelledby="explore"><h2 id="explore" className="mb-3 text-lg font-semibold">Explore every environmental indicator</h2><Suspense fallback={<Loading />}><StatExplorer domains={["environmental"]} defaultMetric="tri-water-releases" /></Suspense></section>
    </div>
  );
}
