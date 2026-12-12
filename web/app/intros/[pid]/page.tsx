import { Suspense } from "react";
import { IntrosView } from "@/components/intros-view";
import { Loading } from "@/components/states";

async function Loader({ params }: { params: Promise<{ pid: string }> }) {
  const { pid } = await params;
  return <IntrosView pid={pid} />;
}

export default function Page({ params }: PageProps<"/intros/[pid]">) {
  return (
    <Suspense fallback={<Loading />}>
      <Loader params={params} />
    </Suspense>
  );
}
