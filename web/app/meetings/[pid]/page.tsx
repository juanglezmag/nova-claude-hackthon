import { Suspense } from "react";
import { MeetingsView } from "@/components/meetings-view";
import { Loading } from "@/components/states";

async function Loader({ params }: { params: Promise<{ pid: string }> }) {
  const { pid } = await params;
  return <MeetingsView pid={pid} />;
}

export default function Page({ params }: PageProps<"/meetings/[pid]">) {
  return (
    <Suspense fallback={<Loading />}>
      <Loader params={params} />
    </Suspense>
  );
}
