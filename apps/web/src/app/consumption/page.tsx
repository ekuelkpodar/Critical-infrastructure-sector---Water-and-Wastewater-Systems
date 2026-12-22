import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Badge, Callout, Loading } from "@atlas/ui";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { EntityBars, WithdrawalsByUse } from "@/components/panels";
import { StatExplorer } from "@/components/StatExplorer";

const DESC = "How much water the United States withdraws, who uses it and where it comes from, from the U.S. Geological Survey's national water-use compilation.";
export const metadata: Metadata = { title: "Water Consumption", description: DESC };

export default function Page() {
  return (
    <div className="space-y-6">
      <PageHeader title="Water Consumption" crumbs={crumbsFor("/consumption")} badges={<><Badge tone="accent">USGS water-use compilation</Badge><Badge>Reference year 2015</Badge></>} description={DESC} />
      <Callout tone="caution" title="Withdrawal is not consumption, and 2015 is not today">A withdrawal is water taken from a river, lake or aquifer; much of it is returned after use. Consumptive use - water that is evaporated, incorporated into products or otherwise not returned - is smaller and is not in this dataset. The 2015 compilation is the latest that covers every category of use for every state; newer USGS model-based estimates cover selected categories and are not loaded. See <Link className="link" href="/data">Data and methodology</Link>.</Callout>
      <div className="grid gap-5 xl:grid-cols-2">
        <WithdrawalsByUse />
        <EntityBars qs="dataset=usgs-water-use-2015&metric=water-withdrawals-by-source" unit="million gallons per day" heading="Surface water and ground water"
          picks={[["source:surface-water", "Surface water, all uses"], ["source:groundwater", "Ground water, all uses"], ["source:public-supply-surface-water", "Surface water, public supply"], ["source:public-supply-groundwater", "Ground water, public supply"]]}
          sub="Withdrawals by source for all categories of use and for public supply alone, million gallons per day" chartTitle="Water withdrawals by source, United States" />
      </div>
      <section aria-labelledby="explore"><h2 id="explore" className="mb-3 text-lg font-semibold">Explore every water-use indicator</h2>
        <Suspense fallback={<Loading />}><StatExplorer domains={["production"]} only={["water-withdrawals", "water-withdrawals-by-source", "public-supply-domestic-deliveries", "population-served-public-supply", "population-self-supplied", "population-total"]} defaultMetric="water-withdrawals" /></Suspense></section>
    </div>
  );
}
