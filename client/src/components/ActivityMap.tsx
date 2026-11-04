import { useEffect } from "react";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import icon from "leaflet/dist/images/marker-icon.png";
import icon_2x from "leaflet/dist/images/marker-icon-2x.png";
import shadow from "leaflet/dist/images/marker-shadow.png";
import type { Activity } from "../types/Activity";
import { formatDate, formatTimeRange } from "../utils/TimeFormatter";
import styles from "./ActivityMap.module.css";

// Vite doesn't bundle Leaflet's default marker images on its own; without this, pins render as broken images
delete (L.Icon.Default.prototype as unknown as { _getIconUrl?: unknown })._getIconUrl;
L.Icon.Default.mergeOptions({ iconUrl: icon, iconRetinaUrl: icon_2x, shadowUrl: shadow });

type Located = Activity & { latitude: number; longitude: number };

function has_coords(a: Activity): a is Located {
  return a.latitude != null && a.longitude != null;
}

function FitBounds({ points }: { points: [number, number][] }) {
  const map = useMap();
  useEffect(() => {
    if (points.length === 1) map.setView(points[0], 14);
    else if (points.length > 1) map.fitBounds(points, { padding: [40, 40] });
  }, [map, points]);
  return null;
}

export default function ActivityMap({ activities }: { activities: Activity[] }) {
  const located = activities.filter(has_coords);
  const points = located.map(a => [a.latitude, a.longitude] as [number, number]);

  if (located.length === 0) {
    return <p className={styles.empty}>No activity locations to show on the map yet.</p>;
  }

  return (
    <MapContainer className={styles.map} center={points[0]} zoom={13} scrollWheelZoom={false}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <FitBounds points={points} />
      {located.map(a => (
        <Marker key={a.id} position={[a.latitude, a.longitude]}>
          <Popup>
            <strong>{a.title}</strong>
            <br />
            {a.location}
            <br />
            {formatDate(a.date)}
            {(a.start_time || a.end_time) && ` · ${formatTimeRange(a.start_time, a.end_time)}`}
          </Popup>
        </Marker>
      ))}
    </MapContainer>
  );
}