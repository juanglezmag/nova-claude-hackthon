import { Suspense } from "react";
import { RunView } from "@/components/run-view";
import { Loading } from "@/components/states";

/** /run/<pid> follows the profile's latest run; /run/<pid>?new=1 starts a new one. */
async function Loader({ params, searchParams }: { params: Promise<{ pid: string }>; searchParams: Promise<{ new?: string }> }) {
  const { pid } = await params;
  const { new: fresh } = await searchParams;
  return <RunView pid={pid} fresh={fresh === "1"} />;
}

export default function Page({ params, searchParams }: PageProps<"/run/[pid]">) {
  return (
    <Suspense fallback={<Loading />}>
      <Loader params={params} searchParams={searchParams as Promise<{ new?: string }>} />
    </Suspense>
  );
}
