import { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/auth-context';
import { profileApi, getErrorMessage, photoUrl, type Profile } from '../services/api';
import axios from 'axios';

export default function Dashboard() {
  const { user } = useAuth();
  const location = useLocation();
  const warning = (location.state as { warning?: string } | null)?.warning;
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    profileApi
      .me()
      .then(setProfile)
      .catch((err) => {
        // 404 just means the user has not created a profile yet.
        if (!(axios.isAxiosError(err) && err.response?.status === 404)) {
          setError(getErrorMessage(err));
        }
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="container mx-auto px-4 py-8 space-y-6">
      <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>

      {warning && (
        <p role="alert" className="bg-yellow-50 border border-yellow-300 text-yellow-800 text-sm rounded p-3">
          {warning}
        </p>
      )}

      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold mb-2">Your profile</h2>
        {loading && <p className="text-gray-500">Loading…</p>}
        {error && <p className="text-red-600">{error}</p>}
        {!loading && !error && !profile && (
          <p className="text-gray-600">
            No profile yet.{' '}
            <Link to="/profile/create" className="text-indigo-600 hover:underline">
              Create one →
            </Link>
          </p>
        )}
        {profile && (
          <>
          <div className="flex items-center gap-4 mb-4">
            <div className="h-16 w-16 rounded-full bg-gray-100 border border-gray-300 overflow-hidden flex items-center justify-center text-gray-400 text-xs">
              {profile.profile_photo_url ? (
                <img src={photoUrl(profile.profile_photo_url) ?? ''} alt="Profile" className="h-full w-full object-cover" />
              ) : (
                'No photo'
              )}
            </div>
            <Link to="/profile/edit" className="text-indigo-600 hover:underline text-sm">
              Edit profile
            </Link>
          </div>
          <dl className="grid grid-cols-2 gap-2 text-sm">
            <dt className="text-gray-500">Name</dt>
            <dd>{profile.first_name} {profile.last_name}</dd>
            <dt className="text-gray-500">Email</dt>
            <dd>{user?.email}</dd>
            <dt className="text-gray-500">Occupation</dt>
            <dd>{profile.occupation ?? '—'}</dd>
            <dt className="text-gray-500">Annual income</dt>
            <dd>{profile.annual_income ?? '—'}</dd>
            <dt className="text-gray-500">Credit score</dt>
            <dd>{profile.credit_score ?? 'Not verified'}</dd>
            <dt className="text-gray-500">Status</dt>
            <dd>{profile.profile_status}</dd>
          </dl>
          </>
        )}
      </div>

      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold mb-2">Loans</h2>
        <Link to="/loans/apply" className="text-indigo-600 hover:underline">
          Get loan recommendations →
        </Link>
      </div>
    </div>
  );
}
