// Walkthrough pages (chatgpt.site, Pearl, Marine, Matterport) and YouTube films open in an
// in-app web view: no address bar, no new tab, never a popup (same rules as the web TourFrame sandbox).
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { WebView } from "react-native-webview";

export function WebFrame({ src, testID, onLoad, onError }: { src: string; title: string; testID: string; onLoad?: () => void; onError?: () => void }) {
  return (
    <WebView
      testID={testID}
      source={{ uri: src }}
      style={styles.web}
      originWhitelist={["https://*"]}
      javaScriptEnabled
      domStorageEnabled
      allowsFullscreenVideo
      allowsInlineMediaPlayback
      mediaPlaybackRequiresUserAction={false}
      setSupportMultipleWindows={false}
      startInLoadingState
      onLoadEnd={onLoad}
      onError={onError}
      onHttpError={(e) => { if (e.nativeEvent.statusCode >= 400) onError?.(); }}
      renderLoading={() => <View style={styles.loading}><ActivityIndicator color="#1F74B3" /></View>}
    />
  );
}

const styles = StyleSheet.create({
  web: { flex: 1, backgroundColor: "#F3F1EC" },
  loading: { ...StyleSheet.absoluteFill, alignItems: "center", justifyContent: "center" },
});
