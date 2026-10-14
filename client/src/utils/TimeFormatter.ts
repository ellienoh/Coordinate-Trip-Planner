/** "13:30" to "1:30 PM" */
export function formatTime(time: string): string {
    return new Date(`1970-01-01T${time}`).toLocaleTimeString([], {
        hour: "numeric",
        minute: "2-digit",
    });
}

/** Format a start/end pair as a range, "1:30 PM – 3:00 PM" */
export function formatTimeRange(start: string, end: string): string {
    return `${formatTime(start)} – ${formatTime(end)}`;
}