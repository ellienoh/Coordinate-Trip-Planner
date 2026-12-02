export interface Notification {
  id: number;
  content: string;
  createdAt: string;
  read: boolean;
  link?: string | null;
}

export interface ApiNotification {
  id: number;
  message: string;
  created_at: string;
  link?: string | null;
}

export interface NotificationResponse {
  read: ApiNotification[];
  not_read: ApiNotification[];
  error?: string;
}