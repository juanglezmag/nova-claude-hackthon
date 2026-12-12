import { ConnectInstinct } from "@/components/connect-instinct";
import { hasInstinctIcon } from "@/lib/instinct-icon";

export default function Page() {
  return <ConnectInstinct icon={hasInstinctIcon()} />;
}
