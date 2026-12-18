// The web uses sonner toasts; the app shows one calm snackbar at the bottom.
import { createContext, useCallback, useContext, useRef, useState, type PropsWithChildren } from "react";
import { Pressable, Text, View } from "react-native";
import Animated, { FadeInDown, FadeOutDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { makeStyles } from "@/src/theme";
import { F } from "@/src/ui";

type Act = { label: string; onPress: () => void };
type Toast = { text: string; tone: "info" | "error"; action?: Act };
const Ctx = createContext<(text: string, tone?: Toast["tone"], action?: Act) => void>(() => {});

export function ToastProvider({ children }: PropsWithChildren) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  const [t, setT] = useState<Toast | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const show = useCallback((text: string, tone: Toast["tone"] = "info", action?: Act) => {
    setT({ text, tone, action });
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setT(null), action ? 10000 : 3500);  // CARD1: "Replaced · Undo" stays 10 s
  }, []);
  return (
    <Ctx.Provider value={show}>
      {children}
      {t && (
        <Animated.View entering={FadeInDown} exiting={FadeOutDown} pointerEvents="box-none" style={[s.wrap, { bottom: insets.bottom + 16 }]}>
          <View testID="toast" accessibilityRole="alert" style={[s.toast, t.tone === "error" && s.error]}>
            <Text testID="toast-text" style={s.text}>{t.text}</Text>
            {t.action && <Pressable testID="toast-action" accessibilityRole="button" onPress={() => { t.action?.onPress(); setT(null); }} style={s.act}><Text style={s.actText}>{t.action.label}</Text></Pressable>}
          </View>
        </Animated.View>
      )}
    </Ctx.Provider>
  );
}

export const useToast = () => useContext(Ctx);

const useStyles = makeStyles((c) => ({
  wrap: { position: "absolute", left: 16, right: 16, alignItems: "center" },
  toast: { backgroundColor: c.surfaceInverse, borderRadius: 18, paddingHorizontal: 18, paddingVertical: 6, minHeight: 52, maxWidth: 520, flexDirection: "row", alignItems: "center", gap: 12 },
  act: { minHeight: 44, minWidth: 64, paddingHorizontal: 12, alignItems: "center", justifyContent: "center", borderRadius: 22, backgroundColor: "rgba(255,255,255,0.14)" },
  actText: { color: c.onSurfaceInverse, fontFamily: F.bold, fontSize: 14 },
  error: { backgroundColor: c.error },
  text: { color: c.onSurfaceInverse, fontFamily: F.semi, fontSize: 14 },
}));
