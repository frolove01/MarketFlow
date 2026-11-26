import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import newsButton from "../assets/news-btn.png";
import newsRing from "../assets/news-btn-ring.svg";
import nowArrow from "../assets/now-arrow.svg";
import { buildTimelineSessions, buildTimeTicks, PX_PER_HOUR } from "../sessions";
import { DAY_MS, formatCardDate, formatClock, formatUtcLabel, HOUR_MS, localDayStartUtc } from "../time";
import type { NewsEvent, TimelineSession } from "../types";

const NEWS_BUTTON_RADIUS = 14;
const LABEL_PADDING = 3;

type TimelineProps = {
  now: Date;
  utcOffset: number;
  events: NewsEvent[];
  isWeekend: boolean;
  showHint: boolean;
  onOpenSettings: () => void;
  openGroup: string | null;
  onToggleGroup: (key: string) => void;
};

export function Timeline({ now, utcOffset, events, isWeekend, showHint, onOpenSettings, openGroup, onToggleGroup }: TimelineProps) {
  const sectionRef = useRef<HTMLElement>(null);
  const [width, setWidth] = useState(390);
  const bands = useMemo(() => buildTimelineSessions(now), [now]);
  const ticks = useMemo(() => buildTimeTicks(now, utcOffset), [now, utcOffset]);

  // Events published at the same moment share one marker and one card list.
  const groups = useMemo(() => {
    const byTime = new Map<string, NewsEvent[]>();
    for (const event of events) {
      if (event.isAllDay) continue; // no release time, nothing to place on the timeline
      byTime.set(event.datetimeUtc, [...(byTime.get(event.datetimeUtc) ?? []), event]);
    }
    return [...byTime.entries()].map(([key, items]) => ({
      key,
      items,
      time: Date.parse(key),
      currencies: [...new Set(items.map((item) => item.currency))].join(" / ")
    })).sort((a, b) => a.time - b.time);
  }, [events]);

  useEffect(() => {
    const element = sectionRef.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setWidth(element.clientWidth));
    observer.observe(element);
    setWidth(element.clientWidth);
    return () => observer.disconnect();
  }, []);

  const nowMs = now.getTime();
  const edge = width / 2 - NEWS_BUTTON_RADIUS;
  const positions = groups.map((group) => ({
    ...group, left: (group.time - nowMs) / HOUR_MS * PX_PER_HOUR
  }));
  const visible = positions.filter((group) => Math.abs(group.left) <= edge);
  const next = positions.find((group) => group.time >= nowMs && group.time <= nowMs + DAY_MS);
  const preview = next && next.left > edge ? next : undefined;
  const openMarker = visible.find((group) => group.key === openGroup)
    ?? (preview?.key === openGroup ? preview : undefined);
  // Keep the closing card in place long enough to return it to its trigger.
  const [closingKey, setClosingKey] = useState<string | null>(null);
  const markerKey = openMarker?.key ?? null;
  useLayoutEffect(() => {
    if (markerKey || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setClosingKey(markerKey);
      return;
    }
    const timeout = window.setTimeout(() => setClosingKey(null), 160);
    return () => window.clearTimeout(timeout);
  }, [markerKey]);
  const card = openMarker ?? positions.find((group) => group.key === closingKey);
  const triggerX = card && Math.abs(card.left) <= edge ? width / 2 + card.left : width - 24;
  const cardWidth = Math.min(258, width - 16);
  const cardLeft = Math.max(8, Math.min(triggerX - cardWidth / 2, width - cardWidth - 8));

  const tomorrow = preview && preview.time >= localDayStartUtc(now, utcOffset) + DAY_MS;
  return (
    <>
      <section className="timeline" aria-label="Trading sessions timeline" ref={sectionRef}>
        {bands.map((band) => (
          <div className="band" data-compact={band.width <= 100} key={band.key} style={{ left: `calc(50% + ${band.left}px)`, width: band.width, background: band.background }}>
            <BandLabel band={band} viewWidth={width} utcOffset={utcOffset} />
          </div>
        ))}

        <div className="top-fade" />
        <div className="now-line" />

        {visible.map((group) => (
          <div className="news-marker" key={group.key} style={{ left: `calc(50% + ${group.left}px)` }}>
            <div className="news-line" />
            <button
              className="news-button"
              type="button"
              aria-label={`News: ${group.currencies}`}
              aria-expanded={openGroup === group.key}
              onClick={() => onToggleGroup(group.key)}
            >
              <span className="news-currency">{group.currencies}</span>
              <img className="news-ring" src={newsRing} alt="" />
              <img className="news-icon" src={newsButton} alt="" />
            </button>
          </div>
        ))}

        {preview && (
          <button className="next-news" type="button" aria-label={`Upcoming news: ${preview.currencies}`}
            aria-expanded={openGroup === preview.key} onClick={() => onToggleGroup(preview.key)}>
            <img src={newsButton} alt="" />
            {tomorrow && "Tomorrow · "}{preview.currencies} · {formatClock(new Date(preview.time), utcOffset).slice(0, 5)}
            <span aria-hidden="true">›</span>
          </button>
        )}

        {showHint && (
          <button type="button" className="hint" aria-label="Open trading settings" onClick={onOpenSettings}>
            <strong>Default trading hours <i aria-hidden="true">›</i></strong>
            <span>10:00–18:00 · UTC+3</span>
          </button>
        )}

        {isWeekend && <div className="weekend-veil" />}
      </section>

      {card && (
        <section className="news-cards" aria-label="High-impact news" aria-hidden={!openMarker}
          inert={!openMarker} data-open={Boolean(openMarker)}
          style={{ left: cardLeft, width: cardWidth, transformOrigin: `${triggerX - cardLeft}px bottom` }}>
          <header>
            <strong>High-impact news</strong>
            <time dateTime={card.key}>{formatCardDate(card.key, utcOffset)} · {formatUtcLabel(utcOffset)}</time>
          </header>
          {card.items.map((event) => (
            <article className="news-card" key={event.id}>
              <span className="card-currency">{event.currency}</span>
              <h2>{event.title}</h2>
            </article>
          ))}
        </section>
      )}

      <div className="axis">
        <div className="axis-blur" />
        {ticks.map((tick) => (
          <span className="axis-label" key={tick.key} style={{ left: `calc(50% + ${tick.left}px)` }}>
            {tick.label}
          </span>
        ))}
      </div>
      <img className="now-arrow" src={nowArrow} alt="" />
    </>
  );
}

// Clamp the whole text box inside the visible part of its own band.
function BandLabel({ band, viewWidth, utcOffset }: { band: TimelineSession; viewWidth: number; utcOffset: number }) {
  const labelRef = useRef<HTMLDivElement>(null);
  const [labelWidth, setLabelWidth] = useState(0);
  useLayoutEffect(() => {
    const element = labelRef.current;
    if (!element) return;
    const measure = () => setLabelWidth(element.getBoundingClientRect().width);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const bandStart = viewWidth / 2 + band.left;
  const leftEdge = Math.max(0, -bandStart);
  const rightEdge = Math.min(band.width, viewWidth - bandStart);
  const active = band.left <= 0 && band.left + band.width > 0;
  const target = active ? -band.left : (leftEdge + rightEdge) / 2;
  // Percentages in translateX use the actual box width, including a font change this frame.
  const offset = `clamp(${LABEL_PADDING}px, calc(${target - leftEdge}px - 50%), calc(${rightEdge - leftEdge - LABEL_PADDING}px - 100%))`;
  const fits = labelWidth > 0 && rightEdge - leftEdge >= labelWidth + 2 * LABEL_PADDING;

  function sessionTime(minute: number) {
    const localMinutes = (minute + (utcOffset - 3) * 60 + 1440) % 1440;
    return `${String(Math.floor(localMinutes / 60)).padStart(2, "0")}:${String(localMinutes % 60).padStart(2, "0")}`;
  }

  return (
    <div ref={labelRef} className="band-label" data-active={active}
      style={{ left: leftEdge, transform: `translateX(${offset})`, visibility: active || fits ? "visible" : "hidden" }}>
      <span className="band-name">{band.name}</span>
      <span className="band-caption">
        {active ? `${sessionTime(band.startMinuteUtcPlus3)}–${sessionTime(band.endMinuteUtcPlus3)}` : "(session)"}
      </span>
    </div>
  );
}
