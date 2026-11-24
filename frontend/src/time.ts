export const HOUR_MS = 60 * 60 * 1000;
export const MINUTE_MS = 60 * 1000;
export const DAY_MS = 24 * HOUR_MS;

export function pad(value: number) {
  return String(value).padStart(2, "0");
}

export function formatUtcLabel(offset: number) {
  return `UTC${offset < 0 ? "−" : "+"}${Math.abs(offset)}`;
}

export function toOffsetDate(date: Date, utcOffset: number) {
  return new Date(date.getTime() + utcOffset * HOUR_MS);
}

export function formatClock(now: Date, utcOffset: number) {
  const shifted = toOffsetDate(now, utcOffset);
  return `${pad(shifted.getUTCHours())}:${pad(shifted.getUTCMinutes())}:${pad(shifted.getUTCSeconds())}`;
}

export function formatDateLine(now: Date, utcOffset: number) {
  const shifted = toOffsetDate(now, utcOffset);
  const weekday = shifted.toLocaleDateString("en-US", { weekday: "long", timeZone: "UTC" });

  return `${pad(shifted.getUTCDate())}/${pad(shifted.getUTCMonth() + 1)}/${shifted.getUTCFullYear()} ${weekday}`;
}

// Figma news cards: "02/01/2026  18:00" (two spaces).
export function formatCardDate(datetimeUtc: string, utcOffset: number) {
  const shifted = toOffsetDate(new Date(datetimeUtc), utcOffset);
  return `${pad(shifted.getUTCDate())}/${pad(shifted.getUTCMonth() + 1)}/${shifted.getUTCFullYear()}  ${pad(
    shifted.getUTCHours()
  )}:${pad(shifted.getUTCMinutes())}`;
}

export function localDayStartUtc(date: Date, utcOffset: number) {
  const shifted = toOffsetDate(date, utcOffset);
  return Date.UTC(shifted.getUTCFullYear(), shifted.getUTCMonth(), shifted.getUTCDate()) - utcOffset * HOUR_MS;
}

// "(UTC −8) Los Angeles (USA)": the label format of the Time Zone lists in Figma ("(UTC  0)" has two spaces).
export function formatZoneLabel(offset: number, city: string) {
  const sign = offset === 0 ? " " : offset < 0 ? "\u2212" : "+";
  return `(UTC ${sign}${Math.abs(offset)}) ${city}`;
}
