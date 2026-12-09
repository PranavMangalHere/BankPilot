import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/auth-context';
import { notificationApi } from '../services/api';

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    if (!user) return;
    const poll = () => {
      notificationApi.unreadCount().then((d) => setUnread(d.unread_count)).catch(() => {});
    };
    poll();
    const id = setInterval(poll, 30_000);
    return () => clearInterval(id);
  }, [user]);

  return (
    <nav className="bg-white shadow">
      <div className="container mx-auto px-4 py-3 flex items-center justify-between">
        <Link to="/" className="font-bold text-indigo-600 text-lg">
          BankPilot
        </Link>
        <div className="flex items-center gap-4 text-sm">
          {user ? (
            <>
              <Link to="/profile/create" className="hover:underline">Profile</Link>
              <Link to="/loans/apply" className="hover:underline">Apply</Link>
              <Link to="/dashboard" className="hover:underline">Dashboard</Link>
              <Link to="/branches" className="hover:underline">Book</Link>
              <Link to="/bookings" className="hover:underline">Bookings</Link>
              <Link to="/notifications" className="relative hover:underline">
                Notifications
                {unread > 0 && (
                  <span className="absolute -top-2 -right-3 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">
                    {unread > 9 ? '9+' : unread}
                  </span>
                )}
              </Link>
              <span className="text-gray-500">{user.email}</span>
              <button
                onClick={() => {
                  logout();
                  navigate('/');
                }}
                className="text-red-600 hover:underline"
              >
                Log out
              </button>
            </>
          ) : (
            <Link to="/login" className="text-indigo-600 hover:underline">Log in</Link>
          )}
        </div>
      </div>
    </nav>
  );
}
