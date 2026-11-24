export type UserPrefs = {
  utcOffset: number;
  tradingFrom: string | null;
  tradingTo: string | null;
  instruments: string[];
  newsNotifications: boolean;
  customLogicActive: boolean;
};

export const DEFAULT_PREFS: UserPrefs = {
  utcOffset: 3,
  tradingFrom: null,
  tradingTo: null,
  instruments: [],
  newsNotifications: false,
  customLogicActive: false
};

const STORAGE_KEY = "marketflow.prefs.v1";

// Local storage stands in for the server until the frontend is connected to the API (phase 3).
export function loadPrefs(): UserPrefs {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_PREFS;
    return { ...DEFAULT_PREFS, ...(JSON.parse(raw) as Partial<UserPrefs>) };
  } catch {
    return DEFAULT_PREFS;
  }
}

export function savePrefs(prefs: UserPrefs) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
  } catch {
    // storage is optional
  }
}
