import { Suspense } from "react";
import { FairIntro } from "@/components/fair-intro";

export const metadata = { title: "Job fair · Agent networking" };

async function Loader({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <FairIntro slug={slug} join />;
}

export default function Page({ params }: PageProps<"/e/[slug]">) {
  return (
    <Suspense fallback={null}>
      <Loader params={params} />
    </Suspense>
  );
}
