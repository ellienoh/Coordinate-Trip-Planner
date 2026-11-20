export interface Notification {
  id: number;
  content: string;
  createdAt: string;
  read: boolean;
}

export interface ApiNotification {
  id: number;
  message: string;
  created_at: string;
}

export interface NotificationResponse {
  read: ApiNotification[];
  not_read: ApiNotification[];
  error?: string;
}