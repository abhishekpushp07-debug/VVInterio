// Expo web preview: the same page in a sandboxed srcdoc frame (react-native-webview has no web build).
import { createElement, forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import { View } from "react-native";

import { orbitHtml } from "./orbitHtml";

export type OrbitHandle = { reset: () => void };
export const OrbitFrame = forwardRef<OrbitHandle, { url: string; auth: string; onState: (m: "load" | "error") => void; testID: string }>(({ url, auth, onState, testID }, ref) => {
  const frame = useRef<HTMLIFrameElement | null>(null);
  useImperativeHandle(ref, () => ({ reset: () => frame.current?.contentWindow?.postMessage({ orbit: "reset" }, "*") }));
  useEffect(() => {
    const on = (e: MessageEvent) => { if (e.source === frame.current?.contentWindow && (e.data?.orbit === "load" || e.data?.orbit === "error")) onState(e.data.orbit); };
    window.addEventListener("message", on);
    return () => window.removeEventListener("message", on);
  }, [onState]);
  return <View style={{ flex: 1 }} testID={testID}>{createElement("iframe", { ref: frame, srcDoc: orbitHtml(url, auth), title: "3D plan", sandbox: "allow-scripts allow-same-origin", style: { border: 0, width: "100%", height: "100%" } })}</View>;
});
OrbitFrame.displayName = "OrbitFrame";
