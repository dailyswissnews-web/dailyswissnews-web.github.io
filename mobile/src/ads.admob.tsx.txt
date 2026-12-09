// Ads (native builds): Google AdMob, official SDK only.
// Order: Google consent form (Swiss/EU privacy) -> Apple tracking prompt -> start AdMob.
// Only small banners, never full-screen ads.
import { useEffect, useState } from "react";
import { Platform, StyleSheet, Text, View } from "react-native";
import mobileAds, { AdsConsent, BannerAd, BannerAdSize, TestIds } from "react-native-google-mobile-ads";
import { requestTrackingPermissionsAsync } from "expo-tracking-transparency";
import { AD_UNITS } from "./config";

let ready = false;
let started = false;
const listeners = new Set<(v: boolean) => void>();

export async function initAds(): Promise<void> {
  if (started) return;
  started = true;
  if (!unitId()) return; // no ad units configured: no consent form, no tracking prompt, no ads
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

function unitId(): string {
  if (__DEV__) return TestIds.ADAPTIVE_BANNER;
  return (Platform.OS === "ios" ? AD_UNITS.iosBanner : AD_UNITS.androidBanner) || "";
}

export function AdBanner({ inline = false }: { inline?: boolean }) {
  const [ok, setOk] = useState(ready);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    listeners.add(setOk);
    return () => { listeners.delete(setOk); };
  }, []);
  const id = unitId();
  if (!ok || !id || failed) return null;
  return (
    <View style={s.wrap}>
      <Text style={s.label}>Anzeige</Text>
      <BannerAd
        unitId={id}
        size={inline ? BannerAdSize.INLINE_ADAPTIVE_BANNER : BannerAdSize.ANCHORED_ADAPTIVE_BANNER}
        onAdFailedToLoad={() => setFailed(true)}
      />
    </View>
  );
}

/** Reopens the Google privacy options form (link "Datenschutz-Einstellungen"). */
export async function showPrivacyOptions(): Promise<void> {
  try { await AdsConsent.showPrivacyOptionsForm(); } catch { /* not required in this region */ }
}

const s = StyleSheet.create({
  wrap: { alignItems: "center", paddingVertical: 8 },
  label: { fontSize: 10, color: "#888", marginBottom: 2, letterSpacing: 0.5, textTransform: "uppercase" },
});
