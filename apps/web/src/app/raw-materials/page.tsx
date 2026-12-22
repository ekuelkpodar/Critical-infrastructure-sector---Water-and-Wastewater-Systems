import type { Metadata } from "next";
import { Badge, Callout } from "@atlas/ui";
import { ContentBrowser } from "@/components/ContentBrowser";
import { getList } from "@/components/content";
import { PageHeader, crumbsFor } from "@/components/PageHeader";

export const metadata: Metadata = { title: "Source Waters and Critical Inputs", description: "What water and wastewater services depend on: source waters such as surface water, groundwater and reclaimed water, and critical inputs such as treatment chemicals, energy, pipe, membranes and spare parts." };

export default async function Page() {
  const list = await getList("materials");
  return (
    <div>
      <PageHeader title="Source Waters and Critical Inputs" crumbs={crumbsFor("/raw-materials")} badges={<Badge>{list.count} sources and inputs</Badge>} description="What water and wastewater services depend on: source waters such as surface water, groundwater and reclaimed water, and critical inputs such as treatment chemicals, energy, pipe, membranes and spare parts." />
      
      <ContentBrowser items={list.items} noun="sources and inputs" />
    </div>
  );
}
