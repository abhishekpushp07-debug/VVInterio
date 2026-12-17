// The web uses sonner toasts; the app shows one calm snackbar at the bottom.
import { createContext, useCallback, useContext, useRef, useState, type PropsWithChildren } from "react";
import { Text, View } from "react-native";
import Animated, { FadeInDown, FadeOutDown } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { makeStyles } from "@/src/theme";
import { F } from "@/src/ui";

type Toast = { text: string; tone: "info" | "error" };
const Ctx = createContext<(text: string, tone?: Toast["tone"]) => void>(() => {});

export function ToastProvider({ children }: PropsWithChildren) {
  const s = useStyles();
  const insets = useSafeAreaInsets();
  const [t, setT] = useState<Toast | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const show = useCallback((text: string, tone: Toast["tone"] = "info") => {
    setT({ text, tone });
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setT(null), 3500);
  }, []);
  return (
    <Ctx.Provider value={show}>
      {children}
      {t && (
        <Animated.View entering={FadeInDown} exiting={FadeOutDown} pointerEvents="none" style={[s.wrap, { bottom: insets.bottom + 16 }]}>
          <View testID="toast" accessibilityRole="alert" style={[s.toast, t.tone === "error" && s.error]}>
            <Text testID="toast-text" style={s.text}>{t.text}</Text>
          </View>
        </Animated.View>
      )}
    </Ctx.Provider>
  );
}

export const useToast = () => useContext(Ctx);

const useStyles = makeStyles((c) => ({
  wrap: { position: "absolute", left: 16, right: 16, alignItems: "center" },
  toast: { backgroundColor: c.surfaceInverse, borderRadius: 18, paddingHorizontal: 18, paddingVertical: 14, maxWidth: 520 },
  error: { backgroundColor: c.error },
  text: { color: c.onSurfaceInverse, fontFamily: F.semi, fontSize: 14 },
}));
