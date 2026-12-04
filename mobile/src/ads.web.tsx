// Web preview: no AdMob (native only). Same API as ads.tsx.
export async function initAds(): Promise<void> {}
export function AdBanner(_: { inline?: boolean }) { return null; }
export async function showPrivacyOptions(): Promise<void> {}
