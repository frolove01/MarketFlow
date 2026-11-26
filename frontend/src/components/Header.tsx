import chevron from "../assets/chevron.png";
import dotGray from "../assets/dot-gray.svg";
import dotGreen from "../assets/dot-green.svg";
import dotOrange from "../assets/dot-orange.svg";
import dotRed from "../assets/dot-red.svg";
import gear from "../assets/gear.png";
import { timezoneOptions } from "../timezones";
import { formatClock, formatDateLine, formatUtcLabel, formatZoneLabel } from "../time";
import type { ApiStatus, MarketTone } from "../types";

const dots: Record<MarketTone, string> = { green: dotGreen, orange: dotOrange, red: dotRed };

type HeaderProps = {
  now: Date;
  utcOffset: number;
  // null while the server status is not available
  status: ApiStatus | null;
  isUtcOpen: boolean;
  isSettingsOpen: boolean;
  onToggleUtc: () => void;
  onSelectUtc: (offset: number) => void;
  onToggleSettings: () => void;
};

export function Header({
  now,
  utcOffset,
  status,
  isUtcOpen,
  isSettingsOpen,
  onToggleUtc,
  onSelectUtc,
  onToggleSettings
}: HeaderProps) {
  const dateLabel = formatDateLine(now, utcOffset);
  const [date, weekday] = dateLabel.split(" ");
  return (
    <>
      <header className="header">
        <div className="header-blur" />
        <div className="header-row">
          <div className="cell cell-time">{formatClock(now, utcOffset)}</div>
          <button className="cell cell-utc" type="button" aria-expanded={isUtcOpen} onClick={onToggleUtc}>
            <span>{formatUtcLabel(utcOffset)}</span>
            <span className="chevron-box">
              <img className={isUtcOpen ? "chevron open" : "chevron"} src={chevron} alt="" />
            </span>
          </button>
          <div className="cell cell-date" title={dateLabel}>
            <span className="full-date">{dateLabel}</span>
            <span className="short-date">{date} {weekday.slice(0, 3)}</span>
          </div>
          <button
            className="cell cell-gear"
            type="button"
            aria-label="Settings"
            aria-expanded={isSettingsOpen}
            onClick={onToggleSettings}
          >
            <img src={gear} alt="" />
          </button>
        </div>

        {isUtcOpen && (
          <ul className="utc-menu" role="listbox" aria-label="Time Zone (UTC)">
            {timezoneOptions.map((option) => (
              <li key={option.offset}>
                <button
                  className={option.offset === utcOffset ? "utc-option active" : "utc-option"}
                  type="button"
                  role="option"
                  aria-selected={option.offset === utcOffset}
                  onClick={() => onSelectUtc(option.offset)}
                >
                  {formatZoneLabel(option.offset, option.label)}
                </button>
              </li>
            ))}
          </ul>
        )}
      </header>

      <div className="status" role="status">
        {/* "Status unavailable" (gray dot) is outside the TZ and Figma: shown when the server status cannot be loaded */}
        <img className="status-dot" src={status ? dots[status.color] : dotGray} alt="" />
        <span className="status-text">{status ? status.text : "Status unavailable"}</span>
      </div>
    </>
  );
}
