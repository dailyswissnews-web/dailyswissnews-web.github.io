// Ads (native builds): Google AdMob, official SDK only.
// Order: Google consent form (Swiss/EU privacy) -> Apple tracking prompt -> start AdMob.
// Only small banners, never full-screen ads.
import { useEffect, useState } from "react";
import { Platform, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import mobileAds, { AdsConsent, BannerAd, BannerAdSize, TestIds } from "react-native-google-mobile-ads";
import { requestTrackingPermissionsAsync } from "expo-tracking-transparency";
import { AD_UNITS } from "./config";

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
  useEffect(() => {
    listeners.add(setOk);
    return () => { listeners.delete(setOk); };
  }, []);
  const id = unitId(position);
  if (!ok || !id || failed) return null;
  return (
    <View style={[s.wrap, position === "top" ? s.top : s.bottom]}>
      <Text style={s.label}>Anzeige</Text>
      <BannerAd unitId={id} size={BannerAdSize.ANCHORED_ADAPTIVE_BANNER} onAdFailedToLoad={() => setFailed(true)} />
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
