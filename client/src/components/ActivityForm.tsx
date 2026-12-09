import { useState } from "react";
import type { ActivityInput } from "../types/Activity";
import LocationPicker from "./LocationPicker";
import styles from "./ActivityForm.module.css";
import DemoFillButton from "./DemoFillButton";
 
interface Props {
  heading: string;
  initial?: ActivityInput;
  min_date?: string;
  max_date?: string;
  submit_label: string;
  submitting: boolean;
  error: string | null;
  on_submit: (values: ActivityInput) => void;
}
 
const EMPTY: ActivityInput = {
  title: "",
  date: "",
  start_time: "",
  end_time: "",
  location: "",
  note: "",
  latitude: null,
  longitude: null,
};
 
const NOTE_MAX = 500;
 
export default function ActivityForm({
  heading,
  initial = EMPTY, min_date, max_date, submit_label, submitting, error, on_submit,
}: Props) {
  const [values, set_values] = useState<ActivityInput>(() => ({
    ...EMPTY,
    ...initial,
    location: initial.location ?? "",
    note: initial.note ?? "",
    start_time: initial.start_time ?? "",
    end_time: initial.end_time ?? "",
  }));
  const [location_error, set_location_error] = useState<string | null>(null);
  const [time_error, set_time_error] = useState<string | null>(null);
 
  function update(field: "title" | "date" | "start_time" | "end_time" | "note", value: string) {
    set_values(prev => ({ ...prev, [field]: value }));
  }

  function fill_demo() {
    // Stay inside the trip's dates, or the date input would reject it
    const date = min_date || new Date().toISOString().slice(0, 10);
    set_time_error(null);
    set_location_error(null);
    set_values({
      title: "Visit the Art Institute",
      date,
      start_time: "10:00",
      end_time: "12:30",
      // Location text and coordinates together, so it counts as a picked result
      location: "Art Institute of Chicago",
      latitude: 41.8796,
      longitude: -87.6237,
      note: "Buy tickets online the night before.",
    });
  }
 
  function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
 
    const location = values.location.trim();
    const has_pin = values.latitude != null && values.longitude != null;
    const start = values.start_time || "";
    const end = values.end_time || "";
 
    // "HH:MM" strings compare correctly as text
    if (end && !start) {
      set_time_error("Add a start time, or clear the end time.");
      return;
    }
    if (start && end && end <= start) {
      set_time_error("End time must be after the start time.");
      return;
    }
    set_time_error(null);
 
    // Typed something but never picked a search result
    if (location && !has_pin) {
      set_location_error("Pick a location from the search results, or clear it.");
      return;
    }
    set_location_error(null);
 
    on_submit({
      ...values,
      title: values.title.trim(),
      location,
      note: (values.note ?? "").trim(),
      // No text means no location at all, so drop any leftover coordinates
      latitude: location ? values.latitude : null,
      longitude: location ? values.longitude : null,
    });
  }
 
  const note_length = (values.note ?? "").length;
 
  return (
    <form className={`new-trip-form-card ${styles.form}`} onSubmit={handleSubmit}>
      <h1 className="new-trip-header">{heading}</h1>
      <DemoFillButton on_fill={fill_demo} />
 
      <div className={styles.field}>
        <label htmlFor="activity-title-input" className={styles.label}>Title</label>
        <input
          id="activity-title-input"
          className={styles.input}
          type="text"
          placeholder="e.g. Museum visit"
          value={values.title}
          onChange={e => update("title", e.target.value)}
          maxLength={100}
          required
          autoFocus
        />
      </div>
 
      <div className={styles.when_row}>
        <div className={styles.field}>
          <label htmlFor="activity-date-input" className={styles.label}>Date</label>
          <input
            id="activity-date-input"
            className={styles.input}
            type="date"
            min={min_date}
            max={max_date}
            value={values.date}
            onChange={e => update("date", e.target.value)}
            required
          />
        </div>
        <div className={styles.field}>
          <label htmlFor="activity-start-input" className={styles.label}>
            Start <span className={styles.optional}>(optional)</span>
          </label>
          <input
            id="activity-start-input"
            className={styles.input}
            type="time"
            value={values.start_time ?? ""}
            onChange={e => { set_time_error(null); update("start_time", e.target.value); }}
          />
        </div>
        <div className={styles.field}>
          <label htmlFor="activity-end-input" className={styles.label}>
            End <span className={styles.optional}>(optional)</span>
          </label>
          <input
            id="activity-end-input"
            className={styles.input}
            type="time"
            value={values.end_time ?? ""}
            onChange={e => { set_time_error(null); update("end_time", e.target.value); }}
          />
        </div>
      </div>
      {time_error && <p className={`error ${styles.field_error}`}>{time_error}</p>}
 
      <div className={styles.field}>
        <label htmlFor="activity-location-input" className={styles.label}>
          Location <span className={styles.optional}>(optional)</span>
        </label>
        <LocationPicker
          id="activity-location-input"
          location={values.location}
          latitude={values.latitude}
          longitude={values.longitude}
          on_change={next => {
            set_location_error(null);
            set_values(prev => ({ ...prev, ...next }));
          }}
        />
        {location_error && <p className={`error ${styles.field_error}`}>{location_error}</p>}
      </div>
 
      <div className={styles.field}>
        <div className={styles.label_row}>
          <label htmlFor="activity-note-input" className={styles.label}>
            Note <span className={styles.optional}>(optional)</span>
          </label>
          <span className={styles.counter}>{note_length}/{NOTE_MAX}</span>
        </div>
        <textarea
          id="activity-note-input"
          className={`${styles.input} ${styles.textarea}`}
          placeholder="Tickets, reservation numbers, what to bring…"
          value={values.note ?? ""}
          onChange={e => update("note", e.target.value)}
          maxLength={NOTE_MAX}
          rows={4}
        />
      </div>
 
      {error && <p className="error">{error}</p>}
 
      <button className="submit-button" type="submit" disabled={submitting}>
        {submitting ? "Saving..." : submit_label}
      </button>
    </form>
  );
}
 