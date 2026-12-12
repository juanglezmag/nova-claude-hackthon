import { Suspense } from "react";
import { ReadyView } from "@/components/ready-view";
import { Loading } from "@/components/states";

export const metadata = { title: "Your agent · Agent networking" };

async function Loader({ params, searchParams }: { params: Promise<{ pid: string }>; searchParams: Promise<{ name?: string }> }) {
  const { pid } = await params;
  const { name } = await searchParams;
  return <ReadyView pid={pid} name={(name ?? "").slice(0, 80)} />;
}

export default function Page({ params, searchParams }: PageProps<"/ready/[pid]">) {
  return (
    <Suspense fallback={<Loading rows={2} />}>
      <Loader params={params} searchParams={searchParams as Promise<{ name?: string }>} />
    </Suspense>
  );
}
