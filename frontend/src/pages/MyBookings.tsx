import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  bookingApi,
  getErrorMessage,
  BOOKING_CANCEL_CUTOFF_HOURS,
  type Booking,
} from '../services/api';

const canCancel = (b: Booking) =>
  b.status === 'booked' &&
  new Date(b.starts_at).getTime() - Date.now() > BOOKING_CANCEL_CUTOFF_HOURS * 3600_000;

export default function MyBookings() {
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = () =>
    bookingApi
      .list()
      .then(setBookings)
      .catch((err) => setError(getErrorMessage(err)))
      .finally(() => setLoading(false));

  useEffect(() => {
    load();
  }, []);

  const cancel = async (id: number) => {
    if (!window.confirm('Cancel this appointment?')) return;
    setBusyId(id);
    setError(null);
    try {
      await bookingApi.cancel(id);
      await load();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <p className="p-8 text-center text-gray-500">Loading…</p>;

  return (
    <div className="container mx-auto px-4 py-8 max-w-2xl space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">My bookings</h1>
        <Link to="/branches" className="text-sm text-indigo-600 hover:underline">
          Book an appointment →
        </Link>
      </div>

      {error && (
        <p role="alert" className="bg-red-50 border border-red-300 text-red-700 text-sm rounded p-3">
          {error}
        </p>
      )}

      {bookings.length === 0 ? (
        <p className="text-gray-500 text-center py-12">No bookings yet.</p>
      ) : (
        <ul className="space-y-3">
          {bookings.map((b) => {
            const active = b.status === 'booked';
            return (
              <li
                key={b.booking_id}
                className={`bg-white rounded-lg shadow p-4 flex justify-between items-start gap-3 ${
                  active ? '' : 'opacity-60'
                }`}
              >
                <div>
                  <p className="font-medium">
                    {new Date(b.starts_at).toLocaleString([], {
                      dateStyle: 'medium',
                      timeStyle: 'short',
                    })}
                  </p>
                  <p className="text-sm text-gray-600">
                    {b.officer_name} · {b.branch_name}
                  </p>
                  <p className="text-sm text-gray-500">
                    {b.application_code} · <span className="capitalize">{b.loan_type}</span> loan
                  </p>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-xs capitalize text-indigo-600 mb-1">{b.status}</p>
                  {active && (
                    <button
                      onClick={() => cancel(b.booking_id)}
                      disabled={!canCancel(b) || busyId === b.booking_id}
                      title={
                        canCancel(b)
                          ? undefined
                          : `Cannot cancel within ${BOOKING_CANCEL_CUTOFF_HOURS} hours of the appointment`
                      }
                      className="text-sm text-red-600 hover:underline disabled:text-gray-400 disabled:no-underline disabled:cursor-not-allowed"
                    >
                      Cancel
                    </button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
