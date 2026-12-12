import { Suspense } from "react";
import { SpotView } from "@/components/spot-view";
import { Loading } from "@/components/states";

export const metadata = { title: "A spot freed up · Beforehand" };

async function Loader({ params }: { params: Promise<{ offer: string }> }) {
  const { offer } = await params;
  return <SpotView offerId={offer} />;
}

export default function Page({ params }: PageProps<"/spot/[offer]">) {
  return (
    <Suspense fallback={<Loading rows={2} />}>
      <Loader params={params} />
    </Suspense>
  );
}
