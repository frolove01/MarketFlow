import type { TimezoneOption } from "./types";

// 16 values from Figma (zone "Main"). Whole-hour offsets, DST is not tracked (accepted simplification).
export const timezoneOptions: TimezoneOption[] = [
  { offset: -8, label: "Los Angeles (USA)" },
  { offset: -7, label: "Denver (USA)" },
  { offset: -6, label: "Chicago (USA)" },
  { offset: -5, label: "New York (USA)" },
  { offset: -4, label: "São Paulo (LATAM)" },
  { offset: 0, label: "London (UK)" },
  { offset: 1, label: "Berlin (EU)" },
  { offset: 2, label: "Kyiv (Eastern Europe)" },
  { offset: 3, label: "Moscow (CIS)" },
  { offset: 4, label: "Dubai (Middle East)" },
  { offset: 5, label: "New Delhi (India)" },
  { offset: 6, label: "Almaty (Central Asia)" },
  { offset: 7, label: "Bangkok (Asia)" },
  { offset: 8, label: "Singapore (Asia)" },
  { offset: 9, label: "Tokyo (Asia)" },
  { offset: 10, label: "Sydney (Australia)" }
];
