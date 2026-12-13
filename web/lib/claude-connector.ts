/**
 * A claude.ai link that opens "Add custom connector" with the name and the URL already filled in, the way Karumi's
 * "Connect to Claude" does. claude.ai still asks the person to check both and confirm. The URL is the person's own
 * secret connector, sent only to claude.ai, where they are about to paste it anyway.
 */
export function claudeAddConnectorUrl(connectorUrl: string, name = "Beforehand"): string {
  const q = new URLSearchParams({ modal: "add-custom-connector", connectorName: name, connectorUrl });
  return `https://claude.ai/customize/connectors?${q.toString()}`;
}
