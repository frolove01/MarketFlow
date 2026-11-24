export type MarketTone = "green" | "orange" | "red";

// GET /api/v1/me/status and GET /api/v1/status/ (docs/API_CONTRACT.md). The server computes the status.
export type ApiStatus = {
  text: string;
  color: MarketTone;
  code: string;
  utc_offset: number;
  custom_logic_active: boolean;
  session: { from: string; to: string; utc_offset: number; is_default: boolean };
  server_time: string;
};

export type TradingSession = {
  name: string;
  startMinuteUtcPlus3: number;
  endMinuteUtcPlus3: number;
  background: string;
};

export type TimelineSession = TradingSession & {
  key: string;
  left: number;
  width: number;
};

export type TimeTick = {
  key: number;
  left: number;
  label: string;
};

export type TimezoneOption = {
  offset: number;
  label: string;
};

export type NewsEvent = {
  id: string;
  title: string;
  currency: string;
  impact: Impact;
  datetimeUtc: string;
  // All Day / Tentative events have no release time and are not drawn on the timeline
  isAllDay: boolean;
};

export type Impact = "HIGH" | "MEDIUM" | "LOW" | "HOLIDAY";

export type ApiEconomicEvent = {
  id: number | string;
  title: string;
  currency: string;
  impact: Impact;
  datetime_utc: string;
  is_all_day: boolean | null;
};

export type ApiEventsResponse = {
  events: ApiEconomicEvent[];
};

// GET/PUT /api/v1/me/settings
export type ApiSettings = {
  telegram_id: number;
  utc_offset: number;
  trading_from: string | null;
  trading_to: string | null;
  instruments: string[];
  news_notifications: boolean;
  custom_logic_active: boolean;
};
