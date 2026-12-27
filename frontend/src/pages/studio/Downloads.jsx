import { useEffect, useState } from "react";
import { Download, Github, Package } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";

const mb = (b) => `${(b / 1048576).toFixed(2)} MB`;
const day = (iso) => new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });

async function fetchZip(version, setBusy) {
  setBusy(version);
  try {
    const r = await api.get(`/pkg1/builds/${encodeURIComponent(version)}/download`, { responseType: "blob", timeout: 120000 });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(r.data);
    a.download = `vv-presentation-module-${version}.zip`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  } catch (e) {
    toast.error(errMsg(e, "Could not download the package"));
  } finally {
    setBusy(null);
  }
}

function BuildRow({ b, busy, setBusy, older }) {
  return (
    <li data-testid={`pkg-build-${b.version}`} className="rounded-2xl border border-border bg-card p-5 flex flex-wrap items-center gap-x-8 gap-y-3">
      <div className="min-w-[16rem]">
        <p className="font-serif text-xl" data-testid="pkg-build-version">{b.version}</p>
        <p className="text-sm text-muted-foreground" data-testid="pkg-build-meta">
          {day(b.created_at)} · {mb(b.bytes)} · commit <span className="font-mono">{b.commit}</span> · {b.files} files
        </p>
        {b.github?.url ? (
          <a data-testid="pkg-build-github" href={b.github.url} target="_blank" rel="noreferrer" className="mt-1 inline-flex items-center gap-1.5 text-sm text-[color:var(--brass)] hover:underline">
            <Github className="h-4 w-4" /> GitHub: {b.github.url.replace("https://", "")}
          </a>
        ) : (
          <p data-testid="pkg-build-github-pending" className="mt-1 text-sm text-muted-foreground inline-flex items-center gap-1.5"><Github className="h-4 w-4" /> GitHub: {older ? "not pushed (older version)" : "not pushed yet"}</p>
        )}
      </div>
      <button data-testid="pkg-build-download" disabled={!!busy} onClick={() => fetchZip(b.version, setBusy)}
        className="ml-auto inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50">
        <Download className="h-4 w-4" /> {busy === b.version ? "Downloading…" : "Download"}
      </button>
    </li>
  );
}

export default function Downloads() {
  const [builds, setBuilds] = useState(null);
  const [busy, setBusy] = useState(null);
  useEffect(() => {
    api.get("/pkg1/builds").then((r) => setBuilds(r.data.builds)).catch((e) => { setBuilds([]); toast.error(errMsg(e, "Could not load downloads")); });
  }, []);
  return (
    <div data-testid="studio-downloads-page" className="mx-auto max-w-4xl px-6 py-10">
      <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Studio</p>
      <h1 className="mt-1 font-serif text-4xl">Downloads</h1>
      <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
        The presentation module packaged for an outside developer: concept book, code and API contract. No images, fonts, data or keys.
      </p>
      <div className="mt-8 flex items-center gap-2 text-sm font-semibold"><Package className="h-4 w-4" /> vv-presentation-module</div>
      {builds === null ? <p className="mt-4 text-sm text-muted-foreground">Loading…</p> : builds.length === 0 ? (
        <p data-testid="pkg-builds-empty" className="mt-4 text-sm text-muted-foreground">No package has been built yet.</p>
      ) : (
        <ul className="mt-4 space-y-3" data-testid="pkg-builds-list">
          {builds.map((b, i) => <BuildRow key={b.version} b={b} busy={busy} setBusy={setBusy} older={builds.slice(0, i).some((x) => x.github?.url)} />)}
        </ul>
      )}
    </div>
  );
}
