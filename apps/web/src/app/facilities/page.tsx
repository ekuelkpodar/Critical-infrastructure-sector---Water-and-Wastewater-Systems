import type { Metadata } from "next";
import { Badge, Callout } from "@atlas/ui";
import { ContentBrowser } from "@/components/ContentBrowser";
import { getList } from "@/components/content";
import { PageHeader, crumbsFor } from "@/components/PageHeader";

export const metadata: Metadata = { title: "Facility and Asset Taxonomy", description: "Educational profiles of the generic types of water and wastewater facilities and assets - intakes and wells, treatment plants, pumping stations, storage, distribution and collection systems - with what each is for, how it works and how safety, security and environmental protection apply." };

export default async function Page() {
  const list = await getList("facility_types");
  return (
    <div>
      <PageHeader title="Facility and Asset Taxonomy" crumbs={crumbsFor("/facilities")} badges={<Badge>{list.count} facility types</Badge>} description="Educational profiles of the generic types of water and wastewater facilities and assets - intakes and wells, treatment plants, pumping stations, storage, distribution and collection systems - with what each is for, how it works and how safety, security and environmental protection apply." />
      <div className="mb-4"><Callout title="Generic types, not real sites">Every profile describes a category of facility. The Atlas does not map, list or describe individual utilities or facilities, their inventories, layouts or security.</Callout></div>
      <ContentBrowser items={list.items} noun="facility types" />
    </div>
  );
}
