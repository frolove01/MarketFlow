export type InstrumentGroup = {
  name: "Forex" | "Indices" | "Metals";
  items: { id: string; currencies: string[] }[];
};

// Instruments and currency mapping from Figma annotations (frame 376:735) and TZ 4.5.3; button order as in Figma.
export const instrumentGroups: InstrumentGroup[] = [
  {
    name: "Forex",
    items: [
      { id: "EUR/USD", currencies: ["EUR", "USD"] },
      { id: "GBP/USD", currencies: ["GBP", "USD"] },
      { id: "NZD/USD", currencies: ["NZD", "USD"] },
      { id: "USD/JPY", currencies: ["USD", "JPY"] }
    ]
  },
  {
    name: "Indices",
    items: [
      { id: "US500", currencies: ["USD"] },
      { id: "US100", currencies: ["USD"] },
      { id: "US30", currencies: ["USD"] },
      { id: "GER40", currencies: ["EUR", "USD"] }
    ]
  },
  {
    name: "Metals",
    items: [
      { id: "XAU/USD", currencies: ["USD"] },
      { id: "XAG/USD", currencies: ["USD"] }
    ]
  }
];

const currenciesById = new Map(instrumentGroups.flatMap((group) => group.items.map((item) => [item.id, item.currencies])));

// null means "no instruments selected": no currency filtering (TZ 4.5.3).
export function currenciesForInstruments(ids: string[]): string[] | null {
  if (ids.length === 0) return null;
  return [...new Set(ids.flatMap((id) => currenciesById.get(id) ?? []))];
}
