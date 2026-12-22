import type { Metadata } from "next";
import { Callout } from "@atlas/ui";
import { Library } from "@/components/Library";

export const metadata: Metadata = { title: "Physical Security", description: "Protective security principles for water and wastewater utilities: sources and intakes, treatment plants, storage and distribution, remote sites, chemical deliveries, people and security culture." };
export default function Page() {
  return <Library href="/physical-security" table="guidance_topics" qs="?module=physical-security" title="Physical Security" noun="topics" description="Protective security principles for water and wastewater utilities: sources and intakes, treatment plants, storage and distribution, remote sites, chemical deliveries, people and security culture."
    notice={<Callout title="General principles">Good-practice principles for organisations to adapt with qualified security professionals. The Atlas does not describe the security of any real site and contains nothing about bypassing protective measures.</Callout>} />;
}
