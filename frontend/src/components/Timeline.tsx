import { useEffect, useMemo, useRef, useState } from "react";
import newsButton from "../assets/news-btn.png";
import newsRing from "../assets/news-btn-ring.svg";
import nowArrow from "../assets/now-arrow.svg";
import { buildTimelineSessions, buildTimeTicks, PX_PER_HOUR } from "../sessions";
import { formatCardDate, HOUR_MS } from "../time";
import type { NewsEvent } from "../types";

// Viewport half-width plus margin: markers further away are not rendered.
const VISIBLE_HOURS = 3;
const LABEL_EDGE_MARGIN = 15;

type TimelineProps = {
  now: Date;
  utcOffset: number;
  events: NewsEvent[];
  isWeekend: boolean;
  showHint: boolean;
  openGroup: string | null;
  onToggleGroup: (key: string) => void;
};

export function Timeline({ now, utcOffset, events, isWeekend, showHint, openGroup, onToggleGroup }: TimelineProps) {
  const sectionRef = useRef<HTMLElement>(null);
  const [width, setWidth] = useState(390);
  const bands = useMemo(() => buildTimelineSessions(now), [now]);
  const ticks = useMemo(() => buildTimeTicks(now, utcOffset), [now, utcOffset]);

  // Events published at the same moment share one marker and one card list.
  const groups = useMemo(() => {
    const byTime = new Map<string, NewsEvent[]>();
    for (const event of events) {
      if (event.isAllDay) continue; // no release time, nothing to place on the timeline
      if (Math.abs(new Date(event.datetimeUtc).getTime() - now.getTime()) > VISIBLE_HOURS * HOUR_MS) continue;
      byTime.set(event.datetimeUtc, [...(byTime.get(event.datetimeUtc) ?? []), event]);
    }
    return [...byTime.entries()].map(([key, items]) => ({
      key,
      items,
      left: ((new Date(key).getTime() - now.getTime()) / HOUR_MS) * PX_PER_HOUR
    }));
  }, [events, now]);

  useEffect(() => {
    const element = sectionRef.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setWidth(element.clientWidth));
    observer.observe(element);
    setWidth(element.clientWidth);
    return () => observer.disconnect();
  }, []);

  const openItems = groups.find((group) => group.key === openGroup)?.items ?? [];

  return (
    <>
      <section className="timeline" aria-label="Trading sessions timeline" ref={sectionRef}>
        {bands.map((band) => (
          <div className="band" key={band.key} style={{ left: `calc(50% + ${band.left}px)`, width: band.width, background: band.background }}>
            <BandLabel name={band.name} left={band.left} width={band.width} viewWidth={width} />
          </div>
        ))}

        <div className="top-fade" />
        <div className="now-line" />

        {groups.map((group) => (
          <div className="news-marker" key={group.key} style={{ left: `calc(50% + ${group.left}px)` }}>
            <div className="news-line" />
            <button
              className="news-button"
              type="button"
              aria-label="News"
              aria-expanded={openGroup === group.key}
              onClick={() => onToggleGroup(group.key)}
            >
              <img className="news-ring" src={newsRing} alt="" />
              <img className="news-icon" src={newsButton} alt="" />
            </button>
          </div>
        ))}

        {showHint && (
          <p className="hint">
            <span>{"⚠️ Trading filters unconfigured using default market logic"}</span>
            <span>Set up your trading strategy in Settings</span>
          </p>
        )}

        {isWeekend && <div className="weekend-veil" />}
      </section>

      {openItems.length > 0 && (
        <div className="news-cards">
          {openItems.map((event) => (
            <article className="news-card" key={event.id}>
              <h2>{`${event.title} (${event.currency})`}</h2>
              <time dateTime={event.datetimeUtc}>{formatCardDate(event.datetimeUtc, utcOffset)}</time>
            </article>
          ))}
        </div>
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

// A band cut by a screen edge keeps its label pinned near that edge, partly clipped (Figma frames 1:6, 159:31).
function BandLabel({ name, left, width, viewWidth }: { name: string; left: number; width: number; viewWidth: number }) {
  const bandLeft = viewWidth / 2 + left;
  const visibleLeft = Math.max(0, bandLeft);
  const visibleRight = Math.min(viewWidth, bandLeft + width);
  if (visibleRight - visibleLeft < 20) return null;

  const bandCenter = bandLeft + width / 2;
  const cutLeft = bandLeft < 0;
  const cutRight = bandLeft + width > viewWidth;
  let target = bandCenter;
  if (cutLeft && !cutRight) target = LABEL_EDGE_MARGIN;
  else if (cutRight && !cutLeft) target = viewWidth - LABEL_EDGE_MARGIN;
  else if (cutLeft && cutRight) target = Math.min(viewWidth - LABEL_EDGE_MARGIN, Math.max(LABEL_EDGE_MARGIN, bandCenter));
  const center = Math.min(visibleRight, Math.max(visibleLeft, target));

  return (
    <div className="band-label" style={{ transform: `translateX(calc(-50% + ${center - bandCenter}px))` }}>
      <span className="band-name">{name}</span>
      <span className="band-caption">(session)</span>
    </div>
  );
}
