import Link from "next/link";
import type { Metadata } from "next";
import type { ContentListItem } from "@atlas/types";
import { Callout, Card } from "@atlas/ui";
import { Library } from "@/components/Library";

export const metadata: Metadata = { title: "Operational Technology", description: "How SCADA, PLCs, telemetry, smart metering and treatment process control work alongside business IT in water and wastewater utilities - an educational overview." };

const LAYERS: [string, string, string][] = [
  ["enterprise_it", "Enterprise IT", "Business and engineering systems: billing and customer information, maintenance management, laboratory data, mapping and hydraulic modelling. Priorities are confidentiality and integrity of information."],
  ["cross", "Connecting layer", "Systems that bridge the business and the plant: smart metering, remote access, cloud services and the firewalls that separate the networks."],
  ["ot", "Operational technology (OT)", "Systems that sense and control treatment, pumping and distribution: SCADA, PLCs, RTUs, telemetry, analysers and chemical feed control. Priorities are safety, availability and integrity of control."],
  ["safety", "Safety systems", "Interlocks and protective systems that bring equipment to a safe state. Kept independent of routine control by design."],
];
const COMPARE: [string, string, string][] = [
  ["Main purpose", "Manage information for the business", "Monitor and control a physical process"],
  ["Top priority", "Confidentiality, then integrity and availability", "Safety and availability, then integrity and confidentiality"],
  ["Typical lifetime", "A few years", "Often decades"],
  ["Changes and updates", "Frequent, often automated", "Planned, tested and tied to maintenance windows and management of change"],
  ["Effect of a failure", "Lost or exposed data, interrupted business", "Can affect public health, the environment, equipment and service to customers"],
];

export default function Page() {
  return <Library href="/technology" table="technologies" title="Operational Technology" noun="technologies" filter={(i) => i.category !== "Emerging technologies"}
    description="How SCADA, PLCs, telemetry, smart metering and treatment process control fit together with business IT in water and wastewater utilities."
    facets={[{ key: "category", label: "Category" }, { key: "layer", label: "Layer", values: LAYERS.map(([value, label]) => ({ value, label })) }]}
    notice={<Callout title="A teaching model, not a blueprint">Everything here is generic. The Atlas does not hold network diagrams, device configurations, addresses or connectivity information for any real utility or facility.</Callout>}
    before={(items: ContentListItem[]) => (
      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
        <Card>
          <h2 className="text-base font-semibold">How the layers fit together</h2>
          <p className="mt-1 text-sm text-muted">A simplified reference model. Real utilities vary; the point is the separation of roles.</p>
          <ol className="mt-3 space-y-2">
            {LAYERS.map(([key, label, what], n) => (
              <li key={key} className="rounded-lg border border-line p-3" style={{ borderLeft: `4px solid var(--series-${[1, 7, 3, 8][n]})` }}>
                <h3 className="text-sm font-semibold">{label}</h3>
                <p className="text-sm text-muted">{what}</p>
                <ul className="mt-2 flex flex-wrap gap-1.5">{items.filter((i) => (i as any).layer === key).map((i) => <li key={i.slug}><Link href={i.route} className="rounded-full border border-line bg-surface-2 px-2.5 py-0.5 text-xs font-medium hover:border-accent">{i.name.replace(/\s*\(.+\)$/, "")}</Link></li>)}</ul>
              </li>
            ))}
          </ol>
        </Card>
        <Card>
          <h2 className="text-base font-semibold">IT and OT are different</h2>
          <p className="mt-1 text-sm text-muted">Security practices from office IT cannot be copied unchanged into a treatment plant or pumping station. The differences below explain why.</p>
          <div className="mt-3 overflow-x-auto"><table className="w-full border-collapse text-sm">
            <caption className="sr-only">Comparison of information technology and operational technology</caption>
            <thead><tr className="text-left text-xs text-muted"><th scope="col" className="py-1.5 pr-3 font-semibold"> </th><th scope="col" className="py-1.5 pr-3 font-semibold">IT</th><th scope="col" className="py-1.5 font-semibold">OT</th></tr></thead>
            <tbody>{COMPARE.map(([k, a, b]) => <tr key={k} className="border-t border-line align-top"><th scope="row" className="py-2 pr-3 text-left font-medium">{k}</th><td className="py-2 pr-3 text-muted">{a}</td><td className="py-2 text-muted">{b}</td></tr>)}</tbody>
          </table></div>
          <p className="mt-3 text-sm">Go deeper: <Link className="link" href="/regulations/nist-sp-800-82">NIST SP 800-82</Link> · <Link className="link" href="/academy">courses</Link> · <Link className="link" href="/cyber-defense">defensive controls</Link></p>
        </Card>
      </div>
    )} />;
}
