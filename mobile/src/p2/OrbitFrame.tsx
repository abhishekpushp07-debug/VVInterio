import { forwardRef, useImperativeHandle, useRef } from "react";
import { WebView } from "react-native-webview";

import { orbitHtml } from "./orbitHtml";

export type OrbitHandle = { reset: () => void };
export const OrbitFrame = forwardRef<OrbitHandle, { url: string; auth: string; onState: (m: "load" | "error") => void; testID: string }>(({ url, auth, onState, testID }, ref) => {
  const web = useRef<any>(null);
  useImperativeHandle(ref, () => ({ reset: () => web.current?.postMessage("reset") }));
  const Web = WebView as any;
  return <Web ref={web} testID={testID} source={{ html: orbitHtml(url, auth), baseUrl: "https://localhost/" }} originWhitelist={["*"]} javaScriptEnabled
    style={{ flex: 1, backgroundColor: "#EFEAE2" }} onMessage={(e: any) => { const m = e.nativeEvent.data; if (m === "load" || m === "error") onState(m); }} onError={() => onState("error")} />;
});
OrbitFrame.displayName = "OrbitFrame";
