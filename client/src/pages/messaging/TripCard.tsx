import { formatDate } from "@/utils/TimeFormatter";
import { Link } from "react-router";

export type SharedTrip = {
  id: number;
  name: string;
  start_date: string | null;
  end_date: string | null;
};

export default function TripCard({ trip }: { trip: SharedTrip }) {
  const day = (iso: string) => formatDate(iso.slice(0, 10));

    const dates =
    trip.start_date && trip.end_date
        ? `${day(trip.start_date)} - ${day(trip.end_date)}`
        : trip.start_date
        ? day(trip.start_date)
        : null;

  return (
    <div className="trip-card">
      <span className="trip-card-label">Shared trip</span>
      <strong className="trip-card-name">{trip.name}</strong>
      {dates && <span className="trip-card-dates">{dates}</span>}
      <Link to={`/trips/${trip.id}`} className="trip-card-link">
        Open itinerary
      </Link>
    </div>
  );
}