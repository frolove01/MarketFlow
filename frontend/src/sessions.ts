import type { TimeTick, TimelineSession, TradingSession } from "./types";
import { DAY_MS, HOUR_MS, localDayStartUtc, MINUTE_MS, pad, toOffsetDate } from "./time";

// Figma: one hour is 89 px wide, the "now" line sits in the middle of the 390 px frame.
export const PX_PER_HOUR = 89;

// Session boundaries are absolute and defined in UTC+3 (TZ 3.1.5, owner decision 3). Colors from Figma.
export const sessions: TradingSession[] = [
  { name: "Asia", startMinuteUtcPlus3: 2 * 60, endMinuteUtcPlus3: 10 * 60, background: "#d9d9ff" },
  { name: "Frankfurt", startMinuteUtcPlus3: 10 * 60, endMinuteUtcPlus3: 11 * 60, background: "#f0dff5" },
  {
    name: "London",
    startMinuteUtcPlus3: 11 * 60,
    endMinuteUtcPlus3: 16 * 60,
    background: "linear-gradient(180deg, #e4ffdf, #d4f5d1 50%, #d4f5d1)"
  },
  { name: "New York", startMinuteUtcPlus3: 16 * 60, endMinuteUtcPlus3: 20 * 60, background: "#e9d9cf" },
  { name: "Overlap", startMinuteUtcPlus3: 20 * 60, endMinuteUtcPlus3: 26 * 60, background: "#ffe5e6" }
];

export function buildTimelineSessions(now: Date): TimelineSession[] {
  // dayStart is the UTC instant of 00:00 in UTC+3, so session minutes (UTC+3) are added as is.
  const dayStart = localDayStartUtc(now, 3);

  return [-1, 0, 1].flatMap((dayOffset) =>
    sessions.map((session) => {
      const startUtc = dayStart + dayOffset * DAY_MS + session.startMinuteUtcPlus3 * MINUTE_MS;
      const endUtc = dayStart + dayOffset * DAY_MS + session.endMinuteUtcPlus3 * MINUTE_MS;

      return {
        key: `${session.name}-${dayOffset}`,
        ...session,
        left: ((startUtc - now.getTime()) / HOUR_MS) * PX_PER_HOUR,
        width: ((endUtc - startUtc) / HOUR_MS) * PX_PER_HOUR
      };
    })
  );
}

export function buildTimeTicks(now: Date, utcOffset: number): TimeTick[] {
  const firstHour = Math.floor(now.getTime() / HOUR_MS) * HOUR_MS;
  const ticks: TimeTick[] = [];

  for (let i = -4; i <= 5; i += 1) {
    const tickDate = new Date(firstHour + i * HOUR_MS);
    ticks.push({
      key: i,
      left: ((tickDate.getTime() - now.getTime()) / HOUR_MS) * PX_PER_HOUR,
      label: `${pad(toOffsetDate(tickDate, utcOffset).getUTCHours())}:00`
    });
  }

  return ticks;
}
