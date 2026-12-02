import { useEffect, useState } from "react";
import { useNavigate } from "react-router";
import { API_BASE } from "@/config";
import styles from "./NotifCenter.module.css";
import { toast } from "react-toastify"
import type { Notification, ApiNotification, NotificationResponse } from "@/types/Notification";

function apiToNotification(notification: ApiNotification, read: boolean): Notification {
  return {
    id: notification.id,
    content: notification.message,
    createdAt: notification.created_at,
    read,
    link: notification.link ?? null,
  };
}

export default function NotifCenter() {
  const navigate = useNavigate();
  const [notifications, set_notifications] = useState<Notification[]>([]);
  const [loading, set_loading] = useState(true);
  const [saving, set_saving] = useState(false);
  const [error, set_error] = useState("");
  const [showUnreadOnly, set_showUnreadOnly] = useState(false);
  const unreadCount = notifications.filter((notification) => !notification.read).length;
  const visibleNotifications = showUnreadOnly
    ? notifications.filter((notification) => !notification.read)
    : notifications;

  useEffect(() => {
    let active = true;
    async function loadNotifications() {
      try {
        const res = await fetch(`${API_BASE}/api/notifs`, { credentials: "include" });
        const data: NotificationResponse = await res.json();
        if (!res.ok) throw new Error(data.error || "Could not load notifications.");
        if (active) {
          set_notifications([
            ...data.read.map((notification) => apiToNotification(notification, true)),
            ...data.not_read.map((notification) => apiToNotification(notification, false)),
          ]);
        }
      } catch (err) {
        if (active) {
          set_error(err instanceof Error ? err.message : "Something went wrong.");
        }
      } finally {
        if (active) set_loading(false);
      }
    }

    void loadNotifications();
    return () => {
      active = false;
    };
  }, []);

  // Check here for reference on creating a notification
  async function handleCreateTestNotification() { // TODO: remove later, just for testing
    set_error("");
    set_saving(true);
    let test_message = "Lorem ipsum dolor sit amet, consectetur adipiscing elit";
    try {
      const res = await fetch(`${API_BASE}/api/notifs`, { // This creates a notif
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          message: test_message,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not create notification.");

      // toast(string) does not create anything in database, but shows a notif popup on screen
      // Check here for guide and styling for customization: https://fkhadra.github.io/react-toastify/addons/use-notification-center
      toast(test_message)

      set_notifications((current) => [...current, apiToNotification(data, false)]);
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      set_saving(false);
    }
  }

  async function handleMarkAsRead(id: number) {
    set_error("");
    set_saving(true);
    try {
      const res = await fetch(`${API_BASE}/api/notifs/${id}/read`, {
        method: "PUT",
        credentials: "include",
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not mark notification as read.");
      set_notifications((current) =>
        current.map((notification) =>
          notification.id === id ? { ...notification, read: true } : notification,
        ),
      );
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      set_saving(false);
    }
  }

  async function handleMarkAllAsRead() {
    set_error("");
    set_saving(true);
    try {
      const res = await fetch(`${API_BASE}/api/notifs/read_all`, {
        method: "PUT",
        credentials: "include",
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not mark all notifications as read.");
      set_notifications((current) =>
        current.map((notification) => ({ ...notification, read: true })),
      );
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      set_saving(false);
    }
  }

  async function handleRemove(id: number) {
    set_error("");
    set_saving(true);
    try {
      const res = await fetch(`${API_BASE}/api/notifs/${id}`, {
        method: "DELETE",
        credentials: "include",
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not remove notification.");
      set_notifications((current) =>
        current.filter((notification) => notification.id !== id),
      );
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      set_saving(false);
    }
  }

  async function handleClearAll() {
    set_error("");
    set_saving(true);
    try {
      const res = await fetch(`${API_BASE}/api/notifs`, {
        method: "DELETE",
        credentials: "include",
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not clear notifications.");
      set_notifications([]);
    } catch (err) {
      set_error(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      set_saving(false);
    }
  }

  async function handleOpen(notification: Notification) {
    if (!notification.link) return;
    if (!notification.read) await handleMarkAsRead(notification.id);
    navigate(notification.link);
  }

  return (
    <section className={styles.page} aria-labelledby="notifications-title">
      <header className={styles.header}>
        <div>
          <h1 id="notifications-title" className={styles.title}>
            Notifications
          </h1>
          <p className={styles.summary}>
            {unreadCount === 0
              ? "You're all caught up."
              : `${unreadCount} unread notification${unreadCount === 1 ? "" : "s"}`}
          </p>
        </div>
        <div className={styles.header_actions}>

          {/* remove later, this is just for testing */}
          <button type="button" onClick={handleCreateTestNotification} disabled={loading || saving}>
            Test: make a new notif
          </button>
          {/* remove later, this is just for testing */}

          <button
            className={styles.secondary_button}
            type="button"
            onClick={handleMarkAllAsRead}
            disabled={loading || saving || unreadCount === 0}
          >
            Mark all as read
          </button>
          <button
            className={styles.clear_button}
            type="button"
            onClick={handleClearAll}
            disabled={loading || saving || notifications.length === 0}
          >
            Clear all
          </button>
        </div>
      </header>

      <div className={styles.toolbar}>
        <label className={styles.filter}>
          <input
            type="checkbox"
            checked={showUnreadOnly}
            onChange={(event) => set_showUnreadOnly(event.target.checked)}
          />
          Show unread only
        </label>
      </div>

      {error && <p className={styles.error} role="alert">{error}</p>}

      {loading ? (
        <p className={styles.empty_state}>Loading notifications...</p>
      ) : error && notifications.length === 0 ? null : (
        visibleNotifications.length === 0 ? (
          <p className={styles.empty_state}>
            {showUnreadOnly
              ? "There are no unread notifications."
              : "No notifications yet."}
          </p>
        ) : (
          <ul className={styles.notification_list}>
            {visibleNotifications.map((notification) => (
              <li
                className={`${styles.notification} ${
                  notification.read ? "" : styles.unread
                }`}
                key={notification.id}
              >
                <span className={styles.status_mark} aria-hidden="true" />
                <div className={styles.notification_body}>
                  <div className={styles.notification_content}>
                    {notification.link ? (
                      <button
                        type="button"
                        className={styles.notification_link}
                        onClick={() => handleOpen(notification)}
                      >
                        {notification.content}
                      </button>
                    ) : (
                      notification.content
                    )}
                  </div>
                  <time
                    className={styles.timestamp}
                    dateTime={new Date(notification.createdAt).toISOString()}
                  >
                    {new Date(notification.createdAt).toLocaleString()}
                  </time>
                </div>
                <div className={styles.notification_actions}>
                  {!notification.read && (
                    <button
                      className={styles.action_button}
                      type="button"
                      onClick={() => handleMarkAsRead(notification.id)}
                      disabled={saving}
                    >
                      Mark as read
                    </button>
                  )}
                  <button
                    className={styles.remove_button}
                    type="button"
                    onClick={() => handleRemove(notification.id)}
                    disabled={saving}
                    aria-label="Remove notification"
                  >
                    Remove
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )
      )}
    </section>
  );
}
