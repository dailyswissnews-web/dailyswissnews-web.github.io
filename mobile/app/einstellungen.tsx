import { useEffect, useState } from "react";
import { ActivityIndicator, Alert, Platform, Pressable, ScrollView, StyleSheet, Switch, Text, View } from "react-native";
import { Stack } from "expo-router";
import { Category, categories, latest } from "../src/api";
import { RED } from "../src/config";
import { getPushEnabled, setPushEnabled, setPushTopics } from "../src/push";
import { CANTONS, clearRead, downloadForOffline, setPrefs, useStore } from "../src/store";
import { Choice, useTheme } from "../src/ui";

const FALLBACK_TOPICS = ["Politik", "Wirtschaft", "Gesellschaft", "Verkehr", "Sport", "Gesundheit", "Wetter", "Kultur"];
const SIZES: [string, number][] = [["Klein", 0.9], ["Normal", 1], ["Gross", 1.15], ["Sehr gross", 1.3]];

/** Personal settings: topics, cantons, notifications, text size, offline download. */
export default function Settings() {
  const t = useTheme();
  const st = useStore();
  const p = st.prefs;
  const [topics, setTopics] = useState<string[]>(FALLBACK_TOPICS);
  const [push, setPush] = useState<boolean | null>(null);
  const [dl, setDl] = useState<{ done: number; total: number } | null>(null);

  useEffect(() => {
    categories().then((r) => {
      const names = r.data.categories.map((c: Category) => c.name).filter(Boolean);
      if (names.length) setTopics(names);
    }).catch(() => {});
    getPushEnabled().then(setPush);
  }, []);

  const toggle = (list: string[], v: string) => (list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);
  const update = async (patch: { topics?: string[]; cantons?: string[] }) => {
    const next = { topics: patch.topics ?? p.topics, cantons: patch.cantons ?? p.cantons };
    await setPrefs({ ...next, setupDone: true });
    setPushTopics(next.topics, next.cantons);
  };

  const download = async () => {
    try {
      const r = await latest();
      const items = r.data.items.slice(0, 40);
      setDl({ done: 0, total: items.length });
      const ok = await downloadForOffline(items, (done, total) => setDl({ done, total }));
      setDl(null);
      Alert.alert("Fertig", `${ok} Beiträge sind jetzt auch ohne Internet lesbar.`);
    } catch {
      setDl(null);
      Alert.alert("Keine Verbindung", "Bitte später nochmals versuchen.");
    }
  };

  return (
    <ScrollView style={{ backgroundColor: t.bg }} contentContainerStyle={{ paddingBottom: 40 }}>
      <Stack.Screen options={{ title: "Einstellungen" }} />

      <Text style={[st2.h, { color: t.ink }]}>Meine Themen</Text>
      <Text style={[st2.hint, { color: t.muted }]}>Erscheinen im Tab «Für dich».</Text>
      <View style={st2.wrap}>
        {topics.map((x) => <Choice key={x} label={x} on={p.topics.includes(x)} onPress={() => update({ topics: toggle(p.topics, x) })} />)}
      </View>

      <Text style={[st2.h, { color: t.ink }]}>Mein Kanton</Text>
      <Text style={[st2.hint, { color: t.muted }]}>News aus deiner Region zuerst finden.</Text>
      <View style={st2.wrap}>
        {CANTONS.map((x) => <Choice key={x} label={x} on={p.cantons.includes(x)} onPress={() => update({ cantons: toggle(p.cantons, x) })} />)}
      </View>

      {Platform.OS !== "web" ? (
        <>
          <Text style={[st2.h, { color: t.ink }]}>Mitteilungen</Text>
          <View style={[st2.row, { borderColor: t.line }]}>
            <Text style={{ color: t.ink, fontSize: 16, flex: 1 }}>Wichtige Schweizer News als Mitteilung</Text>
            {push === null ? <ActivityIndicator color={RED} /> : (
              <Switch value={push} trackColor={{ true: RED }} testID="push-switch"
                onValueChange={async (v) => { setPush(v); setPush(await setPushEnabled(v)); }} />
            )}
          </View>
        </>
      ) : null}

      <Text style={[st2.h, { color: t.ink }]}>Schriftgrösse</Text>
      <View style={st2.wrap}>
        {SIZES.map(([label, v]) => <Choice key={label} label={label} on={Math.abs(p.textScale - v) < 0.01} onPress={() => setPrefs({ textScale: v })} />)}
      </View>
      <Text style={[st2.sample, { color: t.ink, fontSize: 17 * p.textScale, lineHeight: 26 * p.textScale }]}>
        So sieht der Text in Beiträgen aus.
      </Text>

      <Text style={[st2.h, { color: t.ink }]}>Offline lesen</Text>
      <Pressable onPress={dl ? undefined : download} style={[st2.row, { borderColor: t.line }]} accessibilityRole="button" testID="offline-download">
        <Text style={{ color: t.ink, fontSize: 16, flex: 1 }}>Aktuelle Beiträge für unterwegs laden</Text>
        {dl ? <Text style={{ color: t.muted }}>{dl.done}/{dl.total}</Text> : <Text style={{ color: RED, fontSize: 16 }}>Laden</Text>}
      </Pressable>
      <Text style={[st2.hint, { color: t.muted }]}>Lädt die neusten 40 Beiträge, damit du sie im Zug oder Flugzeug ohne Internet lesen kannst. Gespeicherte Beiträge sind immer offline verfügbar.</Text>

      <Pressable onPress={() => clearRead()} style={[st2.row, { borderColor: t.line, marginTop: 16 }]} accessibilityRole="button">
        <Text style={{ color: t.ink, fontSize: 16, flex: 1 }}>Gelesen-Markierungen zurücksetzen</Text>
        <Text style={{ color: t.muted }}>{st.read.length}</Text>
      </Pressable>
    </ScrollView>
  );
}

const st2 = StyleSheet.create({
  h: { fontSize: 18, fontWeight: "800", marginTop: 22, marginHorizontal: 16 },
  hint: { fontSize: 13, marginHorizontal: 16, marginTop: 4, lineHeight: 18 },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 8, paddingHorizontal: 16, marginTop: 10 },
  row: { flexDirection: "row", alignItems: "center", gap: 12, borderBottomWidth: StyleSheet.hairlineWidth, paddingHorizontal: 16, paddingVertical: 14, marginTop: 6 },
  sample: { marginHorizontal: 16, marginTop: 10 },
});
