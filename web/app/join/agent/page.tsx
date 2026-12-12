import { ConnectAgent } from "@/components/connect-agent";
import { InstinctLink } from "@/components/connect-instinct";
import { hasInstinctIcon } from "@/lib/instinct-icon";

export default function Page() {
  return (
    <div className="space-y-8">
      <ConnectAgent />
      <div className="max-w-xl space-y-2 border-t border-ink/10 pt-6">
        <p className="text-[15px] text-neutral-600">Use Instinct on WhatsApp? No connector needed.</p>
        <InstinctLink icon={hasInstinctIcon()} />
      </div>
    </div>
  );
}
