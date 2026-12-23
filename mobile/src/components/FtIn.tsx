// MEAS1: one length as two numeric boxes (ft′ + in″), the phone twin of components/FtIn.jsx. Decimal inches are allowed
// (decimal keypad); inches of 12 or more roll into feet when a box loses focus (10 ft 14 in → 11′ 2″). Callers store join(ft, inch) = decimal ft.
import { Text, TextInput, View } from "react-native";

import { decimal, rollIn } from "@/src/format";
import { makeStyles, useTheme } from "@/src/theme";
import { F } from "@/src/ui";

export function FtIn({ label, ft, inch, onChange, ids }: { label: string; ft?: string; inch?: string; onChange: (ft: string, inch: string) => void; ids: [string, string] }) {
  const s = useStyles();
  const { colors } = useTheme();
  const roll = () => { const [f, i] = rollIn(ft, inch); if (f !== String(ft ?? "") || i !== String(inch ?? "")) onChange(f, i); };
  return (
    <View style={s.row}>
      <Text style={s.dim}>{label}</Text>
      <TextInput testID={ids[0]} value={ft || ""} onChangeText={(v) => onChange(decimal(v), inch || "")} onBlur={roll} keyboardType="decimal-pad" placeholder="ft" placeholderTextColor={colors.muted} style={s.box} accessibilityLabel={`${label} feet`} />
      <Text style={s.unit}>′</Text>
      <TextInput testID={ids[1]} value={inch || ""} onChangeText={(v) => onChange(ft || "", decimal(v))} onBlur={roll} keyboardType="decimal-pad" placeholder="in" placeholderTextColor={colors.muted} style={s.box} accessibilityLabel={`${label} inches`} />
      <Text style={s.unit}>″</Text>
    </View>
  );
}

const useStyles = makeStyles((c) => ({
  row: { flexDirection: "row", alignItems: "center", gap: 6 },
  dim: { width: 64, fontFamily: F.semi, fontSize: 14, color: c.onSurfaceSecondary },
  box: { width: 64, minHeight: 48, borderRadius: 12, borderWidth: 1, borderColor: c.border, backgroundColor: c.surface, textAlign: "center", fontFamily: F.semi, fontSize: 17, color: c.onSurface },
  unit: { fontFamily: F.semi, fontSize: 16, color: c.muted, width: 12 },
}));
