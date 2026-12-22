import type { Metadata } from "next";
import { PageHeader } from "@/components/PageHeader";
import { Assistant } from "./Assistant";

export const metadata: Metadata = { title: "Water Intelligence Assistant", description: "Ask questions about the Water and Wastewater Systems Sector and get answers grounded in, and cited to, published Atlas content." };
export default function Page() {
  return (
    <div>
      <PageHeader title="Water Intelligence Assistant" crumbs={[{ href: "/", label: "Home" }, { label: "Assistant" }]} actions={false}
        description="Ask a question in plain language. Answers come only from published Atlas content and show the passages and sources they rely on." />
      <Assistant />
    </div>
  );
}
