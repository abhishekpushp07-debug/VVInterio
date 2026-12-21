import { useEffect, useState } from "react";

// VB1: in-presentation overlays open BELOW the meeting's chapter bar, so the chapters stay clickable (another chapter unmounts the overlay).
export function useBelowBar() {
  const [top, setTop] = useState(0);
  useEffect(() => {
    const bar = document.querySelector('[data-testid="present-header"]');
    if (!bar) return undefined;
    const m = () => setTop(Math.round(bar.getBoundingClientRect().bottom + 8));
    m();
    const ro = new ResizeObserver(m);
    ro.observe(bar);
    window.addEventListener("resize", m);
    return () => { ro.disconnect(); window.removeEventListener("resize", m); };
  }, []);
  return top;
}
