// VV design language on the phone: calm neutrals, sky-blue primary, baby-pink selection,
// blue / amber / red for statuses only (no green), 44+ px touch targets everywhere.
import { Feather } from "@expo/vector-icons";
import { useRef, type ComponentProps, type PropsWithChildren, type ReactNode } from "react";
import {
  ActivityIndicator, Pressable, ScrollView, StyleProp, Switch, Text, TextInput, View, ViewStyle, type TextInputProps,
} from "react-native";

import { makeStyles, useTheme } from "@/src/theme";

export const F = {
  serif: "CormorantGaramond_500Medium",
  serifLight: "CormorantGaramond_400Regular",
  sans: "Manrope_400Regular",
  semi: "Manrope_600SemiBold",
  bold: "Manrope_700Bold",
  mono: "Manrope_600SemiBold",
};
export type IconName = ComponentProps<typeof Feather>["name"];

type BtnProps = {
  label: string; onPress?: () => void; kind?: "primary" | "quiet" | "plain"; icon?: IconName;
  loading?: boolean; disabled?: boolean; testID: string; style?: StyleProp<ViewStyle>; full?: boolean;
};
export function Btn({ label, onPress, kind = "primary", icon, loading, disabled, testID, style, full }: BtnProps) {
  const s = useStyles();
  const { colors } = useTheme();
  const fg = kind === "primary" ? colors.onBrandPrimary : colors.onSurface;
  return (
    <Pressable testID={testID} accessibilityRole="button" accessibilityLabel={label} onPress={onPress} disabled={disabled || loading}
      style={({ pressed }) => [s.btn, kind === "primary" ? s.btnPrimary : kind === "quiet" ? s.btnQuiet : s.btnPlain,
        full && s.full, (disabled || loading) && s.dim, pressed && s.pressed, style]}>
      {loading ? <ActivityIndicator color={fg} /> : icon ? <Feather name={icon} size={18} color={fg} /> : null}
      <Text style={[s.btnText, { color: fg }]} numberOfLines={1}>{label}</Text>
    </Pressable>
  );
}

export function IconBtn({ name, onPress, label, testID }: { name: IconName; onPress: () => void; label: string; testID: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <Pressable testID={testID} accessibilityRole="button" accessibilityLabel={label} onPress={onPress} hitSlop={4}
      style={({ pressed }) => [s.iconBtn, pressed && s.pressed]}>
      <Feather name={name} size={20} color={colors.onSurface} />
    </Pressable>
  );
}

export type Tone = "blue" | "amber" | "red" | "neutral" | "pink";
export function Pill({ label, tone = "neutral", testID }: { label: string; tone?: Tone; testID?: string }) {
  const s = useStyles();
  return <View testID={testID} style={[s.pill, s[`pill_${tone}`]]}><Text style={[s.pillText, s[`pillText_${tone}`]]}>{label}</Text></View>;
}

type Opt = { value: string; label: string };
// One tap always selects: inside a horizontal scroller a few pixels of finger drift can make the scroller take the
// gesture and cancel `onPress`. `onPress` still selects; if it was cancelled, the release selects too unless the
// finger really travelled (a scroll). Never fires twice for one tap.
type PEv = { nativeEvent: any };
const pt = (e: PEv) => { const n = e.nativeEvent || {}; const x = n.pageX ?? n.clientX ?? n.changedTouches?.[0]?.pageX; const y = n.pageY ?? n.clientY ?? n.changedTouches?.[0]?.pageY; return typeof x === "number" && typeof y === "number" ? { x, y } : null; };
export function Seg({ value, options, onChange, testID }: { value: string; options: Opt[]; onChange: (v: string) => void; testID: string }) {
  const s = useStyles();
  const tap = useRef<{ p: { x: number; y: number } | null; fired: boolean }>({ p: null, fired: false });
  const press = (v: string) => { if (!tap.current.fired) { tap.current.fired = true; onChange(v); } };
  const release = (v: string, e: PEv) => {
    const start = tap.current.p, end = pt(e);
    setTimeout(() => { if (start && end && Math.abs(end.x - start.x) < 16 && Math.abs(end.y - start.y) < 16) press(v); }, 0);
  };
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.segRow} testID={testID} keyboardShouldPersistTaps="handled">
      {options.map((o) => (
        <Pressable key={o.value} testID={`${testID}-${o.value || "all"}`} accessibilityRole="tab" accessibilityState={{ selected: value === o.value }} aria-selected={value === o.value}
          onPressIn={(e) => { tap.current = { p: pt(e), fired: false }; }} onPress={() => press(o.value)} onPressOut={(e) => release(o.value, e)}
          hitSlop={{ top: 4, bottom: 4 }} style={({ pressed }) => [s.seg, value === o.value && s.segOn, pressed && s.pressed]}>
          <Text style={[s.segText, value === o.value && s.segTextOn]}>{o.label}</Text>
        </Pressable>
      ))}
    </ScrollView>
  );
}

export function ToggleRow({ label, value, onChange, testID }: { label: string; value: boolean; onChange: (v: boolean) => void; testID: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <Pressable style={s.toggle} onPress={() => onChange(!value)} accessibilityRole="switch" accessibilityState={{ checked: value }} testID={`${testID}-row`}>
      <Switch testID={testID} value={value} onValueChange={onChange} accessibilityLabel={label}
        trackColor={{ false: colors.borderStrong, true: colors.brandPrimary }} thumbColor={colors.surfaceSecondary} {...({ activeThumbColor: colors.surfaceSecondary } as object)} />
      <Text style={s.toggleText}>{label}</Text>
    </Pressable>
  );
}

export function Input({ label, testID, style, ...p }: TextInputProps & { label?: string; testID: string }) {
  const s = useStyles();
  const { colors } = useTheme();
  return (
    <View style={s.inputWrap}>
      {label ? <Text style={s.label}>{label}</Text> : null}
      <TextInput testID={testID} placeholderTextColor={colors.muted} accessibilityLabel={label || p.placeholder}
        style={[s.input, p.multiline && s.inputMulti, style]} {...p} />
    </View>
  );
}

export const Card = ({ children, style, testID }: PropsWithChildren<{ style?: StyleProp<ViewStyle>; testID?: string }>) => {
  const s = useStyles();
  return <View testID={testID} style={[s.card, style]}>{children}</View>;
};

export function Eyebrow({ children }: { children: ReactNode }) {
  const s = useStyles();
  return <Text style={s.eyebrow}>{children}</Text>;
}

export function Banner({ text, tone = "blue", testID }: { text: string; tone?: Tone; testID: string }) {
  const s = useStyles();
  return <View testID={testID} accessibilityRole="alert" style={[s.banner, s[`pill_${tone}`]]}><Text style={[s.bannerText, s[`pillText_${tone}`]]}>{text}</Text></View>;
}

export function Loading({ testID = "loading" }: { testID?: string }) {
  const { colors } = useTheme();
  return <View testID={testID} style={{ padding: 32, alignItems: "center" }}><ActivityIndicator color={colors.brandPrimary} /></View>;
}

export const useStyles = makeStyles((c) => ({
  btn: { minHeight: 48, borderRadius: 24, paddingHorizontal: 20, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8 },
  btnPrimary: { backgroundColor: c.brandPrimary },
  btnQuiet: { backgroundColor: c.brandSecondary, borderWidth: 1, borderColor: c.border },
  btnPlain: { backgroundColor: "transparent", paddingHorizontal: 12 },
  btnText: { fontFamily: F.semi, fontSize: 15 },
  full: { alignSelf: "stretch" },
  dim: { opacity: 0.5 },
  pressed: { opacity: 0.8, transform: [{ scale: 0.98 }] },
  iconBtn: { width: 48, height: 48, borderRadius: 24, alignItems: "center", justifyContent: "center", backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  pill: { alignSelf: "flex-start", borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4 },
  pillText: { fontFamily: F.semi, fontSize: 12 },
  pill_blue: { backgroundColor: c.infoSoft }, pillText_blue: { color: c.info },
  pill_amber: { backgroundColor: c.warningSoft }, pillText_amber: { color: c.warning },
  pill_red: { backgroundColor: c.errorSoft }, pillText_red: { color: c.error },
  pill_neutral: { backgroundColor: c.surfaceTertiary }, pillText_neutral: { color: c.onSurfaceTertiary },
  pill_pink: { backgroundColor: c.brandTertiary, borderWidth: 1, borderColor: c.selectedEdge }, pillText_pink: { color: c.onBrandTertiary },
  segRow: { gap: 8, paddingVertical: 2 },
  seg: { minHeight: 44, paddingHorizontal: 16, borderRadius: 22, justifyContent: "center", backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  segOn: { backgroundColor: c.brandTertiary, borderColor: c.selectedEdge },
  segText: { fontFamily: F.semi, fontSize: 14, color: c.muted },
  segTextOn: { color: c.onBrandTertiary },
  toggle: { minHeight: 48, flexDirection: "row", alignItems: "center", gap: 10 },
  toggleText: { fontFamily: F.semi, fontSize: 14, color: c.onSurface },
  inputWrap: { gap: 6 },
  label: { fontFamily: F.semi, fontSize: 12, color: c.muted, letterSpacing: 0.6, textTransform: "uppercase" },
  input: { minHeight: 48, borderRadius: 14, paddingHorizontal: 14, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border, fontFamily: F.sans, fontSize: 16, color: c.onSurface },
  inputMulti: { minHeight: 96, paddingTop: 12, textAlignVertical: "top" },
  card: { backgroundColor: c.surfaceSecondary, borderRadius: 22, padding: 16, borderWidth: 1, borderColor: c.border, gap: 10 },
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 1.6, textTransform: "uppercase", color: c.muted },
  banner: { borderRadius: 16, paddingHorizontal: 14, paddingVertical: 12, alignSelf: "stretch" },
  bannerText: { fontFamily: F.semi, fontSize: 14 },
}));
