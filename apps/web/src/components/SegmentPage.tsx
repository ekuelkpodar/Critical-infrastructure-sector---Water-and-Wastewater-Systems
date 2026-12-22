import Link from "next/link";
import { notFound } from "next/navigation";
import type { ReactNode } from "react";
import { Card, SourceList } from "@atlas/ui";
import { DetailSections, RecordMeta, RelatedPanel, getDetail } from "@/components/content";
import { PageHeader, crumbsFor } from "@/components/PageHeader";
import { SegmentStats } from "@/components/SegmentStats";

export const SEGMENT_ORDER = ["what_it_is", "why_it_matters", "major_product_families", "value_chain", "key_uses", "trends", "sustainability"];
/** Headings for the shared segment schema, worded for water systems. */
export const SEGMENT_LABELS: Record<string, string> = { major_product_families: "Main components", value_chain: "How it works, step by step", key_uses: "Who it serves", trends: "Trends and pressures", sustainability: "Sustainability and resilience" };

/** A top-level water system page: published segment narrative, live statistics panels and onward links. */
export async function SegmentPage({ slug, href, badges, panels, callout, links }: { slug: string; href: string; badges?: ReactNode; panels?: ReactNode; callout?: ReactNode; links: [href: string, label: string][] }) {
  const d = await getDetail("segments", slug);
  if (!d) notFound();
  return (
    <article className="space-y-6">
      <PageHeader title={d.name} description={d.summary} crumbs={crumbsFor(href)} badges={<><RecordMeta d={d} />{badges}</>} />
      {(d.naics ?? []).length > 0 && <SegmentStats codes={d.naics ?? []} />}
      {panels && <section aria-label="Statistics" className="grid gap-5 xl:grid-cols-2">{panels}</section>}
      {callout}
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0 space-y-5">
          <Card><DetailSections details={d.details} order={SEGMENT_ORDER} labels={SEGMENT_LABELS} /></Card>
          <RelatedPanel related={d.related} graphKey={d.key} />
        </div>
        <aside className="space-y-4">
          <Card>
            <h2 className="mb-2 text-base font-semibold">Keep exploring</h2>
            <ul className="space-y-1.5 text-sm">{links.map(([h, t]) => <li key={h}><Link className="link" href={h}>{t}</Link></li>)}</ul>
          </Card>
          <Card><SourceList sources={d.sources} /></Card>
        </aside>
      </div>
    </article>
  );
}
