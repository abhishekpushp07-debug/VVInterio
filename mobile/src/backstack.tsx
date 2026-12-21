// LIVE2 REQ-2646/2647 (present2/backstack.jsx) on the phone: each open drill-down / viewer level registers a close; the Android
// hardware back, the iOS swipe-back and the browser back (preview) close the newest level first. With nothing open the meeting
// asks "Leave the meeting?". Full-screen Modals close themselves on Android back (onRequestClose); they also register here so
// a swipe or browser back that reaches the screen closes them one at a time.
import { Feather } from "@expo/vector-icons";
import { Fragment, useEffect, useRef } from "react";
import { Pressable, Text, View } from "react-native";

import { F } from "@/src/ui";

const stack: { close: () => void }[] = [];

export function useBackLevel(open: boolean, close: () => void) {
  const ref = useRef(close);
  ref.current = close;
  useEffect(() => {
    if (!open) return undefined;
    const item = { close: () => ref.current() };
    stack.push(item);
    return () => { const i = stack.indexOf(item); if (i >= 0) stack.splice(i, 1); };
  }, [open]);
}

export const levels = () => stack.length;
export function popLevel() { const top = stack.pop(); if (!top) return false; top.close(); return true; }
export function clearLevels() { stack.length = 0; }

type Crumb = { label: string; onPress?: () => void };
// "‹ Back · Inspiration › World of Aesthetics › Sofas" — Back goes one level up, a crumb jumps to its level
export function Crumbs({ items, onBack, testID = "crumbs", dark = false }: { items: Crumb[]; onBack: () => void; testID?: string; dark?: boolean }) {
  const ink = dark ? "#FFFFFF" : "#1F2A37";
  const dim = dark ? "rgba(255,255,255,0.7)" : "rgba(31,42,55,0.58)";
  const sep = dark ? "rgba(255,255,255,0.4)" : "rgba(31,42,55,0.3)";
  return <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", columnGap: 6 }} accessibilityLabel="Where you are" testID={testID}>
    <Pressable onPress={onBack} accessibilityRole="button" accessibilityLabel="Back" style={{ minHeight: 44, flexDirection: "row", alignItems: "center", gap: 2, paddingRight: 8 }} testID={`${testID}-back`}>
      <Feather name="chevron-left" size={18} color={ink} /><Text style={{ fontFamily: F.semi, fontSize: 14, color: ink }}>Back</Text></Pressable>
    <Text style={{ color: sep }}>·</Text>
    {items.map((c, i) => <Fragment key={`${c.label}-${i}`}>
      {i > 0 && <Feather name="chevron-right" size={14} color={sep} />}
      {c.onPress && i < items.length - 1
        ? <Pressable onPress={c.onPress} accessibilityRole="button" style={{ minHeight: 44, justifyContent: "center", maxWidth: 200 }} testID={`${testID}-${i}`}><Text style={{ fontFamily: F.sans, fontSize: 14, color: dim }} numberOfLines={1}>{c.label}</Text></Pressable>
        : <Text style={{ fontFamily: F.semi, fontSize: 14, color: ink, maxWidth: 220, paddingVertical: 12 }} numberOfLines={1} testID={`${testID}-${i}`}>{c.label}</Text>}
    </Fragment>)}
  </View>;
}
