import type { Metadata } from "next";
import { Callout } from "@atlas/ui";
import { Library } from "@/components/Library";
import { BowTie, HierarchyOfControls, ProtectionLayers, SwissCheese } from "@/components/SafetyDiagrams";

const DESC = "How water utilities keep water safe and work safely: multiple barriers from source to tap, treatment performance, distribution integrity and the safety of the people who operate the systems.";
export const metadata: Metadata = { title: "Water Safety and Operations", description: DESC };
export default function Page() {
  return <Library href="/water-safety" table="safety_controls" title="Water Safety and Operations" noun="topics" description={`${DESC} Start with four ideas, then explore each topic.`}
    notice={<Callout title="Prevention-focused">This module explains how contamination and accidents are prevented. It gives no operating values and contains no information on how to defeat a barrier or cause a failure.</Callout>}
    before={() => <section aria-label="Core concepts" className="grid gap-5 lg:grid-cols-2"><SwissCheese /><BowTie /><ProtectionLayers /><HierarchyOfControls /></section>} />;
}
