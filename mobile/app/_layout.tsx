import { useEffect } from "react";
import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { initAds } from "../src/ads";
import { askPushPermission, initPush } from "../src/push";
import { RED } from "../src/config";
import { useTheme } from "../src/ui";

export default function RootLayout() {
  const t = useTheme();
  useEffect(() => {
    initPush();
    // One dialog after the other: privacy/ads first, then the push question.
    initAds().finally(() => askPushPermission());
  }, []);
  return (
    <>
      <StatusBar style={t.dark ? "light" : "dark"} />
      <Stack screenOptions={{
        headerTintColor: RED,
        headerStyle: { backgroundColor: t.bg },
        headerTitleStyle: { color: t.ink },
        contentStyle: { backgroundColor: t.bg },
        headerBackTitle: "Zurück",
      }}>
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="news/[id]" options={{ title: "" }} />
        <Stack.Screen name="kategorie/[slug]" options={{ title: "" }} />
      </Stack>
    </>
  );
}
