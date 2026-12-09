import { Alert, FlatList, Text, View } from "react-native";
import { unsaveArticle, useStore } from "../../src/store";
import { NewsCard, s, useTheme } from "../../src/ui";

/** Saved articles: kept completely on the phone, readable without internet. */
export default function SavedScreen() {
  const t = useTheme();
  const st = useStore();
  if (st.loaded && !st.saved.length) {
    return (
      <View style={[s.center, { backgroundColor: t.bg }]}>
        <Text style={{ fontSize: 40, marginBottom: 8 }}>☆</Text>
        <Text style={[s.leadTitle, { color: t.ink, textAlign: "center" }]}>Noch nichts gespeichert</Text>
        <Text style={{ color: t.muted, textAlign: "center", marginTop: 12, fontSize: 15, lineHeight: 21 }}>
          Tippe in einem Beitrag auf «☆ Merken». Gespeicherte Beiträge kannst du jederzeit lesen – auch ohne Internet.
        </Text>
      </View>
    );
  }
  const remove = (key: string, title: string) =>
    Alert.alert("Entfernen?", title, [
      { text: "Abbrechen", style: "cancel" },
      { text: "Entfernen", style: "destructive", onPress: () => { unsaveArticle(key); } },
    ]);
  return (
    <FlatList
      style={{ backgroundColor: t.bg }}
      data={st.saved}
      keyExtractor={(x) => x.key}
      ListHeaderComponent={<Text style={[s.offline, { color: t.muted }]}>{st.saved.length} gespeichert · offline verfügbar · lange drücken zum Entfernen</Text>}
      renderItem={({ item: x }) => (
        <NewsCard item={x.item} onLongPress={() => remove(x.key, x.item.title)} />
      )}
    />
  );
}
