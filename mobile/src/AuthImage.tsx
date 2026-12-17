// Staff media (/api/media/...) needs the session; native sends the Bearer header with the
// request, web fetches the bytes with the header and shows a blob URL. Public URLs pass through.
import { Image, type ImageStyle } from "expo-image";
import { useEffect, useState } from "react";
import { Platform, StyleProp } from "react-native";

import { authHeaders, BASE } from "@/src/api";

const needsAuth = (u: string) => u.startsWith(`${BASE}/api/media/`) || u.startsWith(`${BASE}/api/cus/`);

function useWebBlob(uri: string | null) {
  const [src, setSrc] = useState<string | null>(null);
  useEffect(() => {
    if (!uri || Platform.OS !== "web" || !needsAuth(uri)) return undefined;
    let url: string | null = null;
    let live = true;
    fetch(uri, { headers: authHeaders() })
      .then((r) => (r.ok ? r.blob() : null))
      .then((b) => { if (b && live) { url = URL.createObjectURL(b); setSrc(url); } })
      .catch(() => {});
    return () => { live = false; if (url) URL.revokeObjectURL(url); };
  }, [uri]);
  return src;
}

export function AuthImage({ uri, style, testID, alt, fit = "cover" }: { uri: string | null; style: StyleProp<ImageStyle>; testID?: string; alt?: string; fit?: "cover" | "contain" }) {
  const blob = useWebBlob(uri);
  const web = Platform.OS === "web" && uri && needsAuth(uri);
  const source = !uri ? null : web ? (blob ? { uri: blob } : null) : needsAuth(uri) ? { uri, headers: authHeaders() } : { uri };
  return <Image testID={testID} source={source} style={style} contentFit={fit} accessibilityLabel={alt} transition={200} />;
}
