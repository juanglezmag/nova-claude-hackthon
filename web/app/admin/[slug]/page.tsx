import { Suspense } from "react";
import { AdminEventView } from "@/components/admin-event-view";
import { Loading } from "@/components/states";

async function Loader({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <AdminEventView slug={slug} />;
}

export default function Page({ params }: PageProps<"/admin/[slug]">) {
  return (
    <Suspense fallback={<Loading />}>
      <Loader params={params} />
    </Suspense>
  );
}
