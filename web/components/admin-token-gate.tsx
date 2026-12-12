"use client";

import { useState } from "react";
import { setAdminToken } from "@/lib/admin-api";
import { Button } from "@/components/ui";

const field =
  "w-full rounded-lg border border-ink/20 bg-white px-3.5 py-2.5 text-base outline-hidden transition-colors placeholder:text-neutral-500 focus:border-ink focus:ring-1 focus:ring-ink";

/** Asks for the organiser token once. It is kept for this tab only and sent as a header, never in a URL. */
export function AdminTokenGate({ message }: { message?: string }) {
  const [value, setValue] = useState("");
  return (
    <form
      className="max-w-md space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (value.trim()) setAdminToken(value.trim());
      }}
    >
      <label className="block space-y-1.5">
        <span className="text-[15px] font-medium">Organiser token</span>
        <input id="admin-token" type="password" autoComplete="off" className={field} value={value} onChange={(e) => setValue(e.target.value)} />
      </label>
      {message && (
        <p role="alert" className="text-[15px] text-red-700">
          {message}
        </p>
      )}
      <Button type="submit">Open</Button>
      <p className="text-sm text-neutral-600">The token stays in this tab only and is forgotten when you close it.</p>
    </form>
  );
}
