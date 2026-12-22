import type { Metadata } from "next";
import { Suspense } from "react";
import { Badge, Callout, Loading } from "@atlas/ui";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { CpiLines, CwNeed, DwNeed, DwNeedBySystem, EmploymentLine } from "@/components/panels";
import { StatExplorer } from "@/components/StatExplorer";

const DESC = "What it would cost to renew water infrastructure, how water and sewer prices have moved and how many people the private side of the industry employs.";
export const metadata: Metadata = { title: "Infrastructure Economics", description: DESC };

export default function Page() {
  return (
    <div className="space-y-6">
      <PageHeader title="Infrastructure Economics" crumbs={crumbsFor("/economy")} badges={<Badge tone="accent">Public statistics</Badge>} description={DESC} />
      <Callout title="Needs, prices and jobs come from different programs">EPA's two needs surveys use different methods, years and dollar bases, so their totals should not be added or compared directly. Price indexes show change, not the level of a bill. Business statistics cover private employers, while most utilities are local government bodies. Utility revenue, spending and rates are not loaded.</Callout>
      <div className="grid gap-5 xl:grid-cols-2">
        <DwNeed />
        <DwNeedBySystem />
        <CwNeed />
        <CpiLines />
        <EmploymentLine />
      </div>
      <section aria-labelledby="explore"><h2 id="explore" className="mb-3 text-lg font-semibold">Explore every economic indicator</h2>
        <Suspense fallback={<Loading />}><StatExplorer domains={["economic"]} defaultMetric="dw-infrastructure-need" /></Suspense></section>
    </div>
  );
}
