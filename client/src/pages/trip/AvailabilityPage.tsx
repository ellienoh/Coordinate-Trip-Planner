import { useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { API_BASE } from '@/config'

type TripInfo = {
    id: number
    owner_id: number
    owner_username: string
}

type CurrentUser = {
    id: number
    username: string
}

type AvailabilityRange = {
    id: number
    start_date: string
    end_date: string
    preferred: boolean
}

type AvailabilityEntry = {
    username: string
    ranges: AvailabilityRange[]
}

type FormRange = {
    _key: string
    start_date: string
    end_date: string
    preferred: boolean
}

type OverlapWindow = {
    start: string
    end: string
    users: string[]
}

let _key_counter = 0
function next_key() { return String(++_key_counter) }
function empty_range(): FormRange {
    return { _key: next_key(), start_date: '', end_date: '', preferred: false }
}

function add_one_day(iso: string): string {
    const [y, m, d] = iso.split('-').map(Number)
    const date = new Date(y, m - 1, d)
    date.setDate(date.getDate() + 1)
    return [
        date.getFullYear(),
        String(date.getMonth() + 1).padStart(2, '0'),
        String(date.getDate()).padStart(2, '0'),
    ].join('-')
}

function range_to_days(start: string, end: string): Set<string> {
    const days = new Set<string>()
    let d = start
    while (d <= end) {
        days.add(d)
        d = add_one_day(d)
    }
    return days
}

function compute_overlaps(entries: AvailabilityEntry[]): OverlapWindow[] {
    if (entries.length < 2) return []

    const user_days = new Map<string, Set<string>>()
    const all_days = new Set<string>()

    for (const entry of entries) {
        const days = new Set<string>()
        for (const r of entry.ranges) {
            for (const d of range_to_days(r.start_date, r.end_date)) {
                days.add(d)
                all_days.add(d)
            }
        }
        user_days.set(entry.username, days)
    }

    const sorted = Array.from(all_days).sort()
    const windows: OverlapWindow[] = []
    let win_start: string | null = null
    let win_end: string | null = null
    let win_users: string[] = []

    for (const date of sorted) {
        const available = entries
            .filter(e => user_days.get(e.username)!.has(date))
            .map(e => e.username)

        if (available.length >= 2) {
            const consecutive = win_end !== null && add_one_day(win_end) === date
            const same_set =
                available.length === win_users.length &&
                available.every(u => win_users.includes(u))

            if (win_start !== null && consecutive && same_set) {
                win_end = date
            } else {
                if (win_start !== null) {
                    windows.push({ start: win_start, end: win_end as string, users: win_users })
                }
                win_start = date
                win_end = date
                win_users = available
            }
        } else {
            if (win_start !== null) {
                windows.push({ start: win_start, end: win_end as string, users: win_users })
                win_start = null
                win_end = null
                win_users = []
            }
        }
    }

    if (win_start !== null) {
        windows.push({ start: win_start, end: win_end as string, users: win_users })
    }

    return windows
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
    'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

function fmt(iso: string): string {
    const [year, m, d] = iso.split('-').map(Number)
    return `${MONTHS[m - 1]} ${d}, ${year}`
}

export default function AvailabilityPage() {
    const { trip_id } = useParams()
    const [trip, set_trip] = useState<TripInfo | null>(null)
    const [current_user, set_current_user] = useState<CurrentUser | null>(null)
    const [all_entries, set_all_entries] = useState<AvailabilityEntry[]>([])
    const [my_ranges, set_my_ranges] = useState<FormRange[]>([empty_range()])
    const [loading, set_loading] = useState(true)
    const [error, set_error] = useState('')
    const [save_busy, set_save_busy] = useState(false)
    const [save_error, set_save_error] = useState('')
    const [save_ok, set_save_ok] = useState(false)

    useEffect(() => {
        let cancelled = false

        async function load() {
            set_loading(true)
            set_error('')
            try {
                const [trip_res, avail_res, me_res] = await Promise.all([
                    fetch(`${API_BASE}/api/trips/${trip_id}`, { credentials: 'include' }),
                    fetch(`${API_BASE}/api/trips/${trip_id}/availability`, { credentials: 'include' }),
                    fetch(`${API_BASE}/api/auth/me`, { credentials: 'include' }),
                ])

                if (trip_res.status === 401 || avail_res.status === 401) {
                    throw new Error('Please log in to view availability.')
                }
                if (trip_res.status === 403 || avail_res.status === 403) {
                    throw new Error("You don't have access to this trip's availability.")
                }
                if (!trip_res.ok) throw new Error('Failed to load trip.')
                if (!avail_res.ok) throw new Error('Failed to load availability.')

                const trip_data: TripInfo = await trip_res.json()
                const avail_data: { availability: AvailabilityEntry[] } = await avail_res.json()
                const me_data: CurrentUser | null = me_res.ok ? await me_res.json() : null

                if (cancelled) return

                set_trip(trip_data)
                set_all_entries(avail_data.availability)
                set_current_user(me_data)

                if (me_data) {
                    const my_entry = avail_data.availability.find(
                        e => e.username === me_data.username
                    )
                    if (my_entry && my_entry.ranges.length > 0) {
                        set_my_ranges(
                            my_entry.ranges.map(r => ({
                                _key: String(r.id),
                                start_date: r.start_date,
                                end_date: r.end_date,
                                preferred: r.preferred,
                            }))
                        )
                    }
                }
            } catch (err) {
                if (!cancelled) {
                    set_error(err instanceof Error ? err.message : 'Something went wrong.')
                }
            } finally {
                if (!cancelled) set_loading(false)
            }
        }

        load()
        return () => { cancelled = true }
    }, [trip_id])

    function update_range(key: string, field: keyof Omit<FormRange, '_key'>, value: string | boolean) {
        set_my_ranges(prev => prev.map(r => (r._key === key ? { ...r, [field]: value } : r)))
        set_save_ok(false)
    }

    function add_range() {
        set_my_ranges(prev => [...prev, empty_range()])
        set_save_ok(false)
    }

    function remove_range(key: string) {
        set_my_ranges(prev => {
            const next = prev.filter(r => r._key !== key)
            return next.length > 0 ? next : [empty_range()]
        })
        set_save_ok(false)
    }

    const today_iso = new Date().toISOString().slice(0, 10)

    async function handle_save() {
        set_save_error('')
        set_save_ok(false)

        const filled = my_ranges.filter(r => r.start_date || r.end_date)
        for (const r of filled) {
            if (!r.start_date) { set_save_error('Each range needs a start date.'); return }
            if (!r.end_date) { set_save_error('Each range needs an end date.'); return }
            if (r.start_date < today_iso) {
                set_save_error('Start date cannot be in the past.')
                return
            }
            if (r.start_date > r.end_date) {
                set_save_error('Start date cannot be after end date.')
                return
            }
        }

        set_save_busy(true)
        try {
            const res = await fetch(`${API_BASE}/api/trips/${trip_id}/availability`, {
                method: 'PUT',
                credentials: 'include',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    ranges: filled.map(r => ({
                        start_date: r.start_date,
                        end_date: r.end_date,
                        preferred: r.preferred,
                    })),
                }),
            })

            const data = await res.json()
            if (!res.ok) {
                set_save_error(data.error || 'Failed to save.')
                return
            }

            const refresh = await fetch(`${API_BASE}/api/trips/${trip_id}/availability`, {
                credentials: 'include',
            })
            if (refresh.ok) {
                const fresh: { availability: AvailabilityEntry[] } = await refresh.json()
                set_all_entries(fresh.availability)
                if (current_user) {
                    const my_entry = fresh.availability.find(e => e.username === current_user.username)
                    if (my_entry && my_entry.ranges.length > 0) {
                        set_my_ranges(
                            my_entry.ranges.map(r => ({
                                _key: String(r.id),
                                start_date: r.start_date,
                                end_date: r.end_date,
                                preferred: r.preferred,
                            }))
                        )
                    } else {
                        set_my_ranges([empty_range()])
                    }
                }
            }

            set_save_ok(true)
        } catch {
            set_save_error('Failed to save.')
        } finally {
            set_save_busy(false)
        }
    }

    if (loading) return <p className="loading">Loading…</p>
    if (error) return <p className="error">{error}</p>

    const overlaps = compute_overlaps(all_entries)
    const display_entries = trip
        ? [
            ...all_entries.filter(e => e.username === trip.owner_username),
            ...all_entries.filter(e => e.username !== trip.owner_username),
          ]
        : all_entries

    return (
        <div className="availability-page">
            <section className="availability-form-section">
                <h2>My Availability</h2>
                <p className="availability-form-hint">
                    Add the date ranges when you're available to travel.
                </p>

                <div className="availability-ranges-list">
                    {my_ranges.map((r, i) => (
                        <div key={r._key} className="availability-range-row">
                            <div className="availability-range-inputs">
                                <label className="availability-date-label">
                                    From
                                    <input
                                        type="date"
                                        className="availability-date-input"
                                        value={r.start_date}
                                        min={today_iso}
                                        onChange={e => update_range(r._key, 'start_date', e.target.value)}
                                    />
                                </label>
                                <label className="availability-date-label">
                                    To
                                    <input
                                        type="date"
                                        className="availability-date-input"
                                        value={r.end_date}
                                        min={today_iso}
                                        onChange={e => update_range(r._key, 'end_date', e.target.value)}
                                    />
                                </label>
                                <label className="availability-preferred-label">
                                    <input
                                        type="checkbox"
                                        checked={r.preferred}
                                        onChange={e => update_range(r._key, 'preferred', e.target.checked)}
                                    />
                                    Preferred
                                </label>
                                {my_ranges.length > 1 && (
                                    <button
                                        className="availability-remove-range-button"
                                        onClick={() => remove_range(r._key)}
                                        aria-label={`Remove range ${i + 1}`}
                                        type="button"
                                    >
                                        ×
                                    </button>
                                )}
                            </div>
                        </div>
                    ))}
                </div>

                <div className="availability-form-actions">
                    <button
                        className="availability-add-range-button"
                        onClick={add_range}
                        type="button"
                    >
                        + Add Range
                    </button>
                    <button
                        className="availability-save-button"
                        onClick={handle_save}
                        disabled={save_busy}
                        type="button"
                    >
                        {save_busy ? 'Saving…' : 'Save Availability'}
                    </button>
                </div>

                {save_error && <p className="error availability-save-error">{save_error}</p>}
                {save_ok && (
                    <p className="availability-save-success" role="status">
                        Availability saved.
                    </p>
                )}
            </section>

            <section className="availability-group-section">
                <h2>Group Availability</h2>

                {all_entries.length === 0 ? (
                    <p className="availability-empty">No availability submitted yet.</p>
                ) : (
                    <>
                        <div className="availability-user-list">
                            {display_entries.map(entry => (
                                <div key={entry.username} className="availability-user-card">
                                    <div className="availability-user-header">
                                        <span className="availability-user-name">
                                            {entry.username}
                                        </span>
                                        {trip && entry.username === trip.owner_username && (
                                            <span className="participant-role-badge">Owner</span>
                                        )}
                                    </div>
                                    <ul className="availability-range-list">
                                        {entry.ranges.map(r => (
                                            <li
                                                key={r.id}
                                                className={
                                                    'availability-range-chip' +
                                                    (r.preferred ? ' availability-range-chip--preferred' : '')
                                                }
                                            >
                                                <span>{fmt(r.start_date)} – {fmt(r.end_date)}</span>
                                                {r.preferred && (
                                                    <span className="availability-preferred-badge">
                                                        Preferred
                                                    </span>
                                                )}
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            ))}
                        </div>

                        {overlaps.length > 0 && (
                            <div className="availability-overlap-section">
                                <h3>Overlapping Dates</h3>
                                <p className="availability-overlap-hint">
                                    Ranges when multiple participants are available at the same time.
                                </p>
                                <ul className="availability-overlap-list">
                                    {overlaps.map((w, i) => (
                                        <li key={i} className="availability-overlap-window">
                                            <span className="availability-overlap-dates">
                                                {fmt(w.start)} – {fmt(w.end)}
                                            </span>
                                            <span className="availability-overlap-meta">
                                                <span className="availability-overlap-count">
                                                    {w.users.length}
                                                </span>
                                                {' '}{w.users.join(', ')}
                                            </span>
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </>
                )}
            </section>
        </div>
    )
}
