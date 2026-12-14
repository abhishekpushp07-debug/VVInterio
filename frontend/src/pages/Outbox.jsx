import { useEffect, useState } from "react";
import { api, errMsg } from "../lib/api";
import { Chip, Empty, PageHead } from "../components/glass";
import { Denied } from "./People";

export default function Outbox() {
  const [d, setD] = useState(null);
  const [denied, setDenied] = useState("");
  useEffect(() => { api.get("/outbox").then((r) => setD(r.data)).catch((e) => setDenied(errMsg(e))); }, []);
  if (denied) return <><PageHead eyebrow="Owner" title="Test outbox" /><Denied message={denied} testid="outbox-denied" /></>;
  return (
    <div>
      <PageHead eyebrow="Outbound email & SMS are disabled" title="Test outbox" testid="outbox-title">
        <Chip tone="brass" data-testid="outbox-disabled-chip">Nothing leaves the studio</Chip>
      </PageHead>
      {d && !d.messages.length && <Empty title="No messages yet" testid="outbox-empty" />}
      <div className="space-y-3" data-testid="outbox-list">
        {d?.messages.map((m) => (
          <div key={m.id} className="rounded-2xl border border-sand bg-white/55 p-5" data-testid={`outbox-msg-${m.id}`}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="font-semibold text-forest">{m.subject}</div>
              <div className="text-xs text-ink/50">{m.created_label}</div>
            </div>
            <div className="mt-1 text-xs text-ink/55">{m.channel} → {m.to} · {m.status}</div>
            <p className="mt-3 text-sm text-ink/75">{m.body}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
