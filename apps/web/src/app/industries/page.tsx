import type { Metadata } from "next";
import { Badge, Card, CardTitle, SourceList } from "@atlas/ui";
import { BarChart } from "@/components/charts";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { IndustryTable } from "@/components/tables";
import { api } from "@/lib/api";
import { sourceLine } from "@/lib/series";

export const metadata: Metadata = { title: "Industry Classification", description: "How NAICS classifies water supply, sewage treatment and the industries that build for and supply water utilities, with private-sector establishment counts." };

export default async function Industries() {
  const d = await api<any>("/industries");
  const groups = d.industries.filter((i: any) => i.level === 5 && i.establishments != null);
  return (
    <div className="space-y-6">
      <PageHeader title="Industry Classification" crumbs={crumbsFor("/industries")} badges={<><Badge tone="accent">NAICS 2022 · Industry group 2213 and related branches</Badge><Badge>{d.industries.length} categories</Badge></>}
        description="Water supply and sewage treatment sit in NAICS 2213 within Utilities. The industries that build pipelines, make pumps, pipe, instruments and treatment chemicals, test water and regulate it are classified elsewhere and are listed here for context." />
      <Card>
        <CardTitle sub={`Establishments with paid employees, ${d.establishments_period}. Private employers only: government-owned utilities are largely out of scope. Select a bar to open the industry.`}>Private-sector establishments</CardTitle>
        <BarChart title={`Private-sector establishments by NAICS industry, ${d.establishments_period}`} unit="establishments" horizontal labels categories={groups.map((g: any) => `${g.code} ${g.title}`)}
          series={[{ name: "Establishments", data: groups.map((g: any) => g.establishments) }]} links={groups.map((g: any) => `/industries/${g.code}`)} source={sourceLine(d.establishments_provenance)} />
      </Card>
      <Card>
        <CardTitle sub="Sortable. A dash means the count is not in the loaded extract — it does not mean zero.">Full classification</CardTitle>
        <IndustryTable rows={d.industries} period={d.establishments_period} />
      </Card>
      <Card><SourceList sources={d.sources} /></Card>
    </div>
  );
}
