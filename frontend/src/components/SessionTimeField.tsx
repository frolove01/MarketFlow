import { useRef } from "react";

type Props = {
  label: "From" | "To";
  value: string;
  placeholder: string;
  onChange: (value: string) => void;
};

export function SessionTimeField({ label, value, placeholder, onChange }: Props) {
  const hourInput = useRef<HTMLInputElement>(null);
  const minuteInput = useRef<HTMLInputElement>(null);
  const [hour, minute = ""] = value.split(":");
  const [hintHour, hintMinute] = placeholder.split(":");
  const fieldClass = label === "From" ? "session-from" : "session-to";

  function update(h: string, m: string) {
    onChange(h || m ? h + ":" + m : "");
  }

  function enterHour(text: string) {
    if (!/^\d{0,2}$/.test(text)) return;
    // A leading 3–9 can only be a one-digit hour on a 24-hour clock.
    if (/^[3-9]$/.test(text)) {
      update("0" + text, minute);
      minuteInput.current?.focus();
    } else {
      update(text, minute);
      if (text.length === 2) minuteInput.current?.focus();
    }
  }

  return (
    <>
      <label className={`session-label ${fieldClass}`} htmlFor={`hour-${label}`}>{label}</label>
      <div className={`session-field ${fieldClass}`} role="group" aria-label={label}
        onPaste={(event) => {
          const match = event.clipboardData.getData("text").trim().match(/^(\d{1,2}):?(\d{2})$/);
          if (!match) return;
          event.preventDefault();
          minuteInput.current?.focus();
          update(match[1].padStart(2, "0"), match[2]);
        }}
      >
        <input id={`hour-${label}`} ref={hourInput} aria-label={`${label} hours`} inputMode="numeric"
          maxLength={2} value={hour} placeholder={hintHour}
          onFocus={(event) => event.currentTarget.select()}
          onChange={(event) => enterHour(event.target.value)}
          onBlur={(event) => {
            if (hour.length === 1 && event.currentTarget.value === hour) update(hour.padStart(2, "0"), minute);
          }}
          onKeyDown={(event) => {
            if (event.key === ":" || event.key === "ArrowRight" && event.currentTarget.selectionStart === hour.length) {
              event.preventDefault();
              minuteInput.current?.focus();
            }
          }}
        />
        <span aria-hidden="true">:</span>
        <input ref={minuteInput} aria-label={`${label} minutes`} inputMode="numeric"
          maxLength={2} value={minute} placeholder={hintMinute}
          onFocus={(event) => event.currentTarget.select()}
          onChange={(event) => {
            if (/^\d{0,2}$/.test(event.target.value)) update(hour, event.target.value);
          }}
          onKeyDown={(event) => {
            if (event.key === ":") event.preventDefault();
            if ((event.key === "Backspace" && !minute) ||
                (event.key === "ArrowLeft" && event.currentTarget.selectionEnd === 0)) {
              event.preventDefault();
              hourInput.current?.focus();
            }
          }}
        />
      </div>
    </>
  );
}
