import { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/auth-context';
import { profileApi, loanApi, getErrorMessage, photoUrl, type Profile, type Application } from '../services/api';
import axios from 'axios';

export default function Dashboard() {
  const { user } = useAuth();
  const location = useLocation();
  const warning = (location.state as { warning?: string } | null)?.warning;
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [applications, setApplications] = useState<Application[]>([]);
  const [applicationsLoading, setApplicationsLoading] = useState(true);
  const [applicationsError, setApplicationsError] = useState<string | null>(null);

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

    loanApi
      .myApplications()
      .then(setApplications)
      .catch((err) => setApplicationsError(getErrorMessage(err)))
      .finally(() => setApplicationsLoading(false));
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

      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold mb-2">Your applications</h2>
        {applicationsLoading && <p className="text-gray-500">Loading…</p>}
        {applicationsError && <p className="text-red-600">{applicationsError}</p>}
        {!applicationsLoading && !applicationsError && applications.length === 0 && (
          <p className="text-gray-600">No applications yet.</p>
        )}
        {applications.length > 0 && (
          <ul className="divide-y divide-gray-100">
            {applications.map((a) => (
              <li key={a.application_id} className="py-3 flex justify-between items-start">
                <div>
                  <p className="font-medium">{a.product_name ?? 'Unknown product'}</p>
                  <p className="text-sm text-gray-500">
                    {a.application_code} · {a.loan_amount_requested} over {a.tenure_months_requested} months
                  </p>
                </div>
                <span className="text-sm capitalize text-indigo-600">
                  {a.status.replace('_', ' ')}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
