import { Suspense } from "react";
import { InterviewView } from "@/components/interview-view";
import { Loading } from "@/components/states";

async function Loader({ params }: { params: Promise<{ pid: string }> }) {
  const { pid } = await params;
  return <InterviewView pid={pid} />;
}

export default function Page({ params }: PageProps<"/interview/[pid]">) {
  return (
    <Suspense fallback={<Loading rows={2} />}>
      <Loader params={params} />
    </Suspense>
  );
}
