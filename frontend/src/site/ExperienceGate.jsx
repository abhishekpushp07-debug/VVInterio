import { BASE as API_BASE } from "../lib/api";
import { Component, Suspense, lazy, useEffect, useState } from "react";
import { Route, Routes } from "react-router-dom";
import { mediaReachable, setMediaBase } from "../experience/paths";
import SiteShell from "./SiteShell";
import { NotFound } from "./Pages";

const API = API_BASE;
// Viewer code is fetched only after the release setting resolves to Marine/All
const ExperienceRoutes = lazy(() => import("../experience"));
const HostedTour = lazy(() => import("./HostedTour"));

// Calm branded fallback (error boundary) — never a broken player or a blank screen
export const Prepared = () => <div className="vx-root" data-testid="experience-prepared" style={{ display: "grid", placeItems: "center", textAlign: "center", padding: 32 }}>
  <div style={{ maxWidth: 520 }}><p style={{ letterSpacing: "0.3em", fontSize: 12, textTransform: "uppercase", color: "#955a37", margin: 0 }}>VV Interio · Experience Centre</p>
    <h1 style={{ fontFamily: "var(--vx-serif)", fontWeight: 400, fontSize: 40, margin: "16px 0 8px", color: "#282321" }}>This view is being prepared</h1>
    <p style={{ color: "#5c524b", margin: 0 }}>Please check back soon.</p>
    <a href="/" style={{ display: "inline-flex", minHeight: 44, alignItems: "center", marginTop: 24, color: "#955a37", fontWeight: 600 }} data-testid="experience-prepared-home">Back to VV Interio</a></div></div>;

class Guard extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() { return this.state.failed ? <Prepared /> : this.props.children; }
}

const Missing = () => <Routes><Route element={<SiteShell />}><Route path="*" element={<NotFound />} /></Route></Routes>;

// /experience/* — unavailable until the Owner setting resolves; Off → the normal public 404
export default function ExperienceGate() {
  const [x, setX] = useState(null);
  useEffect(() => {
    fetch(`${API}/api/public/site?lang=en`).then((r) => (r.ok ? r.json() : {})).then((d) => {
      const e = d.experience || {};
      if ("media_base" in e) setMediaBase(e.media_base);
      const mode = ["marine", "all"].includes(e.mode) ? e.mode : "off";
      const tour = /^https:\/\//.test(e.tour_url || "") ? e.tour_url : "";
      // VV's own library first; the hosted tour link is only a fallback when that library can't be reached (or no media base is set)
      if (e.media_base && tour && mode !== "off") mediaReachable().then((ok) => setX({ mode, tour: ok ? "" : tour }));
      else setX({ mode, tour: e.media_base ? "" : tour });
    }).catch(() => setX({ mode: "off" }));
  }, []);
  useEffect(() => {
    const m = document.createElement("meta");
    m.name = "robots"; m.content = "noindex, nofollow";
    document.head.appendChild(m);
    return () => m.remove();
  }, []);
  if (!x) return <div className="min-h-screen" aria-busy="true" data-testid="experience-wait" />;
  if (x.mode === "off") return <Missing />;
  const wait = <div className="min-h-screen" aria-busy="true" data-testid="experience-loading" />;
  if (x.tour) return <Guard><Suspense fallback={wait}><Routes>  {/* TOUR1: empty media base + Hosted tour link → the hosted tour inside the VV page */}
    {["", "marine", "marine/*"].map((p) => <Route key={p} path={p} element={<HostedTour url={x.tour} />} />)}
    <Route path="*" element={<Missing />} /></Routes></Suspense></Guard>;
  return <Guard><Suspense fallback={wait}><ExperienceRoutes availability={x.mode} unavailable={<Missing />} /></Suspense></Guard>;
}
