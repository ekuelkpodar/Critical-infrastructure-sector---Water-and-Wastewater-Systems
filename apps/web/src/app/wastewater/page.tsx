import type { Metadata } from "next";
import { Suspense } from "react";
import type { Kpi } from "@atlas/types";
import { Callout, StatCard } from "@atlas/ui";
import { CwNeed, TriLines } from "@/components/panels";
import { SegmentPage } from "@/components/SegmentPage";
import { api } from "@/lib/api";

export const metadata: Metadata = { title: "Wastewater", description: "How wastewater is collected, treated and returned to the environment, with national counts of treatment works, people served and the investment EPA reports they need." };

async function Headline() {
  const o = await api<{ kpis: Kpi[] }>("/overview");
  const ks = o.kpis.filter((k) => k.group === "Wastewater");
  if (!ks.length) return null;
  return <div className="grid gap-3 sm:grid-cols-2 xl:col-span-2">{ks.map((k) => <StatCard key={k.id} kpi={k} />)}</div>;
}

export default function Page() {
  return <SegmentPage slug="wastewater" href="/wastewater"
    panels={<><Suspense><Headline /></Suspense><CwNeed /><TriLines /></>}
    callout={<Callout title="Reading these figures">National counts and needs are transcribed from EPA's 2022 Clean Watersheds Needs Survey report to Congress; state totals for reported needs are on the map. Reporting was voluntary. Permit compliance and discharge monitoring data are not loaded, and individual treatment works are never listed.</Callout>}
    links={[["/lifecycle?view=wastewater", "Interactive diagram: from drain to river"], ["/graph?path=drain-to-river", "Guided path in the knowledge graph"], ["/academy/wastewater-treatment-basics", "Course: Wastewater treatment basics"], ["/segments/biosolids-and-resource-recovery", "Biosolids and resource recovery"], ["/atlas?metric=cw-infrastructure-need&entity=need:clean-water-total", "Reported clean water needs by state"], ["/regulations", "Clean Water Act programs and their status"]]} />;
}
