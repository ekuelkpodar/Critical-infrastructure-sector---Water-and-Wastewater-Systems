import type { Metadata } from "next";
import { Callout } from "@atlas/ui";
import { Library } from "@/components/Library";

export const metadata: Metadata = { title: "Emerging Technologies", description: "Technologies shaping the future of water and wastewater services: digital twins, machine learning, advanced leak detection, real-time sensing, PFAS treatment, potable reuse, resource recovery and more." };
export default function Page() {
  return <Library href="/emerging-tech" table="technologies" title="Emerging Technologies" noun="technologies" filter={(i) => i.category === "Emerging technologies"} facets={[]}
    description="Where water and wastewater services are heading: digital water, advanced treatment, reuse and resource recovery, with what each could change and what still has to be proven."
    notice={<Callout title="Maturity varies">These technologies are at different stages, from commercial to experimental. Profiles describe potential and open questions and are not forecasts or investment advice.</Callout>} />;
}
