import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import i18n from "../i18n";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

const locale = () => (i18n.language === "ar" ? "ar-EG-u-nu-latn" : "en-GB");
export const TZ = "Africa/Cairo";

export function money(amount: number | string | null | undefined, currency = "EGP", digits = 0) {
  const n = Number(amount ?? 0);
  const formatted = n.toLocaleString(locale(), { minimumFractionDigits: 0, maximumFractionDigits: digits || (n % 1 ? 2 : 0) });
  return `${formatted} ${currency}`;
}

/** Today's date in Cairo as YYYY-MM-DD. */
export function todayISO(offsetDays = 0) {
  const d = new Date(Date.now() + offsetDays * 86400000);
  return new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(d);
}

export function fmtDate(iso: string | null | undefined, opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" }) {
  if (!iso) return "";
  const d = iso.length === 10 ? new Date(iso + "T12:00:00Z") : new Date(iso);
  return d.toLocaleDateString(locale(), { timeZone: iso.length === 10 ? "UTC" : TZ, ...opts });
}

export function fmtDateTime(iso: string) {
  return new Date(iso).toLocaleString(locale(), {
    timeZone: TZ, weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
  });
}

export function fmtTime(t: string | null | undefined) {
  return t ? t.slice(0, 5) : "";
}

/** Convert a UTC ISO timestamp to a value for <input type="datetime-local"> in Cairo time. */
export function toCairoInput(iso: string) {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(new Date(iso));
  const g = (t: string) => parts.find((p) => p.type === t)?.value;
  return `${g("year")}-${g("month")}-${g("day")}T${g("hour")}:${g("minute")}`;
}

export function relativeDays(iso: string | null | undefined) {
  if (!iso) return null;
  const today = new Date(todayISO() + "T00:00:00Z").getTime();
  const d = new Date(iso.slice(0, 10) + "T00:00:00Z").getTime();
  return Math.round((d - today) / 86400000);
}
