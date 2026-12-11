import { Suspense } from "react";
import { ResultsView } from "@/components/results-view";
import { Loading } from "@/components/states";

async function Loader({ params }: { params: Promise<{ pid: string }> }) {
  const { pid } = await params;
  return <ResultsView pid={pid} />;
}

export default function Page({ params }: PageProps<"/results/[pid]">) {
  return (
    <Suspense fallback={<Loading />}>
      <Loader params={params} />
    </Suspense>
  );
}
