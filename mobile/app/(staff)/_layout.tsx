import { Redirect, Stack } from "expo-router";

import { useAuth } from "@/src/auth";
import { Splash } from "@/src/Splash";

// Same as the web <Private>: every staff screen needs a session.
export default function StaffLayout() {
  const { loading, user } = useAuth();
  if (loading) return <Splash />;
  if (!user) return <Redirect href="/signin" />;
  return <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: "#FCFBF8" } }} />;
}
