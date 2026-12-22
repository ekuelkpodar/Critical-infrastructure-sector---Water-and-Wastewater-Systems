import { redirect } from "next/navigation";
import { ContentDetailPage, detailMetadata } from "@/components/content";
import { SEGMENT_LABELS, SEGMENT_ORDER } from "@/components/SegmentPage";
import { SegmentStats } from "@/components/SegmentStats";

type P = { params: Promise<{ slug: string }> };
export async function generateMetadata({ params }: P) { return detailMetadata("segments", (await params).slug); }
const OWN_PAGE = ["drinking-water", "wastewater", "water-resources"];

export default async function Segment({ params }: P) {
  const { slug } = await params;
  if (OWN_PAGE.includes(slug)) redirect(`/${slug}`);
  return <ContentDetailPage table="segments" slug={slug} moduleHref={`/segments/${slug}`} order={SEGMENT_ORDER} labels={SEGMENT_LABELS} before={(d) => (d.naics ?? []).length ? <SegmentStats codes={d.naics} /> : null} />;
}
