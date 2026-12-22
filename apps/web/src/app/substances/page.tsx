import type { Metadata } from "next";
import { Badge, Callout } from "@atlas/ui";
import { ContentBrowser } from "@/components/ContentBrowser";
import { getList } from "@/components/content";
import { PageHeader, crumbsFor } from "@/components/PageHeader";

export const metadata: Metadata = { title: "Water Quality Encyclopedia", description: "Searchable educational profiles of contaminants, treatment chemicals, disinfectants and microbial indicators: what each is, why it matters for water, identifiers and interactive structures." };

export default async function Substances({ searchParams }: { searchParams: Promise<{ family?: string }> }) {
  const [{ family }, list, fams] = await Promise.all([searchParams, getList("chemicals"), getList("chemical_families")]);
  return (
    <div>
      <PageHeader title="Water Quality Encyclopedia" crumbs={crumbsFor("/substances")} badges={<><Badge>{list.count} substances</Badge><Badge>{fams.count} groups</Badge><Badge tone="accent">Identifiers verified against PubChem</Badge></>}
        description="The contaminants, treatment chemicals, disinfectants and microbial indicators that matter for drinking water and wastewater: what each is, where it comes from or how it is used, and how it is regulated. Search by name, synonym, formula or CAS number." />
      <div className="mb-4"><Callout title="Educational scope">Profiles explain what each substance means for water quality and treatment. They do not give dosing instructions or describe how to make, combine or misuse substances. For questions about your own tap water, see your water utility’s Consumer Confidence Report; for handling treatment chemicals, use the supplier’s Safety Data Sheet (SDS).</Callout></div>
      <ContentBrowser items={list.items} noun="substances" initial={family ? { families: family } : {}}
        facets={[{ key: "families", label: "Group", values: fams.items.map((f) => ({ value: f.slug, label: f.name })) }]}
        metaKeys={[{ key: "molecular_formula", tone: "neutral" }, { key: "cas", label: "CAS", tone: "neutral" }]} />
    </div>
  );
}
