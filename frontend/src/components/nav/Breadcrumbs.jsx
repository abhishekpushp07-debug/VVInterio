import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ChevronRight } from "lucide-react";
import { api } from "../../lib/api";

const DETAIL = /^\/(masters|societies|flat-types|families|leads|projects|estimates|packages|layouts|sites|library\/item|woa\/item|indesign\/recipes|design-studio\/design)\/[^/]+/;

export function Breadcrumbs() {
  const loc = useLocation();
  const [c, setC] = useState([]);
  useEffect(() => {
    if (loc.pathname === "/masters/flat-types") { setC([{ label: "Masters", to: "/masters" }, { label: "Flat-type library" }]); return; }  // MAS1
    if (!DETAIL.test(loc.pathname)) { setC([]); return; }
    let live = true;
    api.get("/nav/crumbs", { params: { path: loc.pathname } }).then((r) => live && setC(r.data.crumbs)).catch(() => live && setC([]));
    return () => { live = false; };
  }, [loc.pathname]);
  if (!c.length) return null;
  return (
    <nav aria-label="Breadcrumb" className="min-w-0 flex-1" data-testid="breadcrumbs">
      <ol className="flex flex-wrap items-center gap-1 text-[13px] text-ink/60">
        {c.map((x, i) => <li key={`${x.label}-${i}`} className="flex min-w-0 items-center gap-1">
          {i > 0 && <ChevronRight className="h-3.5 w-3.5 shrink-0 text-ink/35" />}
          {x.to && i < c.length - 1 ? <Link to={x.to} className="truncate font-medium text-[#17628D] hover:underline" data-testid={`crumb-${i}`}>{x.label}</Link>
            : <span className="truncate font-semibold text-ink" data-testid={`crumb-${i}`} aria-current="page">{x.label}</span>}
        </li>)}
      </ol>
    </nav>
  );
}
