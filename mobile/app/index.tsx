import { Redirect } from "expo-router";

import { useAuth } from "@/src/auth";
import { Splash } from "@/src/Splash";

export default function Index() {
  const { loading, user } = useAuth();
  if (loading) return <Splash />;
  return <Redirect href={user ? "/families" : "/signin"} />;
}
