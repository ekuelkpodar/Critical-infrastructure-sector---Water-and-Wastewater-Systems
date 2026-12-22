import type { Metadata } from "next";
import { Suspense } from "react";
import { Badge, Callout, Loading } from "@atlas/ui";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { LifecycleExplorer } from "./LifecycleExplorer";

const DESC = "Interactive diagrams that follow water from its source through treatment to the tap, from the drain back to the river, and around the whole urban water cycle.";
export const metadata: Metadata = { title: "Water Lifecycle", description: DESC };

export default function Page() {
  return (
    <div className="space-y-5">
      <PageHeader title="Water Lifecycle" crumbs={crumbsFor("/lifecycle")} badges={<><Badge tone="accent">Interactive diagrams</Badge><Badge>Generic systems</Badge></>} description={DESC} />
      <Callout title="How to use these diagrams">Choose a journey, then select any stage to see what happens there, why it matters, what operators watch and where to read more. The view and the selected stage are kept in the address bar, so a link to this page reopens exactly what you see.</Callout>
      <Suspense fallback={<Loading />}><LifecycleExplorer /></Suspense>
    </div>
  );
}
