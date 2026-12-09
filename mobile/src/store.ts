// On-device data: saved articles (full text, readable offline), read history and personal settings.
// Everything stays on the phone (AsyncStorage); nothing is sent to a server.
import { useEffect, useState } from "react";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { FullItem, Item, article, itemKey } from "./api";

export const CANTONS = [
  "Aargau", "Appenzell", "Basel", "Bern", "Freiburg", "Genf", "Glarus", "Graubünden", "Jura", "Luzern",
  "Neuenburg", "Nidwalden", "Obwalden", "Schaffhausen", "Schwyz", "Solothurn", "St. Gallen", "Tessin",
  "Thurgau", "Uri", "Waadt", "Wallis", "Zug", "Zürich",
];
// Extra words that point to a canton (cities, French/Italian names).
const CANTON_WORDS: Record<string, string[]> = {
  Basel: ["Basel", "Bâle"], Bern: ["Bern", "Berne", "Biel", "Thun"], Freiburg: ["Freiburg", "Fribourg"],
  Genf: ["Genf", "Genève", "Geneva"], Graubünden: ["Graubünden", "Chur", "Davos"], Neuenburg: ["Neuenburg", "Neuchâtel"],
  "St. Gallen": ["St. Gallen", "St.Gallen"], Tessin: ["Tessin", "Ticino", "Lugano", "Bellinzona", "Locarno"],
  Waadt: ["Waadt", "Vaud", "Lausanne"], Wallis: ["Wallis", "Valais", "Sion", "Zermatt"], Zürich: ["Zürich", "Winterthur"],
  Luzern: ["Luzern"], Aargau: ["Aargau", "Aarau", "Baden"], Thurgau: ["Thurgau", "Frauenfeld"],
};

export type Prefs = {
  topics: string[];       // category names, e.g. "Politik"
  cantons: string[];      // e.g. "Zürich"
  textScale: number;      // 0.9 .. 1.4
  setupDone: boolean;
};
const DEFAULT_PREFS: Prefs = { topics: [], cantons: [], textScale: 1, setupDone: false };

export type Saved = { key: string; savedAt: string; item: FullItem };

type State = { prefs: Prefs; saved: Saved[]; read: string[]; loaded: boolean };
let state: State = { prefs: DEFAULT_PREFS, saved: [], read: [], loaded: false };
const subs = new Set<() => void>();
const K = { prefs: "dsn:prefs:v1", saved: "dsn:saved:v1", read: "dsn:read:v1" };
const MAX_READ = 500;

function emit(next: Partial<State>) {
  state = { ...state, ...next };
  subs.forEach((fn) => fn());
}

let loading: Promise<void> | null = null;
export function loadStore(): Promise<void> {
  if (!loading) {
    loading = (async () => {
      const [p, s, r] = await Promise.all([K.prefs, K.saved, K.read].map((k) => AsyncStorage.getItem(k).catch(() => null)));
      emit({
        prefs: { ...DEFAULT_PREFS, ...(p ? safeParse(p, {}) : {}) },
        saved: s ? safeParse<Saved[]>(s, []) : [],
        read: r ? safeParse<string[]>(r, []) : [],
        loaded: true,
      });
    })();
  }
  return loading;
}

function safeParse<T>(raw: string, fallback: T): T {
  try { return JSON.parse(raw) as T; } catch { return fallback; }
}

/** React hook: re-renders when any stored value changes. */
export function useStore(): State {
  const [, force] = useState(0);
  useEffect(() => {
    const fn = () => force((n) => n + 1);
    subs.add(fn);
    loadStore();
    return () => { subs.delete(fn); };
  }, []);
  return state;
}

export function getState(): State { return state; }

// ---- settings
export async function setPrefs(patch: Partial<Prefs>): Promise<void> {
  await loadStore();
  const prefs = { ...state.prefs, ...patch };
  emit({ prefs });
  await AsyncStorage.setItem(K.prefs, JSON.stringify(prefs)).catch(() => {});
}

// ---- saved articles
export const isSaved = (key: string) => state.saved.some((x) => x.key === key);

export async function saveArticle(a: FullItem): Promise<void> {
  await loadStore();
  const key = itemKey(a);
  const saved = [{ key, savedAt: new Date().toISOString(), item: a }, ...state.saved.filter((x) => x.key !== key)];
  emit({ saved });
  await AsyncStorage.setItem(K.saved, JSON.stringify(saved)).catch(() => {});
}

export async function unsaveArticle(key: string): Promise<void> {
  await loadStore();
  const saved = state.saved.filter((x) => x.key !== key);
  emit({ saved });
  await AsyncStorage.setItem(K.saved, JSON.stringify(saved)).catch(() => {});
}

export async function toggleSaved(a: FullItem): Promise<boolean> {
  const key = itemKey(a);
  if (isSaved(key)) { await unsaveArticle(key); return false; }
  await saveArticle(a);
  return true;
}

// ---- read history
export const isRead = (key: string) => state.read.includes(key);

export async function markRead(key: string): Promise<void> {
  await loadStore();
  if (state.read.includes(key)) return;
  const read = [key, ...state.read].slice(0, MAX_READ);
  emit({ read });
  await AsyncStorage.setItem(K.read, JSON.stringify(read)).catch(() => {});
}

export async function clearRead(): Promise<void> {
  emit({ read: [] });
  await AsyncStorage.removeItem(K.read).catch(() => {});
}

// ---- personal feed
function mentions(it: Item, canton: string): boolean {
  const words = CANTON_WORDS[canton] ?? [canton];
  const hay = `${it.region} ${it.title} ${it.summary}`;
  return words.some((w) => new RegExp(`(^|[^\\p{L}])${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}($|[^\\p{L}])`, "u").test(hay));
}

export function matchesPrefs(it: Item, p: Prefs): boolean {
  if (!p.topics.length && !p.cantons.length) return true;
  return p.topics.includes(it.category) || p.cantons.some((c) => mentions(it, c));
}

/** Downloads the full text of the given articles so they can be read without internet. */
export async function downloadForOffline(items: Item[], onProgress?: (done: number, total: number) => void): Promise<number> {
  let ok = 0;
  for (let i = 0; i < items.length; i++) {
    try { await article(itemKey(items[i])); ok++; } catch { /* skip */ }
    onProgress?.(i + 1, items.length);
  }
  return ok;
}
