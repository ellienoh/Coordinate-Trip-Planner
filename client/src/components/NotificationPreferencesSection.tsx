import { useEffect, useRef, useState } from "react";
import { API_BASE } from "@/config";

interface Props {
    initial_notif_preference: string;
    email: string;
}

const NOTIF_OPTIONS = [
    {
        value: "site",
        label: "In-app only",
        description: "Receive notifications through Coordinate's notification center.",
    },
    {
        value: "email",
        label: "Email only",
        description: "Receive notifications through email.",
    },
    {
        value: "both",
        label: "Both",
        description: "Receive notifications through email and the notification center.",
    },
];

export default function NotificationPreferencesSection({
    initial_notif_preference,
    email,
}: Props) {
    const [notif_preference, set_notif_preference] = useState(initial_notif_preference);
    const [saving, set_saving] = useState(false);
    const [message, set_message] = useState("");
    const clear_timer = useRef<ReturnType<typeof setTimeout> | null>(null);

    useEffect(() => {
        return () => {
            if (clear_timer.current) clearTimeout(clear_timer.current);
        };
    }, []);

    async function change_preference(value: string) {
        if (saving) return;
        set_message("Saving…");
        set_saving(true);

        const res = await fetch(`${API_BASE}/api/profile`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({ notif_preference: value }),
        });

        set_saving(false);

        if (!res.ok) {
            set_message("Couldn't save your preference.");
            return;
        }

        set_notif_preference(value);

        if (clear_timer.current) clearTimeout(clear_timer.current);
        set_message("Saved.");
        clear_timer.current = setTimeout(() => set_message(""), 3000);
    }

    return (
        <section>
            <h2>Notification Preferences</h2>
            <p>
                Email notifications will be sent to <strong>{email}</strong>.
            </p>
            <div style={{ marginTop: "12px", display: "flex", flexDirection: "column", gap: "10px" }}>
                {NOTIF_OPTIONS.map(option => (
                    <label
                        key={option.value}
                        style={{ display: "flex", alignItems: "flex-start", gap: "8px", cursor: saving ? "default" : "pointer" }}
                    >
                        <input
                            type="radio"
                            name="notif_preference"
                            value={option.value}
                            checked={notif_preference === option.value}
                            disabled={saving}
                            onChange={() => change_preference(option.value)}
                            style={{ marginTop: "4px", flexShrink: 0 }}
                        />
                        <span>
                            <strong>{option.label}</strong>
                            {" — "}
                            {option.description}
                        </span>
                    </label>
                ))}
            </div>
            {message && <p style={{ marginTop: "8px" }}>{message}</p>}
        </section>
    );
}
