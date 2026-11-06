import { useState } from "react";
import type { ActivityInput } from "../types/Activity";
import LocationPicker from "./LocationPicker";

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

  function update(field: keyof ActivityInput, value: string) {
    set_values(prev => ({ ...prev, [field]: value }));
  }

  function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
    e.preventDefault();

    const location = values.location.trim();
    const has_pin = values.latitude != null && values.longitude != null;

    // Typed something but never picked a search result
    if (location && !has_pin) {
      set_location_error("Pick a location from the search results, or clear it.");
      return;
    }

    set_location_error(null);
    on_submit({
      ...values,
      location,
      // No text means no location at all, so drop any leftover coordinates
      latitude: location ? values.latitude : null,
      longitude: location ? values.longitude : null,
    });
  }

  return (
    <form className="new-trip-form-card" onSubmit={handleSubmit}>
      <h1 className="new-trip-header">{heading}</h1>
      <div className="section">
        <label htmlFor="activity-title-input" className="input-label">Title</label>
        <input
          id="activity-title-input"
          type="text"
          placeholder="e.g. Museum visit"
          value={values.title}
          onChange={e => update("title", e.target.value)}
          required />
      </div>

      <div className="row section">
        <div className="row-element">
          <label htmlFor="activity-date-input" className="input-label">Date</label>
          <input
            id="activity-date-input"
            type="date"
            min={min_date}
            max={max_date}
            value={values.date}
            onChange={e => update("date", e.target.value)}
            required />
        </div>
        <div className="row-element">
          <label htmlFor="activity-start-input" className="input-label">Start</label>
          <input
            id="activity-start-input"
            type="time"
            value={values.start_time ?? ""}
            onChange={e => update("start_time", e.target.value)}
          />
        </div>
        <div className="row-element">
          <label htmlFor="activity-end-input" className="input-label">End</label>
          <input
            id="activity-end-input"
            type="time"
            min={values.start_time ?? undefined}
            value={values.end_time ?? ""}
            onChange={e => update("end_time", e.target.value)}
          />
        </div>
      </div>

      <div className="section">
        <label htmlFor="activity-location-input" className="input-label">
          Location (optional)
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
        {location_error && <p className="error">{location_error}</p>}
      </div>

      <label>
        Note (optional)
        <textarea
          value={values.note ?? ""}
          onChange={e => set_values({ ...values, note: e.target.value })}
          maxLength={500}
          rows={3}
        />
      </label>

      {error && <p className="error section">{error}</p>}

      <button className="submit-button" type="submit" disabled={submitting}>
        {submitting ? "Saving..." : submit_label}
      </button>
    </form>
  );
}