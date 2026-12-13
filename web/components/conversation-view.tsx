"use client";

import { useCallback } from "react";
import { getConversation } from "@/lib/api";
import { useLoad } from "@/lib/use-load";
import { useMyProfileId } from "@/lib/my-profile";
import { nameOf, useAttendees } from "@/lib/use-attendees";
import { Empty, ErrorBox, Loading } from "@/components/states";
import { Avatar, PageTitle } from "@/components/ui";

export function ConversationView({ cid }: { cid: string }) {
  const fetchConv = useCallback(() => getConversation(cid), [cid]);
  const { data: conv, error, retry } = useLoad(fetchConv, "Could not load the conversation.");
  const myId = useMyProfileId();
  const { byId } = useAttendees();

  if (error) return <ErrorBox message={error} onRetry={retry} />;
  if (!conv) return <Loading label="Loading conversation…" />;

  const a = nameOf(byId, conv.a_id);
  const b = nameOf(byId, conv.b_id);
  const who = (id: string) => (id === myId ? "Your agent" : `${nameOf(byId, id)}'s agent`);

  return (
    <div className="space-y-8 lg:grid lg:grid-cols-[minmax(0,24rem)_minmax(0,1fr)] lg:items-start lg:gap-x-16 lg:space-y-0">
      <div className="space-y-8 lg:sticky lg:top-24">
      <button onClick={() => history.back()} className="min-h-11 text-[15px] text-neutral-500 hover:text-ink">
        ← Back
      </button>
      <div className="flex min-w-0 items-center gap-4">
        <div className="flex shrink-0 -space-x-2">
          <Avatar name={a} you={conv.a_id === myId} />
          <Avatar name={b} you={conv.b_id === myId} />
        </div>
        <PageTitle title={`${a} and ${b}`} />
      </div>
      <p className="-mt-4 text-[15px] text-neutral-600">
        The full conversation between their two agents, word for word.
      </p>
      </div>

      {conv.turns.length === 0 ? (
        <Empty>This conversation has no messages.</Empty>
      ) : (
        <ol className="divide-y divide-line border-y border-line">
          {conv.turns.map((t, i) => (
            <li key={i} className="grid gap-1 py-4 sm:grid-cols-[10rem_minmax(0,1fr)] sm:gap-6">
              <p className="flex items-center gap-1.5 text-sm font-medium text-neutral-500">
                <span aria-hidden className={`h-1.5 w-1.5 rounded-full ${t.speaker === conv.a_id ? "bg-ink" : "border border-ink/40"}`} />
                {who(t.speaker)}
              </p>
              <p className="max-w-[80ch] whitespace-pre-wrap break-words text-[16px] leading-relaxed">{t.text}</p>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
