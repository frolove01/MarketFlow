import { currenciesForInstruments } from "./instruments";
import type { UserPrefs } from "./prefs";
import type { ApiEventsResponse, ApiSettings, ApiStatus, NewsEvent } from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string
  ) {
    super(message);
  }
}

// Read at call time: Telegram injects `initData` before the app starts, but tests may set it later.
function initData() {
  return window.Telegram?.WebApp?.initData ?? "";
}

// Without Telegram initData (development in a browser) the app uses local settings and public endpoints.
export function hasTelegramAuth() {
  return Boolean(initData());
}

async function request<T>(path: string, init: RequestInit = {}, signal?: AbortSignal): Promise<T> {
  const headers: Record<string, string> = {};
  if (init.body) headers["Content-Type"] = "application/json";
  if (initData()) headers.Authorization = `tma ${initData()}`;

  const response = await fetch(`${API_BASE_URL}${path}`, { ...init, headers, signal });
  if (!response.ok) throw new ApiError(response.status, `${init.method ?? "GET"} ${path} failed: ${response.status}`);
  return (await response.json()) as T;
}

function fromApiSettings(settings: ApiSettings): UserPrefs {
  return {
    utcOffset: settings.utc_offset,
    tradingFrom: settings.trading_from,
    tradingTo: settings.trading_to,
    instruments: settings.instruments,
    newsNotifications: settings.news_notifications,
    customLogicActive: settings.custom_logic_active
  };
}

export async function fetchSettings(signal?: AbortSignal) {
  return fromApiSettings(await request<ApiSettings>("/api/v1/me/settings", {}, signal));
}

// Settings screen: only the changed fields are sent; the server decides whether custom logic switches on.
export async function saveSettings(patch: Partial<UserPrefs>) {
  const body: Record<string, unknown> = {};
  if (patch.utcOffset !== undefined) body.utc_offset = patch.utcOffset;
  if ("tradingFrom" in patch || "tradingTo" in patch) {
    body.trading_from = patch.tradingFrom ?? null;
    body.trading_to = patch.tradingTo ?? null;
  }
  if (patch.instruments !== undefined) body.instruments = patch.instruments;
  if (patch.newsNotifications !== undefined) body.news_notifications = patch.newsNotifications;

  return fromApiSettings(await request<ApiSettings>("/api/v1/me/settings", { method: "PUT", body: JSON.stringify(body) }));
}

// UTC picker on the main screen: does not switch to custom logic.
export async function saveUtc(utcOffset: number) {
  return fromApiSettings(
    await request<ApiSettings>("/api/v1/me/utc", { method: "PUT", body: JSON.stringify({ utc_offset: utcOffset }) })
  );
}

export function fetchStatus(prefs: UserPrefs, signal?: AbortSignal) {
  if (hasTelegramAuth()) return request<ApiStatus>("/api/v1/me/status", {}, signal);

  const params = new URLSearchParams({ utc_offset: String(prefs.utcOffset) });
  if (prefs.customLogicActive) {
    params.set("custom_logic_active", "true");
    if (prefs.tradingFrom && prefs.tradingTo) {
      params.set("trading_from", prefs.tradingFrom);
      params.set("trading_to", prefs.tradingTo);
    }
    if (prefs.instruments.length > 0) params.set("instruments", prefs.instruments.join(","));
  }
  return request<ApiStatus>(`/api/v1/status/?${params.toString()}`, {}, signal);
}

export async function fetchEvents(from: Date, to: Date, prefs: UserPrefs, signal?: AbortSignal): Promise<NewsEvent[]> {
  const params = new URLSearchParams({ from: from.toISOString(), to: to.toISOString() });
  let path: string;

  if (hasTelegramAuth()) {
    params.set("limit", "200");
    path = `/api/v1/me/events?${params.toString()}`; // filtered by the user's instruments on the server
  } else {
    params.set("limit", "100");
    const currencies = currenciesForInstruments(prefs.instruments);
    if (currencies) params.set("currency", currencies.join(","));
    path = `/api/v1/events/?${params.toString()}`;
  }

  const data = await request<ApiEventsResponse>(path, {}, signal);
  return data.events.map((event) => ({
    id: String(event.id),
    title: event.title,
    currency: event.currency,
    impact: event.impact,
    datetimeUtc: event.datetime_utc,
    isAllDay: Boolean(event.is_all_day)
  }));
}
