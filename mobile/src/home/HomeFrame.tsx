// HOME H5 — the host-page WebView (iOS / Android). See connect.ts for the key rule.
import type React from "react";
import { forwardRef, useImperativeHandle, useRef } from "react";
import { Linking, StyleSheet } from "react-native";
import { WebView, type WebViewProps } from "react-native-webview";
import type { ShouldStartLoadRequest, WebViewMessageEvent } from "react-native-webview/lib/WebViewTypes";

import { BASE } from "@/src/api";

// typed as a plain component: the class overloads resolve to `never` with a ref in this TS setup
const WV = WebView as unknown as React.ComponentType<WebViewProps & { ref?: React.Ref<WebView> }>;

export type FrameHandle = { send: (m: object) => void };
type Props = { html: string; onRaw: (raw: string) => void; testID: string };

export const HomeFrame = forwardRef<FrameHandle, Props>(function HomeFrame({ html, onRaw, testID }, ref) {
  const web = useRef<WebView>(null);
  useImperativeHandle(ref, () => ({ send: (m) => web.current?.injectJavaScript(`window.__vvSend&&window.__vvSend(${JSON.stringify(m)});true;`) }), []);
  return <WV ref={web} testID={testID} source={{ html, baseUrl: `${BASE}/` }} style={styles.web}
    originWhitelist={["*"]} javaScriptEnabled domStorageEnabled thirdPartyCookiesEnabled sharedCookiesEnabled
    allowsInlineMediaPlayback mediaPlaybackRequiresUserAction={false} allowsFullscreenVideo setSupportMultipleWindows={false}
    bounces={false} overScrollMode="never" scrollEnabled={false} allowsBackForwardNavigationGestures={false}
    onMessage={(e: WebViewMessageEvent) => onRaw(e.nativeEvent.data)}
    // the host page stays the top page: frames may load anything; a top-level jump away opens in the phone's browser
    onShouldStartLoadWithRequest={(r: ShouldStartLoadRequest) => {
      if (r.isTopFrame === false || r.url === "about:blank" || r.url.startsWith(`${BASE}/`) || r.url.startsWith("data:")) return true;
      if (/^https:\/\//.test(r.url)) Linking.openURL(r.url).catch(() => {});
      return false;
    }} />;
});

const styles = StyleSheet.create({ web: { flex: 1, backgroundColor: "#FCFBF8" } });
