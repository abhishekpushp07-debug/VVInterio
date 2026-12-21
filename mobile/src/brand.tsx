// LIVE2: the VV Interio logo from the public brand endpoints (components/BrandLogo.jsx). The logo has a black background,
// so it always sits in a dark rounded badge and is never stretched (contentFit "contain" at its own aspect ratio).
// Small places get the square mark instead, so the tagline is never unreadably small.
import { Image } from "expo-image";
import { useEffect, useState } from "react";
import { View } from "react-native";

import { BASE } from "@/src/api";

let cached: any = null;
const waiters = new Set<(b: any) => void>();
let asked = false;

export function useBrand() {
  const [b, setB] = useState<any>(cached);
  useEffect(() => {
    if (cached) return undefined;
    waiters.add(setB);
    if (!asked) {
      asked = true;
      fetch(`${BASE}/api/public/brand`).then((r) => r.json()).then((j) => { cached = j; waiters.forEach((f) => f(j)); }).catch(() => { asked = false; });
    }
    return () => { waiters.delete(setB); };
  }, []);
  return b;
}

const ver = (b: any) => encodeURIComponent(b?.logo?.dark?.version || "vv");

export function BrandMark({ size = 36, testID = "brand-mark" }: { size?: number; testID?: string }) {
  const b = useBrand();
  return <View style={{ width: size, height: size, borderRadius: Math.round(size * 0.28), backgroundColor: "#000000", overflow: "hidden" }} testID={testID}>
    <Image source={{ uri: `${BASE}/api/public/brand/mark?v=${ver(b)}` }} style={{ width: "100%", height: "100%" }} contentFit="contain" accessibilityLabel={b?.studio_name || "VV Interio"} testID={`${testID}-img`} />
  </View>;
}

export function BrandLogo({ height = 96, testID = "brand-logo" }: { height?: number; testID?: string }) {
  const b = useBrand();
  const [ratio, setRatio] = useState(1.5);  // the logo's own width / height once loaded (1599 × 1066 today)
  if (height < 56) return <BrandMark size={height} testID={testID} />;
  return <View style={{ height, width: Math.round(height * ratio), maxWidth: "100%", borderRadius: 20, backgroundColor: "#000000", overflow: "hidden", alignSelf: "flex-start" }} testID={testID}>
    <Image source={{ uri: `${BASE}/api/public/brand/logo/dark?v=${ver(b)}` }} style={{ width: "100%", height: "100%" }} contentFit="contain"
      onLoad={(e) => { const { width, height: h } = e.source; if (width && h) setRatio(width / h); }} accessibilityLabel={b?.studio_name || "VV Interio"} testID={`${testID}-img`} />
  </View>;
}
