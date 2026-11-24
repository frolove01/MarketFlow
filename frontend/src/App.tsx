import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ApiError, fetchEvents, fetchSettings, fetchStatus, hasTelegramAuth, saveSettings, saveUtc } from "./api";
import { Header } from "./components/Header";
import { SettingsPanel } from "./components/SettingsPanel";
import { Timeline } from "./components/Timeline";
import { mockEvents } from "./mockEvents";
import { DEFAULT_PREFS, loadPrefs, savePrefs, type UserPrefs } from "./prefs";
import { HOUR_MS } from "./time";
import type { ApiStatus, NewsEvent } from "./types";

// Development switches: ?mock=1 shows sample events, ?now=<ISO> shifts the header clock and the timeline
// (the status always comes from the server clock, so do not combine ?now with status checks).
const query = new URLSearchParams(window.location.search);
const USE_MOCK_EVENTS = query.get("mock") === "1" || import.meta.env.VITE_USE_MOCK_EVENTS === "true";
const clockStart = query.get("now") ? new Date(query.get("now")!) : null;
const clockOffsetMs = clockStart && !Number.isNaN(clockStart.getTime()) ? clockStart.getTime() - Date.now() : 0;

const STATUS_REFRESH_MS = 20_000; // News and News soon windows are minutes long
const EVENTS_REFRESH_MS = 5 * 60_000;
const EVENTS_WINDOW_HOURS = 4; // the timeline shows about +-2.2 h

function currentTime() {
  return new Date(Date.now() + clockOffsetMs);
}

function changesAnything(current: UserPrefs, patch: Partial<UserPrefs>) {
  return (Object.keys(patch) as (keyof UserPrefs)[]).some(
    (key) => JSON.stringify(patch[key]) !== JSON.stringify(current[key])
  );
}

export function App() {
  const withTelegram = hasTelegramAuth();
  const [now, setNow] = useState(currentTime);
  const [prefs, setPrefs] = useState<UserPrefs>(() => (withTelegram ? DEFAULT_PREFS : loadPrefs()));
  const [prefsReady, setPrefsReady] = useState(!withTelegram);
  const [status, setStatus] = useState<ApiStatus | null>(null);
  const [events, setEvents] = useState<NewsEvent[]>([]);
  const [sessionExpired, setSessionExpired] = useState(false);
  const [isUtcOpen, setUtcOpen] = useState(false);
  const [isSettingsOpen, setSettingsOpen] = useState(false);
  const [openGroup, setOpenGroup] = useState<string | null>(null);
  // Bumped when the server has confirmed a save: status and events are reloaded then, not on the optimistic change.
  const [savedVersion, setSavedVersion] = useState(0);
  const saveQueue = useRef<Promise<unknown>>(Promise.resolve());

  const handleError = useCallback((error: unknown) => {
    if (error instanceof ApiError && error.status === 401) setSessionExpired(true);
  }, []);

  useEffect(() => {
    window.Telegram?.WebApp?.ready();
    window.Telegram?.WebApp?.expand();
    window.Telegram?.WebApp?.setHeaderColor?.("#f0f0f0");
    window.Telegram?.WebApp?.setBackgroundColor?.("#ffffff");

    const timerId = window.setInterval(() => setNow(currentTime()), 1000);
    return () => window.clearInterval(timerId);
  }, []);

  // Settings live on the server for Telegram users and in localStorage otherwise.
  useEffect(() => {
    if (!withTelegram) return;
    const controller = new AbortController();
    fetchSettings(controller.signal)
      .then((loaded) => {
        setPrefs(loaded);
        setPrefsReady(true);
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        handleError(error);
        setPrefsReady(true);
      });
    return () => controller.abort();
  }, [withTelegram, handleError]);

  useEffect(() => {
    if (!withTelegram) savePrefs(prefs);
  }, [withTelegram, prefs]);

  // Market status: computed by the server, polled. Telegram users reload it after each confirmed save; without
  // Telegram the settings are local and the status request carries them.
  const prefsKey = withTelegram ? `saved-${savedVersion}` : JSON.stringify(prefs);
  useEffect(() => {
    if (!prefsReady || sessionExpired) return;
    let controller = new AbortController();

    const load = () => {
      controller.abort();
      controller = new AbortController();
      const { signal } = controller;
      fetchStatus(prefs, signal)
        .then(setStatus)
        .catch((error: unknown) => {
          if (signal.aborted) return;
          handleError(error);
          setStatus(null); // never show a stale status for a trading decision
        });
    };

    load();
    const timerId = window.setInterval(load, STATUS_REFRESH_MS);
    return () => {
      window.clearInterval(timerId);
      controller.abort();
    };
    // prefsKey stands for prefs
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [prefsReady, prefsKey, sessionExpired, handleError]);

  // News around "now"; for Telegram users the server filters by their instruments.
  const instrumentsKey = withTelegram ? `saved-${savedVersion}` : prefs.instruments.join(",");
  useEffect(() => {
    if (!prefsReady || sessionExpired) return;
    if (USE_MOCK_EVENTS) {
      setEvents(mockEvents);
      return;
    }

    let controller = new AbortController();
    const load = () => {
      controller.abort();
      controller = new AbortController();
      const { signal } = controller;
      const centre = new Date();
      fetchEvents(
        new Date(centre.getTime() - EVENTS_WINDOW_HOURS * HOUR_MS),
        new Date(centre.getTime() + EVENTS_WINDOW_HOURS * HOUR_MS),
        prefs,
        signal
      )
        .then(setEvents)
        .catch((error: unknown) => {
          if (signal.aborted) return;
          handleError(error);
          console.warn("Events request failed", error);
          setEvents([]);
        });
    };

    load();
    const timerId = window.setInterval(load, EVENTS_REFRESH_MS);
    return () => {
      window.clearInterval(timerId);
      controller.abort();
    };
    // instrumentsKey stands for the instruments (local) or the saved settings version (Telegram)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [prefsReady, instrumentsKey, sessionExpired, handleError]);

  // Saves are sent one after another so that a slow response cannot overwrite a newer change.
  function persist(save: () => Promise<UserPrefs>) {
    saveQueue.current = saveQueue.current.then(() =>
      save()
        .then((saved) => {
          setPrefs(saved);
          setSavedVersion((version) => version + 1);
        })
        .catch(async (error: unknown) => {
          handleError(error);
          try {
            setPrefs(await fetchSettings()); // drop the optimistic change
            setSavedVersion((version) => version + 1);
          } catch (refetchError) {
            handleError(refetchError);
          }
        })
    );
  }

  // Only Settings changes enable custom logic, and only for a real change (TZ 4.1, 5.1); the server repeats the rule.
  function changeFromSettings(patch: Partial<UserPrefs>) {
    if (!changesAnything(prefs, patch)) return;
    setPrefs((current) => ({ ...current, ...patch, customLogicActive: true }));
    if (withTelegram) persist(() => saveSettings(patch));
  }

  function changeUtcOnMain(offset: number) {
    setUtcOpen(false);
    if (offset === prefs.utcOffset) return;
    setPrefs((current) => ({ ...current, utcOffset: offset }));
    if (withTelegram) persist(() => saveUtc(offset));
  }

  const visibleEvents = useMemo(() => events.filter((event) => event.impact === "HIGH"), [events]);

  return (
    <main className="app">
      <Timeline
        now={now}
        utcOffset={prefs.utcOffset}
        events={visibleEvents}
        isWeekend={status?.code === "WEEKEND"}
        showHint={prefsReady && !prefs.customLogicActive}
        openGroup={openGroup}
        onToggleGroup={(key) => setOpenGroup((current) => (current === key ? null : key))}
      />
      <Header
        now={now}
        utcOffset={prefs.utcOffset}
        status={status}
        isUtcOpen={isUtcOpen}
        isSettingsOpen={isSettingsOpen}
        onToggleUtc={() => {
          setUtcOpen((value) => !value);
          setSettingsOpen(false);
        }}
        onSelectUtc={changeUtcOnMain}
        onToggleSettings={() => {
          setSettingsOpen((value) => !value);
          setUtcOpen(false);
        }}
      />
      {sessionExpired && (
        <p className="session-expired" role="alert">
          Сессия истекла, откройте приложение заново через бота
        </p>
      )}
      {isSettingsOpen && <SettingsPanel prefs={prefs} onChange={changeFromSettings} />}
    </main>
  );
}
