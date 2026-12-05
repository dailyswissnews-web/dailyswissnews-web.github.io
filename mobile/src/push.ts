// Push notifications (native builds): OneSignal official SDK.
// A tap on a news push opens the article inside the app.
import { router } from "expo-router";
import { LogLevel, NotificationClickEvent, OneSignal } from "react-native-onesignal";
import { ONESIGNAL_APP_ID } from "./config";

let started = false;

export function initPush(): void {
  if (started || !ONESIGNAL_APP_ID) return;
  started = true;
  try {
    if (__DEV__) OneSignal.Debug.setLogLevel(LogLevel.Warn);
    OneSignal.initialize(ONESIGNAL_APP_ID);
    OneSignal.Notifications.addEventListener("click", (e: NotificationClickEvent) => {
      const data = (e.notification.additionalData ?? {}) as { key?: unknown };
      const key = typeof data.key === "string" ? data.key : "";
      if (/^[A-Za-z0-9._-]+$/.test(key)) router.push(`/news/${key}`);
    });
  } catch {
    // no push rather than a broken app
  }
}

/** Asks once for permission (iOS shows its own dialog only the first time). */
export async function askPushPermission(): Promise<void> {
  try {
    if (!started) return;
    if (await OneSignal.Notifications.canRequestPermission()) {
      await OneSignal.Notifications.requestPermission(false);
    }
  } catch { /* ignore */ }
}
