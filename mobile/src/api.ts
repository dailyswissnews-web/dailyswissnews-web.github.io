import AsyncStorage from "@react-native-async-storage/async-storage";
import { API } from "./config";

export type Img = { url: string; alt: string; credit: string; symbolbild: boolean; is_photo: boolean };
export type Item = {
  id: string; title: string; summary: string; category: string; category_slug: string; region: string;
  published: string; updated: string | null; url: string; path: string; image: Img; sponsored: boolean; api: string;
};
export type FullItem = Item & {
  body: string[]; key_points: string[]; what_it_means: string;
  sources: { name: string; url: string }[]; image_full: string; tags: string[];
};
export type Category = { name: string; slug: string; count: number; url: string; api: string };

/** File key of an item ("/api/v1/news/<key>.json" -> "<key>"), used in app routes. */
export const itemKey = (it: Pick<Item, "api">) => it.api.split("/").pop()!.replace(/\.json$/, "");

/** Network first; last good copy from the device when offline. */
async function getJSON<T>(path: string): Promise<{ data: T; offline: boolean }> {
  const cacheKey = "api:" + path;
  try {
    const res = await fetch(API + path, { headers: { Accept: "application/json" } });
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = (await res.json()) as T;
    AsyncStorage.setItem(cacheKey, JSON.stringify(data)).catch(() => {});
    return { data, offline: false };
  } catch (err) {
    const cached = await AsyncStorage.getItem(cacheKey).catch(() => null);
    if (cached) return { data: JSON.parse(cached) as T, offline: true };
    throw err;
  }
}

export const latest = () => getJSON<{ generated: string; items: Item[] }>("/latest.json");
export const categories = () => getJSON<{ categories: Category[] }>("/categories.json");
export const category = (slug: string) => getJSON<{ category: string; items: Item[] }>(`/kategorie/${encodeURIComponent(slug)}.json`);
export const article = (key: string) => getJSON<FullItem>(`/news/${encodeURIComponent(key)}.json`);

const MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];

/** "4. Dezember 2026, 11:31" in Swiss time. */
export function fmtDate(iso: string): string {
  const d = new Date(iso);
  try {
    const p = Object.fromEntries(new Intl.DateTimeFormat("de-CH", {
      timeZone: "Europe/Zurich", day: "numeric", month: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false,
    }).formatToParts(d).map((x) => [x.type, x.value]));
    return `${p.day}. ${MONTHS[Number(p.month) - 1]} ${p.year}, ${p.hour}:${p.minute}`;
  } catch {
    return d.toLocaleString();
  }
}
