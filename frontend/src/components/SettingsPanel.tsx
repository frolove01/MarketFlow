import { useState, type ReactNode } from "react";
import { SessionTimeField } from "./SessionTimeField";
import { formatUtcLabel, formatZoneLabel } from "../time";
import { parseHm } from "../hm";
import { currenciesForInstruments, instrumentGroups } from "../instruments";
import type { UserPrefs } from "../prefs";
import { timezoneOptions } from "../timezones";

type Section = "timezone" | "session" | "instruments" | "news" | null;

function Disclosure({ id, open, children }: { id: string; open: boolean; children: ReactNode }) {
  return (
    <div id={`settings-${id}`} className="disclosure" data-open={open} aria-hidden={!open} inert={!open}>
      <div>{children}</div>
    </div>
  );
}

type SettingsPanelProps = {
  prefs: UserPrefs;
  // Every call is a real change of a value: it switches the app to custom logic (TZ 4.1, 4.7).
  onChange: (patch: Partial<UserPrefs>) => void;
};

// Geometry and colors: docs/figma-settings-layers.md and docs/figma-settings-measurements.md.
export function SettingsPanel({ prefs, onChange }: SettingsPanelProps) {
  const [section, setSection] = useState<Section>(null);
  const [from, setFrom] = useState(prefs.tradingFrom ?? "");
  const [to, setTo] = useState(prefs.tradingTo ?? "");

  const [sessionVisited, setSessionVisited] = useState(false);
  const currencies = currenciesForInstruments(prefs.instruments);
  const instrumentSummary = currencies
    ? `${prefs.instruments.length} selected · ${currencies.join(" · ")}`
    : "All calendar currencies";

  const toggle = (next: Exclude<Section, null>) => setSection((current) => (current === next ? null : next));

  const fromMinute = parseHm(from);
  const toMinute = parseHm(to);
  const isBlank = from === "" && to === "";
  const sessionError =
    isBlank || (fromMinute !== null && toMinute !== null && fromMinute !== toMinute)
      ? null
      : fromMinute !== null && toMinute !== null
        ? "From and To must differ"
        : "Enter both times, from 00:00 to 23:59";

  function commitSession(nextFrom: string, nextTo: string) {
    const nextFromMinute = parseHm(nextFrom);
    const nextToMinute = parseHm(nextTo);
    if (nextFrom === "" && nextTo === "") {
      if (prefs.tradingFrom !== null || prefs.tradingTo !== null) onChange({ tradingFrom: null, tradingTo: null });
      return;
    }
    if (nextFromMinute === null || nextToMinute === null || nextFromMinute === nextToMinute) return;
    if (nextFrom !== prefs.tradingFrom || nextTo !== prefs.tradingTo) onChange({ tradingFrom: nextFrom, tradingTo: nextTo });
  }

  const row = (id: Exclude<Section, null>, label: string, summary: string) => (
    <button
      className="settings-row"
      aria-label={label}
      aria-description={summary}
      type="button"
      aria-controls={`settings-${id}`}
      aria-expanded={section === id}
      onClick={() => toggle(id)}
    >
      <span className="settings-row-label">
        {label}
        <small>{summary}</small>
      </span>
      <span className="settings-chevron" aria-hidden="true" />
    </button>
  );

  return (
    <section className="settings" aria-label="Trading strategy settings">
      <h1 className="settings-title">Trading strategy settings</h1>

      {row("timezone", "Time Zone (UTC)", formatUtcLabel(prefs.utcOffset))}
      <Disclosure id="timezone" open={section === "timezone"}>
        <ul className="settings-body timezone-list" role="listbox" aria-label="Time Zone (UTC)">
          {timezoneOptions.map((option) => (
            <li key={option.offset}>
              <button
                className={option.offset === prefs.utcOffset ? "timezone-option active" : "timezone-option"}
                type="button"
                role="option"
                aria-selected={option.offset === prefs.utcOffset}
                onClick={() => option.offset !== prefs.utcOffset && onChange({ utcOffset: option.offset })}
              >
                {formatZoneLabel(option.offset, option.label)}
              </button>
            </li>
          ))}
        </ul>
      </Disclosure>

      {row("session", "Your Trading Session", prefs.tradingFrom && prefs.tradingTo
        ? `${prefs.tradingFrom}–${prefs.tradingTo} · ${formatUtcLabel(prefs.utcOffset)}`
        : "10:00–18:00 · UTC+3 (default)")}
      <Disclosure id="session" open={section === "session"}>
        <div className="settings-body session-body" onBlur={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget)) setSessionVisited(true);
        }}>
          <SessionTimeField label="From" value={from} placeholder="10:00" onChange={(value) => {
            setFrom(value);
            commitSession(value, to);
          }} />
          <SessionTimeField label="To" value={to} placeholder="18:00" onChange={(value) => {
            setTo(value);
            commitSession(from, value);
          }} />
          {sessionError && (sessionVisited || (from.length === 5 && to.length === 5)) && <p role="status" className="settings-error">{sessionError}</p>}
        </div>
      </Disclosure>

      {row("instruments", "Market Instruments", instrumentSummary)}
      <Disclosure id="instruments" open={section === "instruments"}>
        {instrumentGroups.map((group) => (
          <div className={`settings-body instrument-group group-${group.name.toLowerCase()}`} key={group.name}>
            <span className="instrument-group-name">{group.name}</span>
            <div className="instrument-buttons">
              {group.items.map((item) => {
                const selected = prefs.instruments.includes(item.id);
                return (
                  <button
                    className={selected ? "instrument selected" : "instrument"}
                    key={item.id}
                    type="button"
                    aria-pressed={selected}
                    onClick={() =>
                      onChange({
                        instruments: selected
                          ? prefs.instruments.filter((id) => id !== item.id)
                          : [...prefs.instruments, item.id]
                      })
                    }
                  >
                    {item.id}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </Disclosure>

      {row("news", "News Notifications", prefs.newsNotifications ? "On · delivery in development" : "Off")}
      <Disclosure id="news" open={section === "news"}>
        <label className="settings-body news-body">
          <input
            className="news-checkbox"
            type="checkbox"
            checked={prefs.newsNotifications}
            onChange={(event) => onChange({ newsNotifications: event.target.checked })}
          />
          <span className="news-text">
            15 minutes before high-impact news
            <small>Telegram delivery is in development.</small>
          </span>
        </label>
      </Disclosure>
    </section>
  );
}
