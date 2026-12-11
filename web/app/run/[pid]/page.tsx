import { Suspense } from "react";
import { RunView } from "@/components/run-view";
import { Loading } from "@/components/states";

async function Loader({ params }: { params: Promise<{ pid: string }> }) {
  const { pid } = await params;
  return <RunView pid={pid} />;
}

export default function Page({ params }: PageProps<"/run/[pid]">) {
  return (
    <Suspense fallback={<Loading />}>
      <Loader params={params} />
    </Suspense>
  );
}
