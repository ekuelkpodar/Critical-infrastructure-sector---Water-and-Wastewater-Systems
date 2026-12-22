import Link from "next/link";
import type { Metadata } from "next";
import { Badge, Callout, Card, CardTitle, SourceList } from "@atlas/ui";
import { BarChart } from "@/components/charts";
import { LinkCard } from "@/components/content";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { api } from "@/lib/api";
import { sourceLine } from "@/lib/series";

export const metadata: Metadata = { title: "Sector Ecosystem", description: "Who does what in the U.S. water and wastewater sector: utilities, regulators, suppliers, laboratories and financiers, and how official statistics classify them." };

export default async function Ecosystem() {
  const d = await api<any>("/industries");
  const by = (parent: string | null) => d.industries.filter((i: any) => i.parent === parent);
  const core = by("2213");
  const related = d.industries.filter((i: any) => i.level === 3 && i.code !== "221");
  return (
    <div className="space-y-6">
      <PageHeader title="Sector Ecosystem" crumbs={crumbsFor("/ecosystem")} badges={<><Badge tone="accent">NAICS 2022</Badge><Badge>{d.ecosystem.length} ecosystem categories</Badge><Badge>{d.industries.length} classification entries</Badge></>}
        description="Who does what in the water sector: the utilities that supply water and treat wastewater, the regulators and agencies that oversee them, and the suppliers, laboratories, engineers and financiers they rely on." />
      <Callout title="Official business statistics see only part of the sector">{d.note}</Callout>
      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <Card>
          <CardTitle sub={`Private-sector establishments with paid employees, ${d.establishments_period}. Government-owned utilities are largely outside this count.`}>Water, sewage and other systems (NAICS 2213)</CardTitle>
          <BarChart title={`Private-sector establishments in NAICS 2213 by industry, ${d.establishments_period}`} unit="establishments" horizontal labels categories={core.map((g: any) => `${g.code} ${g.title}`)}
            series={[{ name: "Establishments", data: core.map((g: any) => g.establishments) }]} links={core.map((g: any) => `/industries/${g.code}`)} source={sourceLine(d.establishments_provenance)} />
          <p className="mt-2 text-xs text-muted">NAICS 2213 also contains steam and air-conditioning supply, which is not part of the water sector.</p>
        </Card>
        <Card>
          <CardTitle sub="Industries classified elsewhere that build for, supply or serve water utilities" action={<Link className="link text-sm" href="/industries">Full classification</Link>}>Related industry branches</CardTitle>
          <ul className="divide-y divide-line">
            {related.map((g: any) => (
              <li key={g.code} className="py-2.5">
                <Link href={`/industries/${g.code}`} className="group flex items-baseline gap-3">
                  <span className="num w-12 shrink-0 font-mono text-sm text-muted">{g.code}</span>
                  <span className="min-w-0 flex-1"><span className="font-medium group-hover:text-accent">{g.title}</span><span className="line-clamp-2 block text-sm text-muted">{g.description}</span></span>
                </Link>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-muted">These branches mostly serve other customers too, so their statistics are not loaded and must not be added to water utility totals.</p>
        </Card>
      </div>
      <section aria-labelledby="wider">
        <h2 id="wider" className="text-lg font-semibold">Roles in the water ecosystem</h2>
        <p className="mb-3 mt-1 max-w-[80ch] text-sm text-muted">Each profile explains what the role does and how official statistics classify it. Each lists the NAICS codes it is cross-referenced to, where any apply.</p>
        <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {d.ecosystem.map((e: any) => (
            <li key={e.slug}><LinkCard href={e.route} title={e.name} meta={e.crosswalk.slice(0, 4).map((c: any) => <Badge key={c.code} title={c.title}>NAICS {c.code}</Badge>)}>{e.summary}</LinkCard></li>
          ))}
        </ul>
      </section>
      <Card><SourceList sources={d.sources} /></Card>
    </div>
  );
}
