import { Feather } from "@expo/vector-icons";
import { Redirect, router } from "expo-router";
import { useState } from "react";
import { Pressable, ScrollView, Text, TextInput, View } from "react-native";
import { KeyboardAvoidingView } from "react-native-keyboard-controller";
import { SafeAreaView } from "react-native-safe-area-context";

import { ApiError } from "@/src/api";
import { useAuth } from "@/src/auth";
import { BrandLogo } from "@/src/brand";
import { makeStyles, useTheme } from "@/src/theme";
import { Banner, Btn, F, Input } from "@/src/ui";

// REQ-1171: one plain message for any wrong email/password, never which one
const WRONG = "Email or password is not right";

export default function SignIn() {
  const s = useStyles();
  const { colors } = useTheme();
  const { user, login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Redirect href="/families" />;

  const submit = async () => {
    if (busy) return;  // LIVE2: double-tap safe (login() also joins a sign-in already on its way)
    setError("");
    if (!email.trim() || !password) return setError(WRONG);
    setBusy(true);
    try {
      await login(email, password);
      router.replace("/families");
    } catch (e) {
      setError(e instanceof ApiError && (e.offline || e.status >= 500) ? e.message : WRONG);
    } finally {
      setBusy(false);
    }
  };

  return (
    <SafeAreaView style={s.root} testID="signin-screen">
      <KeyboardAvoidingView behavior="padding" style={s.root}>
        <ScrollView contentContainerStyle={s.body} keyboardShouldPersistTaps="handled">
          <BrandLogo height={112} testID="signin-logo" />
          <Text style={s.eyebrow}>Studio sign-in</Text>
          <Text style={s.lead}>Sign in with the email and password the studio owner gave you.</Text>
          <View style={s.fields}>
            <Input label="Email" testID="signin-email-input" value={email} onChangeText={setEmail} autoCapitalize="none"
              autoComplete="email" keyboardType="email-address" textContentType="username" returnKeyType="next" />
            <View style={{ gap: 6 }}>
              <Text style={s.label}>Password</Text>
              <View style={s.pwRow}>
                <TextInput testID="signin-password-input" value={password} onChangeText={setPassword} secureTextEntry={!show}
                  autoCapitalize="none" textContentType="password" onSubmitEditing={submit} returnKeyType="go" accessibilityLabel="Password"
                  placeholderTextColor={colors.muted} style={s.pw} />
                <Pressable testID="signin-toggle-password" onPress={() => setShow(!show)} accessibilityRole="button"
                  accessibilityLabel={show ? "Hide password" : "Show password"} style={s.eye}>
                  <Feather name={show ? "eye-off" : "eye"} size={18} color={colors.muted} />
                </Pressable>
              </View>
            </View>
          </View>
          {error ? <Banner tone="red" text={error} testID="signin-error" /> : null}
          <Btn label="Enter the studio" onPress={submit} loading={busy} testID="signin-submit-btn" full />
          <Text style={s.foot}>Staff access only · Asia/Kolkata</Text>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const useStyles = makeStyles((c) => ({
  root: { flex: 1, backgroundColor: c.surface },
  body: { flexGrow: 1, justifyContent: "center", padding: 24, gap: 18, maxWidth: 460, width: "100%", alignSelf: "center" },
  brand: { fontFamily: F.serif, fontSize: 44, color: c.onSurface },
  eyebrow: { fontFamily: F.bold, fontSize: 11, letterSpacing: 2, textTransform: "uppercase", color: c.brassText, marginTop: -10 },
  lead: { fontFamily: F.sans, fontSize: 15, lineHeight: 22, color: c.muted },
  fields: { gap: 16 },
  label: { fontFamily: F.semi, fontSize: 12, color: c.muted, letterSpacing: 0.6, textTransform: "uppercase" },
  pwRow: { flexDirection: "row", alignItems: "center", minHeight: 48, borderRadius: 14, backgroundColor: c.surfaceSecondary, borderWidth: 1, borderColor: c.border },
  pw: { flex: 1, minHeight: 48, paddingHorizontal: 14, fontFamily: F.sans, fontSize: 16, color: c.onSurface },
  eye: { width: 48, height: 48, alignItems: "center", justifyContent: "center" },
  foot: { fontFamily: F.sans, fontSize: 12, color: c.muted, textAlign: "center", marginTop: 8 },
}));
