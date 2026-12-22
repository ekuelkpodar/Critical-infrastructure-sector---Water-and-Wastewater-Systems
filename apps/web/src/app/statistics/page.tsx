import type { Metadata } from "next";
import { Suspense } from "react";
import { Badge, Callout, Loading } from "@atlas/ui";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { StatExplorer } from "@/components/StatExplorer";

const DESC = "National counts of public water systems and treatment works and the people they serve, each as a dated observation with its source.";
export const metadata: Metadata = { title: "National Statistics", description: DESC };

export default function Page() {
  return (
    <div>
      <PageHeader title="National Statistics" crumbs={crumbsFor("/statistics")} badges={<Badge tone="accent">Public statistics</Badge>} description={DESC} />
      <div className="mb-5"><Callout title="What is and is not here">Loaded: the EPA SDWIS inventory of active public water systems (aggregated by type, size, source and owner), the count of publicly owned treatment works from the 2022 Clean Watersheds Needs Survey, and USGS water-use estimates. Not loaded: violations and compliance, discharge monitoring, water-body condition and utility finances. Individual systems are never listed: the Atlas stores state and national totals only.</Callout></div>
      <Suspense fallback={<Loading />}><StatExplorer domains={["production"]} defaultMetric="pws-active-systems" /></Suspense>
    </div>
  );
}
