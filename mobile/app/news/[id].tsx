import { useEffect, useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, Share, StyleSheet, Text, View } from "react-native";
import { Image } from "expo-image";
import { Stack, useLocalSearchParams } from "expo-router";
import { Linking } from "react-native";
import { FullItem, article, fmtDate, itemKey } from "../../src/api";
import { getState, loadStore, markRead, toggleSaved, useStore } from "../../src/store";
import { AdFrame } from "../../src/ads";
import { RED } from "../../src/config";
import { FollowBox, s as ui, useTheme } from "../../src/ui";

export default function ArticleScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const t = useTheme();
  const [a, setA] = useState<FullItem | null>(null);
  const [error, setError] = useState(false);
  const store = useStore();
  const k = store.prefs.textScale || 1;
  const saved = store.saved.some((x) => x.key === String(id));
  const load = () => article(String(id))
    .then((r) => { setA(r.data); setError(false); })
    .catch(async () => {
      // No internet and not in the cache: a saved copy is still readable.
      await loadStore();
      const copy = getState().saved.find((x) => x.key === String(id));
      if (copy) { setA(copy.item); setError(false); } else setError(true);
    });
  useEffect(() => { load(); }, [id]);
  useEffect(() => { if (a) markRead(itemKey(a)); }, [a]);

  const share = () => a && Share.share({ message: `${a.title}\n${a.url}`, url: a.url, title: a.title });
  const header = <Stack.Screen options={{
    title: a ? a.category : "",
    headerRight: () => a ? (
      <View style={{ flexDirection: "row", alignItems: "center" }}>
        <Pressable onPress={() => toggleSaved(a)} hitSlop={10} accessibilityLabel={saved ? "Gespeichert, entfernen" : "Merken"} testID="save-btn" style={{ paddingHorizontal: 8 }}>
          <Text style={{ color: RED, fontSize: 16, fontWeight: "600" }}>{saved ? "★ Gemerkt" : "☆ Merken"}</Text>
        </Pressable>
        <Pressable onPress={share} hitSlop={10} accessibilityLabel="Teilen" style={{ paddingHorizontal: 8 }}><Text style={{ color: RED, fontSize: 16, fontWeight: "600" }}>Teilen</Text></Pressable>
      </View>
    ) : null,
  }} />;

  if (!a) {
    return (
      <View style={[ui.center, { backgroundColor: t.bg }]}>
        {header}
        {error ? (<>
          <Text style={{ color: t.ink, marginBottom: 10 }}>Beitrag konnte nicht geladen werden.</Text>
          <Pressable onPress={load} style={ui.btn}><Text style={ui.btnText}>Erneut versuchen</Text></Pressable>
        </>) : <ActivityIndicator color={RED} />}
      </View>
    );
  }
  const open = (url: string) => Linking.openURL(url); // Safari, not an in-app browser
  return (
    <AdFrame safeBottom>
    <ScrollView style={{ backgroundColor: t.bg }} contentContainerStyle={st.wrap}>
      {header}
      {a.sponsored ? <Text style={st.ad}>Werbung – bezahlter Inhalt</Text> : null}
      <Text style={[st.h1, { color: t.ink, fontSize: 26 * k, lineHeight: 31 * k }]} accessibilityRole="header">{a.title}</Text>
      <Text style={[st.meta, { color: t.muted }]}>Redaktion Daily Swiss News · {a.region ? a.region + " · " : ""}{fmtDate(a.published)}{a.updated ? ` · aktualisiert ${fmtDate(a.updated)}` : ""}</Text>
      <Text style={[st.lede, { color: t.ink, fontSize: 18 * k, lineHeight: 26 * k }]}>{a.summary}</Text>
      <Image source={{ uri: a.image_full || a.image.url }} style={st.hero}
        contentFit={a.image.is_photo ? "cover" : "contain"} accessibilityLabel={a.image.alt} transition={150} />
      {a.image.is_photo ? <Text style={[st.credit, { color: t.muted }]}>{a.image.symbolbild ? "Symbolbild · " : ""}{a.image.credit}</Text> : null}
      {a.key_points.length ? (
        <View style={[st.box, { backgroundColor: t.soft }]}>
          <Text style={[st.h2, { color: t.ink }]}>Das Wichtigste in Kürze</Text>
          {a.key_points.map((kp, i) => <Text key={i} style={[st.p, { color: t.ink, marginBottom: 4, fontSize: 17 * k, lineHeight: 26 * k }]}>•  {kp}</Text>)}
        </View>
      ) : null}
      {a.body.map((p, i) => <Text key={i} style={[st.p, { color: t.ink, fontSize: 17 * k, lineHeight: 26 * k }]}>{p}</Text>)}
      {a.what_it_means ? (
        <View style={[st.box, st.meaning, { backgroundColor: t.soft }]}>
          <Text style={[st.h2, { color: t.ink }]}>Was bedeutet das für dich?</Text>
          <Text style={[st.p, { color: t.ink, marginBottom: 0, fontSize: 17 * k, lineHeight: 26 * k }]}>{a.what_it_means}</Text>
        </View>
      ) : null}
      <Text style={[st.h2, { color: t.ink, marginTop: 16 }]}>Quellen</Text>
      {a.sources.map((src, i) => (
        <Text key={i} style={[st.src, { color: src.url ? RED : t.ink }]} onPress={src.url ? () => open(src.url) : undefined}>
          {src.name || src.url}
        </Text>
      ))}
      <Text style={[st.note, { color: t.muted }]}>
        Dieser Beitrag wurde mit Unterstützung automatisierter Werkzeuge zusammengefasst und geprüft.{" "}
        <Text style={{ color: RED }} onPress={() => open("https://dailyswissnews.ch/redaktion/")}>So arbeiten wir</Text>
      </Text>
      <View style={{ flexDirection: "row", gap: 10, marginTop: 12 }}>
        <Pressable onPress={() => toggleSaved(a)} style={ui.btn}><Text style={ui.btnText}>{saved ? "★ Gemerkt" : "☆ Merken"}</Text></Pressable>
        <Pressable onPress={share} style={ui.btn}><Text style={ui.btnText}>Beitrag teilen</Text></Pressable>
      </View>
      <View style={{ marginHorizontal: -16 }}><FollowBox /></View>
    </ScrollView>
    </AdFrame>
  );
}

const st = StyleSheet.create({
  wrap: { padding: 16, paddingBottom: 40 },
  ad: { color: RED, fontWeight: "700", marginBottom: 6 },
  h1: { fontSize: 26, fontWeight: "800", lineHeight: 31 },
  meta: { fontSize: 13, marginTop: 8 },
  lede: { fontSize: 18, fontWeight: "600", lineHeight: 26, marginTop: 12 },
  hero: { width: "100%", aspectRatio: 16 / 9, borderRadius: 6, marginTop: 16, backgroundColor: "#8881" },
  credit: { fontSize: 11, marginTop: 4 },
  box: { padding: 14, borderRadius: 6, marginVertical: 16 },
  meaning: { borderLeftWidth: 4, borderLeftColor: RED },
  h2: { fontSize: 17, fontWeight: "700", marginBottom: 6 },
  p: { fontSize: 17, lineHeight: 26, marginBottom: 14 },
  src: { fontSize: 15, paddingVertical: 4 },
  note: { fontSize: 13, marginTop: 16, lineHeight: 19 },
});
