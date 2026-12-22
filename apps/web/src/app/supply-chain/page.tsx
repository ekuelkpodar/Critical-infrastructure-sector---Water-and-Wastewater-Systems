import type { Metadata } from "next";
import { Suspense } from "react";
import { Badge, Loading } from "@atlas/ui";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { api } from "@/lib/api";
import { SupplyChainExplorer } from "./SupplyChainExplorer";

export const metadata: Metadata = { title: "Supply Chain Intelligence", description: "How source waters, treatment chemicals, energy and equipment support water and wastewater services and the customers who depend on them, shown as category-level value chains with evidence status." };

export default async function Page() {
  const d = await api<any>("/supply-chain");
  return (
    <div>
      <PageHeader title="Supply Chain Intelligence" crumbs={crumbsFor("/supply-chain")} badges={<><Badge>{d.nodes.length} categories</Badge><Badge>{d.links.length} relationships</Badge><Badge tone="accent">No utility or company links</Badge></>}
        description="What water and wastewater services depend on, from source waters, treatment chemicals, energy and equipment to the customers and receiving waters they serve. Relationships are between categories, each labelled with its confidence and evidence status." />
      <Suspense fallback={<Loading />}><SupplyChainExplorer data={d} /></Suspense>
    </div>
  );
}
