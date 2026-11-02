/** "13:30" to "1:30 PM" */
export function formatTime(time: string): string {
    return new Date(`1970-01-01T${time}`).toLocaleTimeString([], {
        hour: "numeric",
        minute: "2-digit",
    });
}

/** Format a start/end pair as a range, "1:30 PM – 3:00 PM" */
export function formatTimeRange(start: string | null, end: string | null): string {
    if (start && end) return `${formatTime(start)} - ${formatTime(end)}`;
    if (start) return `From ${formatTime(start)}`;
    if (end) return `By ${formatTime(end)}`;
    return "";
}

/** Format a date with weekday for ActivityCard, 10/29/2026 gives Thu, Oct 29 · FormattedTime */
export function formatDate(date: string): string {
  const [year, month, day] = date.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
}