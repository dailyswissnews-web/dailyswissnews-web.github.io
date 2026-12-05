import { useCallback } from "react";
import { Stack, useLocalSearchParams } from "expo-router";
import { category } from "../../src/api";
import { AdFrame } from "../../src/ads";
import { Feed } from "../../src/ui";

export default function CategoryScreen() {
  const { slug, name } = useLocalSearchParams<{ slug: string; name?: string }>();
  const load = useCallback(() => category(String(slug)), [slug]);
  return (
    <>
      <Stack.Screen options={{ title: name ? String(name) : "Rubrik" }} />
      <AdFrame safeBottom><Feed load={load} /></AdFrame>
    </>
  );
}
