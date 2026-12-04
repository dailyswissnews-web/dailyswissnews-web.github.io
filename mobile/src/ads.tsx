// Version 1.0: no ads and no ad SDK in the app (AdMob account pending).
// The AdMob version is kept in ads.admob.tsx.txt and returns in 1.0.1.
export async function initAds(): Promise<void> {}
export function AdBanner(_: { inline?: boolean }) { return null; }
export async function showPrivacyOptions(): Promise<void> {}
