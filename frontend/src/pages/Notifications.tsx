import { useEffect, useState } from 'react';
import { notificationApi, type NotificationItem } from '../services/api';

export default function Notifications() {
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    notificationApi.list(1, 50).then((d) => {
      setNotifications(d.notifications);
      setLoading(false);
    });
  };

  useEffect(() => { load(); }, []);

  const markRead = (id: number) => {
    notificationApi.markRead(id).then(load);
  };

  const markAllRead = () => {
    notificationApi.markAllRead().then(load);
  };

  if (loading) return <p className="p-8 text-center text-gray-500">Loading...</p>;

  return (
    <div className="container mx-auto px-4 py-8 max-w-2xl">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Notifications</h1>
        {notifications.some((n) => !n.read_at) && (
          <button
            onClick={markAllRead}
            className="text-sm text-indigo-600 hover:underline"
          >
            Mark all read
          </button>
        )}
      </div>

      {notifications.length === 0 ? (
        <p className="text-gray-500 text-center py-12">No notifications yet.</p>
      ) : (
        <ul className="space-y-3">
          {notifications.map((n) => (
            <li
              key={n.notification_id}
              className={`p-4 rounded-lg border ${
                n.read_at ? 'bg-white border-gray-200' : 'bg-indigo-50 border-indigo-200'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-sm">{n.body}</p>
                  <p className="text-xs text-gray-400 mt-1">
                    {new Date(n.created_at).toLocaleString()}
                  </p>
                </div>
                {!n.read_at && (
                  <button
                    onClick={() => markRead(n.notification_id)}
                    className="text-xs text-indigo-600 hover:underline shrink-0"
                  >
                    Mark read
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
