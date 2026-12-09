import { Tabs } from "expo-router";
import { Text } from "react-native";
import { RED } from "../../src/config";
import { useTheme } from "../../src/ui";

const icon = (glyph: string) => ({ color }: { color: import("react-native").ColorValue }) => <Text style={{ color, fontSize: 20 }}>{glyph}</Text>;

export default function TabLayout() {
  const t = useTheme();
  return (
    <Tabs screenOptions={{
      tabBarActiveTintColor: RED,
      tabBarInactiveTintColor: t.muted,
      tabBarStyle: { backgroundColor: t.bg, borderTopColor: t.line },
      headerStyle: { backgroundColor: t.bg },
      headerTitleStyle: { color: t.ink, fontWeight: "800" },
    }}>
      <Tabs.Screen name="index" options={{ title: "Aktuell", headerTitle: "Daily Swiss News", tabBarIcon: icon("⌂") }} />
      <Tabs.Screen name="fuerdich" options={{ title: "Für dich", tabBarIcon: icon("★") }} />
      <Tabs.Screen name="gespeichert" options={{ title: "Gespeichert", tabBarIcon: icon("♥") }} />
      <Tabs.Screen name="rubriken" options={{ title: "Rubriken", tabBarIcon: icon("☰") }} />
      <Tabs.Screen name="info" options={{ title: "Mehr", tabBarIcon: icon("⚙") }} />
    </Tabs>
  );
}
