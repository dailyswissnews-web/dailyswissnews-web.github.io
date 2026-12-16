// Ads (native builds): Google AdMob, official SDK only.
// Order: Google consent form (Swiss/EU privacy) -> Apple tracking prompt -> start AdMob.
// Only small banners, never full-screen ads.
// Refresh (Lana 16.12.2026: new ad on every tap, else every 60 s while reading), within Google's rules:
// a banner gets a new ad when its screen is opened again (tap on a tab / back) if its ad is at least
// 30 s old, and every 60 s while the screen is on top and the app is in the foreground. Never faster
// than 30 s, never in the background or on a hidden screen, never while the user is on the opened ad.
// AdMob console: automatic refresh for these ad units must stay OFF (refresh is done here, not twice).
import { useCallback, useEffect, useRef, useState } from "react";
import { AppState, Platform, StyleSheet, Text, View } from "react-native";
import { useFocusEffect } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import mobileAds, { AdsConsent, BannerAd, BannerAdSize, TestIds } from "react-native-google-mobile-ads";
import { requestTrackingPermissionsAsync } from "expo-tracking-transparency";
import { AD_UNITS } from "./config";

export const REFRESH_EVERY_MS = 60_000; // while the reader stays on the same screen
export const MIN_GAP_MS = 30_000;       // Google's minimum time between two ads in the same slot

/** Pure rule, unit tested: may this banner request a new ad now? */
export function mayRefresh(now: number, lastRequest: number, visible: boolean, adOpen: boolean): boolean {
  return visible && !adOpen && now - lastRequest >= MIN_GAP_MS;
}

let ready = false;
let started = false;
const listeners = new Set<(v: boolean) => void>();

export async function initAds(): Promise<void> {
  if (started) return;
  started = true;
  if (!unitId("top") && !unitId("bottom")) return; // no ad units configured: no consent form, no tracking prompt, no ads
  try {
    const info = await AdsConsent.gatherConsent();
    if (Platform.OS === "ios") await requestTrackingPermissionsAsync().catch(() => null);
    if (!info.canRequestAds) return;
    await mobileAds().initialize();
    ready = true;
    listeners.forEach((fn) => fn(true));
  } catch {
    // no ads rather than a broken app
  }
}

export type AdPosition = "top" | "bottom";

function unitId(pos: AdPosition = "bottom"): string {
  if (__DEV__) return TestIds.ADAPTIVE_BANNER;
  if (Platform.OS === "ios") return pos === "top" ? AD_UNITS.iosTop : AD_UNITS.iosBottom;
  return (pos === "top" ? AD_UNITS.androidTop : AD_UNITS.androidBottom) || "";
}

/** One fixed banner with an "Anzeige" label and clear spacing to buttons and the tab bar. */
export function AdBanner({ position = "bottom" }: { position?: AdPosition }) {
  const [ok, setOk] = useState(ready);
  const [failed, setFailed] = useState(false);
  const [gen, setGen] = useState(0); // new key = fresh banner view (used after a failed load)
  const banner = useRef<BannerAd>(null);
  const lastRequest = useRef(Date.now());
  const focused = useRef(false);
  const adOpen = useRef(false);
  useEffect(() => {
    listeners.add(setOk);
    return () => { listeners.delete(setOk); };
  }, []);
  useEffect(() => { if (ok) lastRequest.current = Date.now(); }, [ok]); // first ad is requested now
  const id = unitId(position);

  const refresh = useCallback(() => {
    const visible = focused.current && AppState.currentState === "active";
    if (!mayRefresh(Date.now(), lastRequest.current, visible, adOpen.current)) return;
    lastRequest.current = Date.now();
    if (failed || !banner.current) { setFailed(false); setGen((g) => g + 1); }
    else banner.current.load();
  }, [failed]);

  // Screen opened again by a tap (tab, back): new ad if the old one is at least 30 s old.
  // While the screen stays open: a new ad every 60 s, only in the foreground.
  useFocusEffect(useCallback(() => {
    focused.current = true;
    refresh();
    const timer = setInterval(refresh, REFRESH_EVERY_MS);
    const sub = AppState.addEventListener("change", (st) => { if (st === "active") refresh(); });
    return () => { focused.current = false; clearInterval(timer); sub.remove(); };
  }, [refresh]));

  if (!ok || !id || failed) return null;
  return (
    <View style={[s.wrap, position === "top" ? s.top : s.bottom]}>
      <Text style={s.label}>Anzeige</Text>
      <BannerAd
        key={gen}
        ref={banner}
        unitId={id}
        size={BannerAdSize.ANCHORED_ADAPTIVE_BANNER}
        onAdFailedToLoad={() => setFailed(true)}
        onAdOpened={() => { adOpen.current = true; }}
        onAdClosed={() => { adOpen.current = false; lastRequest.current = Date.now(); }}
      />
    </View>
  );
}

/** Reopens the Google privacy options form (link "Datenschutz-Einstellungen"). */
export async function showPrivacyOptions(): Promise<void> {
  try { await AdsConsent.showPrivacyOptionsForm(); } catch { /* not required in this region */ }
}

const s = StyleSheet.create({
  wrap: { alignItems: "center", paddingVertical: 6 },
  // Extra space so the banners never sit directly against the header or the tab bar.
  top: { marginBottom: 8, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: "#8884" },
  bottom: { marginTop: 4, paddingBottom: 10, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: "#8884" },
  label: { fontSize: 10, color: "#888", marginBottom: 2, letterSpacing: 0.5, textTransform: "uppercase" },
});

/** News screen layout: banner on top, content in the middle, banner at the bottom. */
export function AdFrame({ children, safeBottom = false }: { children: React.ReactNode; safeBottom?: boolean }) {
  const insets = useSafeAreaInsets();
  return (
    <View style={{ flex: 1 }}>
      <AdBanner position="top" />
      <View style={{ flex: 1 }}>{children}</View>
      <View style={{ paddingBottom: safeBottom ? insets.bottom : 0 }}><AdBanner position="bottom" /></View>
    </View>
  );
}
