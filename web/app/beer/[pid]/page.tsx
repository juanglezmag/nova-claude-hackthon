import { Suspense } from "react";
import { BeerView } from "@/components/beer-view";
import { Loading } from "@/components/states";

async function Loader({ params }: { params: Promise<{ pid: string }> }) {
  const { pid } = await params;
  return <BeerView pid={pid} />;
}

export default function Page({ params }: PageProps<"/beer/[pid]">) {
  return (
    <Suspense fallback={<Loading shape="cards" />}>
      <Loader params={params} />
    </Suspense>
  );
}
