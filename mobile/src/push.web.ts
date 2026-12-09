// Web build: no push notifications.
export function initPush(): void {}
export async function askPushPermission(): Promise<void> {}
export async function getPushEnabled(): Promise<boolean> { return false; }
export async function setPushEnabled(_on: boolean): Promise<boolean> { return false; }
export function setPushTopics(_t: string[], _c: string[]): void {}
