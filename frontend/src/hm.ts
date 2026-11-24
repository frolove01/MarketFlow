// Input validation for the Trading Session fields; the server validates again.
export function parseHm(value: string | null): number | null {
  const match = value?.match(/^([01]\d|2[0-3]):([0-5]\d)$/);
  return match ? Number(match[1]) * 60 + Number(match[2]) : null;
}
