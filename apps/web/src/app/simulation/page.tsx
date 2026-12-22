import type { Metadata } from "next";
import { Suspense } from "react";
import { Loading, SyntheticBadge } from "@atlas/ui";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { SimulationLab } from "./SimulationLab";

export const metadata: Metadata = { title: "Simulation Laboratory", description: "Run synthetic, educational simulations of treatment outages, treatment-chemical inventory, network redundancy and repair recovery on fictional water systems." };
export default function Page() {
  return (
    <div>
      <PageHeader title="Simulation Laboratory" crumbs={crumbsFor("/simulation")} badges={<SyntheticBadge label="All models and results are synthetic" />}
        description="Experiment with resilience ideas on fictional water systems. Change the assumptions, run the model, compare scenarios and see which defensive levers matter most." />
      <Suspense fallback={<Loading label="Loading models" />}><SimulationLab /></Suspense>
    </div>
  );
}
