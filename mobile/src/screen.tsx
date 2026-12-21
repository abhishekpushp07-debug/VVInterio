import NetInfo from "@react-native-community/netinfo";
import { router } from "expo-router";
import { useEffect, useState, type PropsWithChildren, type ReactNode } from "react";
import { Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { OFFLINE } from "@/src/api";
import { BrandMark } from "@/src/brand";
import { makeStyles } from "@/src/theme";
import { Banner, F, IconBtn } from "@/src/ui";

export function useOnline() {
  const [online, setOnline] = useState(true);
  useEffect(() => NetInfo.addEventListener((s) => setOnline(s.isConnected !== false && s.isInternetReachable !== false)), []);
  return online;
}

export function Screen({ children, testID }: PropsWithChildren<{ testID: string }>) {
  const s = useStyles();
  const online = useOnline();
  return (
    <SafeAreaView edges={["top", "left", "right"]} style={s.root} testID={testID}>
      {!online && <View style={s.offline}><Banner tone="amber" text={OFFLINE} testID="offline-banner" /></View>}
      {children}
    </SafeAreaView>
  );
}

type BarProps = { title: string; eyebrow?: string; back?: boolean; right?: ReactNode; testID?: string };
export function TopBar({ title, eyebrow, back, right, testID = "top-bar" }: BarProps) {
  const s = useStyles();
  const goBack = () => (router.canGoBack() ? router.back() : router.replace("/families"));
  return (
    <View style={s.bar} testID={testID}>
      {back && <IconBtn name="chevron-left" label="Back" onPress={goBack} testID="back-btn" />}
      <BrandMark size={36} testID="topbar-brand-mark" />
      <View style={s.titles}>
        {eyebrow ? <Text style={s.eyebrow} numberOfLines={1}>{eyebrow}</Text> : null}
        <Text style={s.title} numberOfLines={2} testID={`${testID}-title`}>{title}</Text>
      </View>
      {right}
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  root: { flex: 1, backgroundColor: c.surface },
  offline: { paddingHorizontal: 16, paddingTop: 8 },
  bar: { flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 16, paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: c.divider },
  titles: { flex: 1, minWidth: 0 },
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.brassText },
  title: { fontFamily: F.serif, fontSize: 28, color: c.onSurface },
}));
