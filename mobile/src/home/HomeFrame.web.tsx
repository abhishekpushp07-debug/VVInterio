// HOME H5 — Expo web preview: the same host page in a same-origin srcdoc frame (react-native-webview has no web build).
// The host page posts {vvhost:1, data} to us; we read it only from that frame. We send {vvapp: msg} back the same way.
import { createElement, forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import { View } from "react-native";

export type FrameHandle = { send: (m: object) => void };
type Props = { html: string; onRaw: (raw: string) => void; testID: string };

export const HomeFrame = forwardRef<FrameHandle, Props>(function HomeFrame({ html, onRaw, testID }, ref) {
  const el = useRef<HTMLIFrameElement | null>(null);
  const cb = useRef(onRaw);
  cb.current = onRaw;
  useImperativeHandle(ref, () => ({ send: (m) => el.current?.contentWindow?.postMessage({ vvapp: m }, "*") }), []);
  useEffect(() => {
    const on = (e: MessageEvent) => { if (el.current && e.source === el.current.contentWindow && e.data && e.data.vvhost === 1 && typeof e.data.data === "string") cb.current(e.data.data); };
    window.addEventListener("message", on);
    return () => window.removeEventListener("message", on);
  }, []);
  return <View style={{ flex: 1, backgroundColor: "#FCFBF8" }} testID={testID}>
    {createElement("iframe", { ref: el, srcDoc: html, title: "Home host", "data-testid": "home-host", style: { border: 0, width: "100%", height: "100%", display: "block" } })}
  </View>;
});
