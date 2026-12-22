import type { Metadata } from "next";
import { Callout } from "@atlas/ui";
import { DwNeed, PopulationBySize, PopulationBySource, SystemsByOwner, SystemsBySize, SystemsByType } from "@/components/panels";
import { SegmentPage } from "@/components/SegmentPage";

export const metadata: Metadata = { title: "Drinking Water", description: "How public water systems take water from a source, treat it and deliver it to the tap, with national counts of systems and people served and the investment EPA estimates they need." };

export default function Page() {
  return <SegmentPage slug="drinking-water" href="/drinking-water"
    panels={<><SystemsByType /><SystemsBySize /><PopulationBySize /><PopulationBySource /><SystemsByOwner /><DwNeed /></>}
    callout={<Callout title="Reading these figures">Counts come from the federal Safe Drinking Water Information System as reported by state, territorial and tribal primacy agencies, and are added up by the Atlas to state and national totals. Individual systems are never listed. Population figures are what systems report and count some people more than once. Violations and water quality results are not loaded.</Callout>}
    links={[["/lifecycle?view=drinking-water", "Interactive diagram: from source to tap"], ["/graph?path=source-to-tap", "Guided path in the knowledge graph"], ["/academy/drinking-water-treatment-basics", "Course: Drinking water treatment basics"], ["/substances", "Contaminants and treatment chemicals"], ["/atlas?metric=pws-active-systems&entity=pws:cws", "Community water systems by state"], ["/regulations", "Safe Drinking Water Act rules and their status"]]} />;
}
