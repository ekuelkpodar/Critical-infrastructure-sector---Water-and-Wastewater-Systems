import type { Metadata } from "next";
import { Callout } from "@atlas/ui";
import { EntityBars, WithdrawalsByUse } from "@/components/panels";
import { SegmentPage } from "@/components/SegmentPage";

export const metadata: Metadata = { title: "Water Resources", description: "The rivers, lakes, reservoirs and aquifers that supply the nation's water, who withdraws from them and how much." };

export default function Page() {
  return <SegmentPage slug="water-resources" href="/water-resources"
    panels={<><WithdrawalsByUse />
      <EntityBars qs="dataset=usgs-water-use-2015&metric=water-withdrawals-by-source" unit="million gallons per day" heading="Surface water and ground water" picks={[["source:surface-water", "Surface water"], ["source:groundwater", "Ground water"]]}
        sub="Fresh and saline withdrawals for all uses, by source, million gallons per day" chartTitle="Water withdrawals by source, United States" /></>}
    callout={<Callout title="Reading these figures">USGS estimates are for 2015, the latest compilation covering every category of use. Withdrawals are not the same as consumption, and they say nothing about streamflow, reservoir storage, drought or the condition of water bodies, none of which is loaded.</Callout>}
    links={[["/lifecycle?view=urban-water-cycle", "Interactive diagram: the urban water cycle"], ["/consumption", "Water Consumption: every water-use indicator"], ["/academy/source-water-and-watersheds", "Course: Source water and watersheds"], ["/raw-materials", "Source waters and critical inputs"], ["/atlas?metric=water-withdrawals&entity=use:total", "Withdrawals by state"], ["/cross-sector", "Water, energy and food: cross-sector dependencies"]]} />;
}
