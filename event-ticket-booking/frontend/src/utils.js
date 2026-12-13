/** The API stores times as naive UTC, so treat strings without a zone as UTC. */
export function parseUTC(value) {
  if (!value) return null;
  const hasZone = /Z$|[+-]\d{2}:\d{2}$/.test(value);
  return new Date(hasZone ? value : value + "Z");
}

export function formatDate(value) {
  const d = parseUTC(value);
  return d
    ? d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })
    : "";
}

export const money = (n) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(n);

export const hasStarted = (value) => parseUTC(value) <= new Date();

/** Friendly countdown such as "in 3 days". */
export function timeUntil(value) {
  const ms = parseUTC(value) - new Date();
  if (ms <= 0) return "Started";
  const minutes = Math.floor(ms / 60000);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);
  if (days >= 1) return `in ${days} day${days > 1 ? "s" : ""}`;
  if (hours >= 1) return `in ${hours} hr`;
  return `in ${minutes} min`;
}

/** UTC string from the API -> value for <input type="datetime-local"> (local time). */
export function toLocalInput(value) {
  const d = parseUTC(value);
  const pad = (x) => String(x).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(
    d.getHours()
  )}:${pad(d.getMinutes())}`;
}

/** datetime-local value (local time) -> ISO string in UTC for the API. */
export const fromLocalInput = (value) => new Date(value).toISOString();

export const CATEGORIES = ["concert", "conference", "sports", "theatre"];