const timeFormat = new Intl.DateTimeFormat("id-ID", { hour: "2-digit", minute: "2-digit" });
const dayFormat = new Intl.DateTimeFormat("id-ID", { day: "numeric", month: "long", year: "numeric" });
const shortDateFormat = new Intl.DateTimeFormat("id-ID", { day: "2-digit", month: "2-digit", year: "2-digit" });

function daysAgo(iso: string): number {
  const date = new Date(iso);
  const today = new Date();
  const start = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  return Math.round((start(today) - start(date)) / 86_400_000);
}

export function formatTime(iso: string): string {
  return timeFormat.format(new Date(iso));
}


export function formatDay(iso: string): string {
  const days = daysAgo(iso);
  if (days === 0) return "Hari ini";
  if (days === 1) return "Kemarin";
  return dayFormat.format(new Date(iso));
}


export function formatListTime(iso: string): string {
  const days = daysAgo(iso);
  if (days === 0) return formatTime(iso);
  if (days === 1) return "Kemarin";
  return shortDateFormat.format(new Date(iso));
}

export function isSameDay(a: string, b: string): boolean {
  return new Date(a).toDateString() === new Date(b).toDateString();
}
