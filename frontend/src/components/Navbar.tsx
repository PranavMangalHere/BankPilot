import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/auth-context';

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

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
