import { Linking, Pressable, ScrollView, Text } from "react-native";
import Constants from "expo-constants";
import { router } from "expo-router";

import { showPrivacyOptions } from "../../src/ads";
import { CONTACT, SITE } from "../../src/config";
import { FollowBox, s, useTheme } from "../../src/ui";

export default function Info() {
  const t = useTheme();
  const rows: [string, () => void][] = [
    ["Einstellungen: Themen, Kanton, Mitteilungen, Schrift", () => router.push("/einstellungen")],
    ["Über uns", () => Linking.openURL(`${SITE}/ueber-uns/`)],
    ["Redaktionelle Grundsätze", () => Linking.openURL(`${SITE}/redaktion/`)],
    ["Kontakt", () => Linking.openURL(`mailto:${CONTACT}`)],
    ["Impressum", () => Linking.openURL(`${SITE}/impressum/`)],
    ["Datenschutz", () => Linking.openURL(`${SITE}/datenschutz.html`)],
    ["Datenschutz-Einstellungen (Werbung)", () => { showPrivacyOptions(); }],
    ["Website öffnen", () => Linking.openURL(SITE)],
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
