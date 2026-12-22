import type { Metadata } from "next";
import { Callout } from "@atlas/ui";
import { Library } from "@/components/Library";

export const metadata: Metadata = { title: "Resilience Intelligence", description: "Resilience for water and wastewater utilities and the communities they serve: all-hazards risk assessment, asset management, redundancy, backup power, supply chains, workforce, finance and mutual aid." };
export default function Page() {
  return <Library href="/resilience" table="guidance_topics" qs="?module=resilience" title="Resilience Intelligence" noun="topics" description="Resilience for water and wastewater utilities and the communities they serve: all-hazards risk assessment, asset management, redundancy, backup power, supply chains, workforce, finance and mutual aid."
    notice={<Callout title="General principles">Concepts and prompts for planning. Try the ideas on fictional systems in the Simulation Laboratory.</Callout>} />;
}
