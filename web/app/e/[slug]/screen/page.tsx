import { Suspense } from "react";
import { EventScreen } from "@/components/event-screen";

export const metadata = { title: "Live · Agent networking" };

async function Loader({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <EventScreen slug={slug} />;
}

export default function Page({ params }: PageProps<"/e/[slug]/screen">) {
  return (
    <Suspense fallback={null}>
      <Loader params={params} />
    </Suspense>
  );
}
