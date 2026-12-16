// Central settings for the Daily Swiss News app.
export const SITE = "https://dailyswissnews.ch";
export const API = `${SITE}/api/v1`;
export const RED = "#e30613";
export const CONTACT = "dailyswissnews@gmail.com";

export const SOCIAL: [string, string][] = [
  ["X", "https://x.com/DailySwissNews"],
  ["Facebook", "https://www.facebook.com/profile.php?id=61596727485662"],
  ["Instagram", "https://www.instagram.com/dailyswissnews/"],
  ["Telegram", "https://t.me/dailyswissnews"],
  ["YouTube", "https://www.youtube.com/@DailySwissNewsCH"],
];

// AdMob ad unit ids (from Lana's AdMob account). Empty = no ads in release builds.
// Development builds always use Google's official test ads.
// Two fixed banners: one at the top and one at the bottom of news screens,
// each with its own ad unit. No ads inside lists (AdMob placement rules).
export const AD_UNITS = {
  iosTop: "ca-app-pub-1187254754388148/1066587815",
  iosBottom: "ca-app-pub-1187254754388148/5319557974",
  androidTop: "ca-app-pub-1187254754388148/5725249052",
  androidBottom: "ca-app-pub-1187254754388148/8870287147",
};

// Push notifications (OneSignal, free plan). Public app id, not a secret.
// The news bot sends one push per new article with data { key } -> /news/<key>.
export const ONESIGNAL_APP_ID = "d9646e41-c496-4a2d-a589-d3bd22833027";
