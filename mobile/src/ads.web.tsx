// Web preview: no AdMob (native only). Same API as ads.tsx.
export async function initAds(): Promise<void> {}
export function AdBanner(_: { position?: "top" | "bottom" }) { return null; }
export function AdFrame({ children }: { children: React.ReactNode; safeBottom?: boolean }) { return <>{children}</>; }
export async function showPrivacyOptions(): Promise<void> {}
