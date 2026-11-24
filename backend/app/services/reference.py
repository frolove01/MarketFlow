"""Reference data: UTC zones and instruments from Figma (zone "Main"), see docs/API_CONTRACT.md."""

# 16 whole-hour offsets, DST is not tracked (accepted simplification).
TIMEZONES: list[tuple[int, str]] = [
    (-8, "Los Angeles (USA)"),
    (-7, "Denver (USA)"),
    (-6, "Chicago (USA)"),
    (-5, "New York (USA)"),
    (-4, "São Paulo (LATAM)"),
    (0, "London (UK)"),
    (1, "Berlin (EU)"),
    (2, "Kyiv (Eastern Europe)"),
    (3, "Moscow (CIS)"),
    (4, "Dubai (Middle East)"),
    (5, "New Delhi (India)"),
    (6, "Almaty (Central Asia)"),
    (7, "Bangkok (Asia)"),
    (8, "Singapore (Asia)"),
    (9, "Tokyo (Asia)"),
    (10, "Sydney (Australia)"),
]
VALID_UTC_OFFSETS = frozenset(offset for offset, _ in TIMEZONES)

# (group, instrument id, related currencies), TZ 4.5.3 and Figma annotation 376:735.
INSTRUMENT_GROUPS: list[tuple[str, list[tuple[str, tuple[str, ...]]]]] = [
    (
        "Forex",
        [
            ("EUR/USD", ("EUR", "USD")),
            ("GBP/USD", ("GBP", "USD")),
            ("NZD/USD", ("NZD", "USD")),
            ("USD/JPY", ("USD", "JPY")),
        ],
    ),
    (
        "Indices",
        [
            ("GER40", ("EUR", "USD")),
            ("US100", ("USD",)),
            ("US30", ("USD",)),
            ("US500", ("USD",)),
        ],
    ),
    (
        "Metals",
        [
            ("XAU/USD", ("USD",)),
            ("XAG/USD", ("USD",)),
        ],
    ),
]

INSTRUMENT_CURRENCIES: dict[str, tuple[str, ...]] = {
    instrument_id: currencies for _, items in INSTRUMENT_GROUPS for instrument_id, currencies in items
}
INSTRUMENT_ORDER: list[str] = list(INSTRUMENT_CURRENCIES)

DEFAULT_SESSION_FROM = "10:00"
DEFAULT_SESSION_TO = "18:00"
DEFAULT_SESSION_UTC_OFFSET = 3


def currencies_for_instruments(instruments: list[str]) -> list[str] | None:
    """Currencies of the selected instruments; None when nothing is selected (no filtering, TZ 4.5.3)."""
    if not instruments:
        return None
    return sorted({currency for instrument in instruments for currency in INSTRUMENT_CURRENCIES.get(instrument, ())})


def normalize_instruments(instruments: list[str]) -> list[str]:
    """Unique instrument ids in the canonical (Figma) order."""
    selected = set(instruments)
    return [instrument for instrument in INSTRUMENT_ORDER if instrument in selected]
