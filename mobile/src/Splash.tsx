import { Text, View } from "react-native";

import { makeStyles } from "@/src/theme";
import { F } from "@/src/ui";

export function Splash() {
  const s = useStyles();
  return <View style={s.root} testID="splash"><Text style={s.brand}>VV Interio</Text></View>;
}

const useStyles = makeStyles((c) => ({
  root: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: c.surface },
  brand: { fontFamily: F.serif, fontSize: 36, color: c.muted },
}));
