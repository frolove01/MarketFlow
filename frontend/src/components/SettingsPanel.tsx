import { useState } from "react";
import chevron from "../assets/chevron.png";
import { parseHm } from "../hm";
import { instrumentGroups } from "../instruments";
import type { UserPrefs } from "../prefs";
import { timezoneOptions } from "../timezones";
import { formatZoneLabel } from "../time";

type Section = "timezone" | "session" | "instruments" | "news" | null;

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

  const toggle = (next: Exclude<Section, null>) => setSection((current) => (current === next ? null : next));

  const fromMinute = parseHm(from);
  const toMinute = parseHm(to);
  const isBlank = from === "" && to === "";
  const sessionError =
    isBlank || (fromMinute !== null && toMinute !== null && fromMinute !== toMinute)
      ? null
      : fromMinute !== null && toMinute !== null
        ? "From and To must differ"
        : "Use HH:MM (24h) in both fields";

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

  const row = (id: Exclude<Section, null>, label: string, className: string) => (
    <button
      className={`settings-row ${className}`}
      type="button"
      aria-expanded={section === id}
      onClick={() => toggle(id)}
    >
      <span className="settings-row-label">
        {label}
        <span className="settings-chevron-box">
          <img className={section === id ? "settings-chevron open" : "settings-chevron"} src={chevron} alt="" />
        </span>
      </span>
    </button>
  );

  return (
    <section className="settings" aria-label="Trading strategy settings">
      <h1 className="settings-title">Trading strategy settings</h1>

      {row("timezone", "Time Zone (UTC)", "row-timezone")}
      {section === "timezone" && (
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
      )}

      {row("session", "Your Trading Session", "row-session")}
      {section === "session" && (
        <div className="settings-body session-body">
          <label className="session-label session-from">From</label>
          <input
            className="session-field session-from"
            aria-label="From"
            inputMode="numeric"
            placeholder="10:00"
            maxLength={5}
            value={from}
            onChange={(event) => {
              setFrom(event.target.value);
              commitSession(event.target.value, to);
            }}
          />
          <label className="session-label session-to">To</label>
          <input
            className="session-field session-to"
            aria-label="To"
            inputMode="numeric"
            placeholder="18:00"
            maxLength={5}
            value={to}
            onChange={(event) => {
              setTo(event.target.value);
              commitSession(from, event.target.value);
            }}
          />
          {sessionError && <p className="settings-error">{sessionError}</p>}
        </div>
      )}

      {row("instruments", "Market Instruments", "row-instruments")}
      {section === "instruments" &&
        instrumentGroups.map((group) => (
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

      {row("news", "News Notifications", section === "instruments" ? "row-news after-instruments" : "row-news")}
      {section === "news" && (
        <label className="settings-body news-body">
          <input
            className="news-checkbox"
            type="checkbox"
            checked={prefs.newsNotifications}
            onChange={(event) => onChange({ newsNotifications: event.target.checked })}
          />
          <span className="news-text">
            Notify before high-impact news
            <br />
            (15 minutes before release)
          </span>
        </label>
      )}
    </section>
  );
}
