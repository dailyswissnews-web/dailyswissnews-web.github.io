import { Linking, Pressable, ScrollView, Text } from "react-native";
import Constants from "expo-constants";
import * as WebBrowser from "expo-web-browser";
import { showPrivacyOptions } from "../../src/ads";
import { CONTACT, SITE } from "../../src/config";
import { FollowBox, s, useTheme } from "../../src/ui";

export default function Info() {
  const t = useTheme();
  const rows: [string, () => void][] = [
    ["Über uns", () => WebBrowser.openBrowserAsync(`${SITE}/ueber-uns/`)],
    ["Redaktionelle Grundsätze", () => WebBrowser.openBrowserAsync(`${SITE}/redaktion/`)],
    ["Kontakt", () => Linking.openURL(`mailto:${CONTACT}`)],
    ["Impressum", () => WebBrowser.openBrowserAsync(`${SITE}/impressum/`)],
    ["Datenschutz", () => WebBrowser.openBrowserAsync(`${SITE}/datenschutz.html`)],
    ["Datenschutz-Einstellungen (Werbung)", () => { showPrivacyOptions(); }],
    ["Website öffnen", () => WebBrowser.openBrowserAsync(SITE)],
  ];
  return (
    <ScrollView style={{ backgroundColor: t.bg }}>
      <Text style={{ color: t.muted, padding: 16, fontSize: 15, lineHeight: 21 }}>
        Daily Swiss News bringt die wichtigsten Schweizer News kurz und verständlich auf den Punkt – mit Quellen.
        Unabhängig, ohne Verlag und ohne Partei.
      </Text>
      {rows.map(([label, fn]) => (
        <Pressable key={label} onPress={fn} style={[s.card, { borderColor: t.line }]} accessibilityRole="button">
          <Text style={{ color: t.ink, fontSize: 16 }}>{label}</Text>
        </Pressable>
      ))}
      <FollowBox />
      <Text style={{ color: t.muted, textAlign: "center", fontSize: 12, marginBottom: 24 }}>
        Version {Constants.expoConfig?.version ?? ""}
      </Text>
    </ScrollView>
  );
}
