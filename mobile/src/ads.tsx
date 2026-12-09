// Ads are switched off in this version (Lana, 09.12.2026: first release without ads). AdMob code: src/ads.admob.tsx.txt
export async function initAds(): Promise<void> {}
export function AdBanner(_: { position?: "top" | "bottom" }) { return null; }
export function AdFrame({ children }: { children: React.ReactNode; safeBottom?: boolean }) { return <>{children}</>; }
export async function showPrivacyOptions(): Promise<void> {}
