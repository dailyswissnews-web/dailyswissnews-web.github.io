import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, FlatList, Linking, Pressable, RefreshControl, StyleSheet, Text, TextInput, useColorScheme, View } from "react-native";
import { Image } from "expo-image";
import { router } from "expo-router";
import { Item, fmtDate, itemKey } from "./api";
import { CONTACT, RED, SOCIAL } from "./config";
import { useStore } from "./store";

export function useTheme() {
  const dark = useColorScheme() === "dark";
  return {
    dark,
    bg: dark ? "#111" : "#fff",
    ink: dark ? "#eee" : "#111",
    muted: dark ? "#aaa" : "#5b5b5b",
    line: dark ? "#2a2a2a" : "#e6e6e6",
    soft: dark ? "#1c1c1c" : "#f6f6f4",
  };
}

export function NewsCard({ item, lead, onLongPress }: { item: Item; lead?: boolean; onLongPress?: () => void }) {
  const t = useTheme();
  const st = useStore();
  const key = itemKey(item);
  const read = st.read.includes(key);
  const saved = st.saved.some((x) => x.key === key);
  return (
      <Pressable style={[s.card, { borderColor: t.line }, lead ? null : s.row]} accessibilityRole="link" testID="news-card"
        onLongPress={onLongPress} delayLongPress={350}
        onPress={() => router.push({ pathname: "/news/[id]", params: { id: itemKey(item) } })}>
        <Image
          source={{ uri: item.image.url }}
          style={lead ? s.leadImg : s.thumb}
          contentFit={item.image.is_photo ? "cover" : "contain"}
          accessibilityLabel={item.image.alt}
          transition={150}
        />
        <View style={lead ? s.leadBody : s.body}>
          <Text style={s.cat}>{item.category.toUpperCase()}{item.region ? <Text style={{ color: t.muted }}>{"  ·  " + item.region}</Text> : null}</Text>
          <Text style={[lead ? s.leadTitle : s.title, { color: read ? t.muted : t.ink }]} numberOfLines={lead ? 4 : 3}>
            {item.sponsored ? "Werbung · " : ""}{item.title}
          </Text>
          {lead ? <Text style={[s.summary, { color: t.muted }]} numberOfLines={3}>{item.summary}</Text> : null}
          <Text style={[s.meta, { color: t.muted }]}>
            {fmtDate(item.published)}{read ? "  ·  ✓ Gelesen" : ""}{saved ? "  ·  ★ Gespeichert" : ""}
          </Text>
        </View>
      </Pressable>
  );
}

type Row = { kind: "news"; item: Item; lead: boolean };

/** News list with pull-to-refresh and offline notice (banners are placed around it by AdFrame). */
export function Feed({ load, filter, searchable, header, empty }: {
  load: () => Promise<{ data: { items: Item[] }; offline: boolean }>;
  filter?: (it: Item) => boolean;
  searchable?: boolean;
  header?: React.ReactNode;
  empty?: string;
}) {
  const t = useTheme();
  const [items, setItems] = useState<Item[] | null>(null);
  const [offline, setOffline] = useState(false);
  const [error, setError] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [q, setQ] = useState("");

  const run = useCallback(async () => {
    try {
      const r = await load();
      setItems(r.data.items);
      setOffline(r.offline);
      setError(false);
    } catch {
      setError(true);
    }
  }, [load]);

  useEffect(() => { run(); }, [run]);

  if (!items && !error) return <View style={[s.center, { backgroundColor: t.bg }]}><ActivityIndicator color={RED} /></View>;
  if (!items) {
    return (
      <View style={[s.center, { backgroundColor: t.bg }]}>
        <Text style={[s.title, { color: t.ink, textAlign: "center" }]}>Keine Verbindung</Text>
        <Text style={{ color: t.muted, marginVertical: 8 }}>Bitte prüfe deine Internetverbindung.</Text>
        <Pressable onPress={run} style={s.btn}><Text style={s.btnText}>Erneut versuchen</Text></Pressable>
      </View>
    );
  }
  const needle = q.trim().toLowerCase();
  const shown = items
    .filter((it) => !filter || filter(it))
    .filter((it) => !needle || `${it.title} ${it.summary} ${it.category} ${it.region}`.toLowerCase().includes(needle));
  const rows: Row[] = [];
  shown.forEach((it, i) => {
    rows.push({ kind: "news", item: it, lead: i === 0 && !needle });
  });
  const top = (
    <View>
      {header}
      {searchable ? (
        <TextInput value={q} onChangeText={setQ} placeholder="Beiträge durchsuchen" placeholderTextColor={t.muted}
          clearButtonMode="while-editing" returnKeyType="search" autoCorrect={false} testID="search"
          style={[s.search, { backgroundColor: t.soft, color: t.ink }]} accessibilityLabel="Beiträge durchsuchen" />
      ) : null}
      {offline ? <Text style={[s.offline, { backgroundColor: t.soft, color: t.muted }]}>Offline: gespeicherte Beiträge</Text> : null}
    </View>
  );
  return (
    <FlatList
      style={{ backgroundColor: t.bg }}
      data={rows}
      keyExtractor={(r) => r.item.id}
      renderItem={({ item: r }) => <NewsCard item={r.item} lead={r.lead} />}
      keyboardDismissMode="on-drag"
      ListHeaderComponent={top}
      ListEmptyComponent={<Text style={{ color: t.muted, padding: 16 }}>{needle ? "Keine Treffer." : empty ?? "Hier erscheinen bald die ersten Beiträge."}</Text>}
      ListFooterComponent={<FollowBox />}
      refreshControl={<RefreshControl refreshing={refreshing} tintColor={RED}
        onRefresh={async () => { setRefreshing(true); await run(); setRefreshing(false); }} />}
    />
  );
}

/** Small, visible follow + comment call (same wording as the website). */
export function FollowBox() {
  const t = useTheme();
  return (
    <View style={[s.follow, { backgroundColor: t.soft }]}>
      <Text style={{ color: t.ink, fontSize: 14 }}>Keine wichtige Schweizer News mehr verpassen – folge uns:</Text>
      <View style={s.socialRow}>
        {SOCIAL.map(([name, url]) => (
          <Pressable key={name} onPress={() => Linking.openURL(url)} style={[s.chip, { borderColor: t.line }]} accessibilityRole="link">
            <Text style={{ color: t.ink, fontWeight: "600", fontSize: 13 }}>{name}</Text>
          </Pressable>
        ))}
      </View>
      <Text style={{ color: t.ink, fontSize: 14 }}>
        Hinweis oder Meinung?{" "}
        <Text style={{ color: RED, fontWeight: "600" }} onPress={() => Linking.openURL(`mailto:${CONTACT}`)}>Schreib uns</Text>
      </Text>
    </View>
  );
}

export const s = StyleSheet.create({
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: 24 },
  card: { borderBottomWidth: StyleSheet.hairlineWidth, paddingHorizontal: 16, paddingVertical: 14 },
  row: { flexDirection: "row", gap: 12 },
  thumb: { width: 112, height: 63, borderRadius: 6, backgroundColor: "#8881" },
  body: { flex: 1 },
  leadImg: { width: "100%", aspectRatio: 16 / 9, borderRadius: 6, backgroundColor: "#8881" },
  leadBody: { marginTop: 10 },
  cat: { color: RED, fontWeight: "700", fontSize: 11, letterSpacing: 0.4, marginBottom: 2 },
  title: { fontSize: 16, fontWeight: "700", lineHeight: 21 },
  leadTitle: { fontSize: 22, fontWeight: "800", lineHeight: 27 },
  summary: { fontSize: 15, lineHeight: 21, marginTop: 6 },
  meta: { fontSize: 12, marginTop: 4 },
  offline: { padding: 8, textAlign: "center", fontSize: 13 },
  search: { marginHorizontal: 16, marginTop: 10, marginBottom: 4, borderRadius: 10, paddingHorizontal: 12, paddingVertical: 9, fontSize: 16 },
  chipOn: { backgroundColor: RED, borderColor: RED },
  btn: { backgroundColor: RED, borderRadius: 999, paddingHorizontal: 18, paddingVertical: 10 },
  btnText: { color: "#fff", fontWeight: "700" },
  follow: { margin: 16, padding: 14, borderRadius: 6, borderLeftWidth: 4, borderLeftColor: RED, gap: 8 },
  socialRow: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  chip: { borderWidth: 1, borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4 },
});

/** Toggle chip used for topics and cantons. */
export function Choice({ label, on, onPress }: { label: string; on: boolean; onPress: () => void }) {
  const t = useTheme();
  return (
    <Pressable onPress={onPress} style={[s.chip, { borderColor: t.line, paddingHorizontal: 12, paddingVertical: 7 }, on ? s.chipOn : null]}
      accessibilityRole="checkbox" accessibilityState={{ checked: on }} accessibilityLabel={label}>
      <Text style={{ color: on ? "#fff" : t.ink, fontWeight: "600", fontSize: 14 }}>{on ? "✓ " : ""}{label}</Text>
    </Pressable>
  );
}
