import type { Metadata } from "next";
import { Badge, Callout } from "@atlas/ui";
import { ContentBrowser } from "@/components/ContentBrowser";
import { getList } from "@/components/content";
import { PageHeader, crumbsFor } from "@/components/PageHeader";

export const metadata: Metadata = { title: "Sector Organizations", description: "A directory of agencies, associations, standards bodies, research institutions, technology companies and investor-owned utilities in the Water and Wastewater Systems Sector, built from public information." };

export default async function Page() {
  const list = await getList("organizations");
  return (
    <div>
      <PageHeader title="Sector Organizations" crumbs={crumbsFor("/organizations")} badges={<Badge>{list.count} organizations</Badge>}
        description="Who takes part in the sector: government agencies, sector associations, standards bodies, research institutions, technology and engineering companies and investor-owned utilities." />
      <div className="mb-4"><Callout title="Public information only">Profiles summarize what organizations publish about themselves and link to official sites. The Atlas does not assess, rank or infer any organization’s security or safety performance, and does not assert supplier relationships between named organizations.</Callout></div>
      <ContentBrowser items={list.items} noun="organizations" metaKeys={[{ key: "hq_country", tone: "neutral" }]} />
    </div>
  );
}
