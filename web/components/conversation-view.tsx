"use client";

import { useCallback } from "react";
import { useLoad } from "@/lib/use-load";
import { getConversation } from "@/lib/api";
import { useMyProfileId } from "@/lib/my-profile";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { Empty, ErrorBox, Loading } from "@/components/states";

export function ConversationView({ cid }: { cid: string }) {
  const fetchConv = useCallback(() => getConversation(cid), [cid]);
  const { data: conv, error, retry } = useLoad(fetchConv, "Could not load the conversation.");
  const myId = useMyProfileId();
  const { byId } = useAttendees();

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!conv) return <Loading label="Loading conversation…" />;

  const label = (id: string) => (id === myId ? "Your agent" : `${nameOf(byId, id)}'s agent`);

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="space-y-1">
        <button onClick={() => history.back()} className="text-sm text-zinc-600 underline underline-offset-2">
          Back
        </button>
        <h1 className="text-2xl font-semibold tracking-tight">
          {nameOf(byId, conv.a_id)} and {nameOf(byId, conv.b_id)}
        </h1>
        <p className="text-sm text-zinc-600">
          Full conversation between the two agents{conv.model ? `, model ${conv.model}` : ""}.
        </p>
      </div>
      {conv.turns.length === 0 ? (
        <Empty>This conversation has no messages.</Empty>
      ) : (
        <ol className="space-y-3">
          {conv.turns.map((t, i) => {
            const a = t.speaker === conv.a_id;
            return (
              <li key={i} className={`flex ${a ? "justify-end" : "justify-start"}`}>
                <div className={`max-w-[85%] rounded-md px-3 py-2 text-sm ${a ? "bg-zinc-900 text-white" : "border border-zinc-200 bg-white"}`}>
                  <p className={`text-xs ${a ? "text-zinc-300" : "text-zinc-500"}`}>{label(t.speaker)}</p>
                  <p className="whitespace-pre-wrap">{t.text}</p>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
