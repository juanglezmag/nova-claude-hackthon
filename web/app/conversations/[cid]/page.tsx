import { Suspense } from "react";
import { ConversationView } from "@/components/conversation-view";
import { Loading } from "@/components/states";

async function Loader({ params }: { params: Promise<{ cid: string }> }) {
  const { cid } = await params;
  return <ConversationView cid={cid} />;
}

export default function Page({ params }: PageProps<"/conversations/[cid]">) {
  return (
    <Suspense fallback={<Loading />}>
      <Loader params={params} />
    </Suspense>
  );
}
