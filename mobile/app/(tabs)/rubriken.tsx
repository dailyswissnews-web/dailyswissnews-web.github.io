import { useEffect, useState } from "react";
import { ActivityIndicator, FlatList, Pressable, Text, View } from "react-native";
import { router } from "expo-router";
import { Category, categories } from "../../src/api";
import { RED } from "../../src/config";
import { s, useTheme } from "../../src/ui";

export default function Rubriken() {
  const t = useTheme();
  const [cats, setCats] = useState<Category[] | null>(null);
  const [error, setError] = useState(false);
  const load = () => categories().then((r) => { setCats(r.data.categories); setError(false); }).catch(() => setError(true));
  useEffect(() => { load(); }, []);
  if (!cats) {
    return (
      <View style={[s.center, { backgroundColor: t.bg }]}>
        {error ? <Pressable onPress={load} style={s.btn}><Text style={s.btnText}>Erneut versuchen</Text></Pressable>
          : <ActivityIndicator color={RED} />}
      </View>
    );
  }
  return (
    <FlatList
      style={{ backgroundColor: t.bg }}
      data={cats}
      keyExtractor={(c) => c.slug}
      renderItem={({ item: c }) => (
          <Pressable onPress={() => router.push({ pathname: "/kategorie/[slug]", params: { slug: c.slug, name: c.name } })} style={[s.card, { borderColor: t.line, flexDirection: "row", justifyContent: "space-between" }]} accessibilityRole="link">
            <Text style={[s.title, { color: t.ink }]}>{c.name}</Text>
            <Text style={{ color: t.muted }}>{c.count} ›</Text>
          </Pressable>
      )}
    />
  );
}
