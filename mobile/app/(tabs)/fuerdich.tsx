import { useCallback } from "react";
import { Pressable, Text, View } from "react-native";
import { router } from "expo-router";
import { latest } from "../../src/api";
import { AdFrame } from "../../src/ads";
import { matchesPrefs, useStore } from "../../src/store";
import { Feed, s, useTheme } from "../../src/ui";

/** Personal feed: only the topics and cantons the reader picked (stored on the phone). */
export default function ForYou() {
  const t = useTheme();
  const st = useStore();
  const p = st.prefs;
  const filter = useCallback((it: Parameters<typeof matchesPrefs>[0]) => matchesPrefs(it, p), [p]);
  const chosen = [...p.topics, ...p.cantons];

  if (!st.loaded) return <View style={{ flex: 1, backgroundColor: t.bg }} />;
  if (!chosen.length) {
    return (
      <View style={[s.center, { backgroundColor: t.bg }]}>
        <Text style={{ fontSize: 40, marginBottom: 8 }}>★</Text>
        <Text style={[s.leadTitle, { color: t.ink, textAlign: "center" }]}>Deine persönlichen News</Text>
        <Text style={{ color: t.muted, textAlign: "center", marginVertical: 12, fontSize: 15, lineHeight: 21 }}>
          Wähle Themen und deinen Kanton. Hier siehst du dann nur, was dich interessiert – auf Wunsch auch als Mitteilung.
        </Text>
        <Pressable onPress={() => router.push("/einstellungen")} style={s.btn} testID="setup-foryou">
          <Text style={s.btnText}>Themen und Kanton wählen</Text>
        </Pressable>
      </View>
    );
  }
  const header = (
    <Pressable onPress={() => router.push("/einstellungen")} style={{ paddingHorizontal: 16, paddingTop: 12 }} accessibilityRole="button">
      <Text style={{ color: t.muted, fontSize: 13 }}>
        Deine Auswahl: <Text style={{ color: t.ink, fontWeight: "600" }}>{chosen.join(", ")}</Text>
        <Text style={{ color: "#e30613", fontWeight: "600" }}>  Ändern ›</Text>
      </Text>
    </Pressable>
  );
  return (
    <AdFrame>
      <Feed load={latest} filter={filter} header={header}
        empty="Gerade keine neuen Beiträge zu deiner Auswahl. Ziehe nach unten zum Aktualisieren oder wähle mehr Themen." />
    </AdFrame>
  );
}
