// Expo web preview only: react-native-webview has no web build, so the preview uses a sandboxed frame
// (same sandbox / allow lists as frontend/src/components/fm1/Walkthrough.jsx). Phones use WebFrame.tsx.
import { createElement } from "react";
import { View } from "react-native";

export function WebFrame({ src, title, testID, onLoad, onError }: { src: string; title: string; testID: string; onLoad?: () => void; onError?: () => void }) {
  return (
    <View style={{ flex: 1, backgroundColor: "#F3F1EC" }} testID={testID}>
      {createElement("iframe", {
        src, title, onLoad, onError, allowFullScreen: true, referrerPolicy: "no-referrer",
        sandbox: "allow-scripts allow-same-origin allow-downloads",
        allow: "fullscreen; gyroscope; accelerometer; xr-spatial-tracking; autoplay; encrypted-media",
        style: { border: 0, width: "100%", height: "100%" },
      })}
    </View>
  );
}
