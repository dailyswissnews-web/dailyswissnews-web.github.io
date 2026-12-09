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

/** Whether this phone currently receives news pushes. */
export async function getPushEnabled(): Promise<boolean> {
  try {
    if (!started) return false;
    const perm = await OneSignal.Notifications.getPermissionAsync();
    const opted = await OneSignal.User.pushSubscription.getOptedInAsync();
    return perm && opted;
  } catch { return false; }
}

/** Switches news pushes on or off for this phone. Returns the new state. */
export async function setPushEnabled(on: boolean): Promise<boolean> {
  try {
    if (!started) return false;
    if (on) {
      if (!(await OneSignal.Notifications.getPermissionAsync())) {
        await OneSignal.Notifications.requestPermission(true);
      }
      OneSignal.User.pushSubscription.optIn();
    } else {
      OneSignal.User.pushSubscription.optOut();
    }
  } catch { /* ignore */ }
  return getPushEnabled();
}

/** Stores the chosen topics/cantons as push tags so news pushes can follow them. */
export function setPushTopics(topics: string[], cantons: string[]): void {
  try {
    if (!started) return;
    const tags: Record<string, string> = {};
    for (const t of topics) tags["topic_" + slug(t)] = "1";
    for (const c of cantons) tags["canton_" + slug(c)] = "1";
    OneSignal.User.getTags().then((old) => {
      const stale = Object.keys(old ?? {}).filter((k) => /^(topic|canton)_/.test(k) && !(k in tags));
      if (stale.length) OneSignal.User.removeTags(stale);
      if (Object.keys(tags).length) OneSignal.User.addTags(tags);
    }).catch(() => {});
  } catch { /* ignore */ }
}

const slug = (s: string) => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, "_");
