import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  branchApi,
  bookingApi,
  loanApi,
  productApi,
  getErrorMessage,
  type Application,
  type Branch,
  type Officer,
  type Slot,
} from '../services/api';

const OPEN_STATUSES = ['submitted', 'under_review'];

const dateKey = (iso: string) => new Date(iso).toLocaleDateString();
const timeLabel = (iso: string) =>
  new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

export default function Branches() {
  const navigate = useNavigate();
  const [branches, setBranches] = useState<Branch[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [loanTypeByProduct, setLoanTypeByProduct] = useState<Record<number, string>>({});
  const [applicationId, setApplicationId] = useState<number | ''>('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [openBranch, setOpenBranch] = useState<number | null>(null);
  const [officers, setOfficers] = useState<Officer[]>([]);
  const [officersLoading, setOfficersLoading] = useState(false);
  const [openOfficer, setOpenOfficer] = useState<number | null>(null);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [slotsLoading, setSlotsLoading] = useState(false);
  const [booking, setBooking] = useState(false);

  const openApps = useMemo(
    () => applications.filter((a) => OPEN_STATUSES.includes(a.status)),
    [applications],
  );
  const selectedApp = openApps.find((a) => a.application_id === applicationId);
  const loanType = selectedApp?.product_id ? loanTypeByProduct[selectedApp.product_id] : undefined;

  useEffect(() => {
    Promise.all([branchApi.list(), loanApi.myApplications(), productApi.list()])
      .then(([b, a, p]) => {
        setBranches(b);
        setApplications(a);
        setLoanTypeByProduct(Object.fromEntries(p.map((x) => [x.product_id, x.loan_type])));
        const open = a.filter((x) => OPEN_STATUSES.includes(x.status));
        if (open.length === 1) setApplicationId(open[0].application_id);
      })
      .catch((err) => setError(getErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  // Reload officers when the branch or chosen application changes (specialisation sorting).
  useEffect(() => {
    if (openBranch === null) return;
    let cancelled = false;
    setOfficersLoading(true);
    branchApi
      .officers(openBranch, loanType)
      .then((o) => !cancelled && setOfficers(o))
      .catch((err) => !cancelled && setError(getErrorMessage(err)))
      .finally(() => !cancelled && setOfficersLoading(false));
    return () => {
      cancelled = true;
    };
  }, [openBranch, loanType]);

  const toggleBranch = (id: number) => {
    setOpenOfficer(null);
    setSlots([]);
    setOfficers([]);
    setOpenBranch(openBranch === id ? null : id);
  };

  const loadSlots = (officerId: number) => {
    if (openOfficer === officerId) {
      setOpenOfficer(null);
      return;
    }
    setOpenOfficer(officerId);
    setSlots([]);
    setSlotsLoading(true);
    branchApi
      .slots(officerId)
      .then(setSlots)
      .catch((err) => setError(getErrorMessage(err)))
      .finally(() => setSlotsLoading(false));
  };

  const book = async (slot: Slot) => {
    if (applicationId === '') return;
    setBooking(true);
    setError(null);
    try {
      await bookingApi.create({ application_id: applicationId, slot_id: slot.slot_id });
      navigate('/bookings');
    } catch (err) {
      setError(getErrorMessage(err));
      // Slot may have been taken meanwhile: refresh the list.
      branchApi.slots(slot.officer_id).then(setSlots).catch(() => {});
    } finally {
      setBooking(false);
    }
  };

  const slotsByDate = useMemo(() => {
    const groups = new Map<string, Slot[]>();
    for (const s of slots) {
      const k = dateKey(s.starts_at);
      groups.set(k, [...(groups.get(k) ?? []), s]);
    }
    return [...groups.entries()];
  }, [slots]);

  if (loading) return <p className="p-8 text-center text-gray-500">Loading…</p>;

  return (
    <div className="container mx-auto px-4 py-8 max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Book an appointment</h1>
        <Link to="/bookings" className="text-sm text-indigo-600 hover:underline">
          My bookings →
        </Link>
      </div>

      {error && (
        <p role="alert" className="bg-red-50 border border-red-300 text-red-700 text-sm rounded p-3">
          {error}
        </p>
      )}

      {openApps.length === 0 ? (
        <div className="bg-yellow-50 border border-yellow-300 text-yellow-800 text-sm rounded p-4">
          You need an open loan application (submitted or under review) before booking an
          officer.{' '}
          <Link to="/loans/apply" className="text-indigo-600 hover:underline">
            Apply for a loan →
          </Link>
        </div>
      ) : (
        <div className="bg-white rounded-lg shadow p-4">
          <label htmlFor="application" className="block text-sm font-medium mb-1">
            Which application is this appointment for?
          </label>
          <select
            id="application"
            value={applicationId}
            onChange={(e) => setApplicationId(e.target.value ? Number(e.target.value) : '')}
            className="w-full border border-gray-300 rounded p-2 text-sm"
          >
            <option value="">Select an application…</option>
            {openApps.map((a) => (
              <option key={a.application_id} value={a.application_id}>
                {a.application_code} · {a.product_name ?? 'Unknown product'} ({a.status.replace('_', ' ')})
              </option>
            ))}
          </select>
        </div>
      )}

      <ul className="space-y-3">
        {branches.map((b) => (
          <li key={b.branch_id} className="bg-white rounded-lg shadow">
            <button
              onClick={() => toggleBranch(b.branch_id)}
              aria-expanded={openBranch === b.branch_id}
              className="w-full text-left p-4 flex justify-between items-start"
            >
              <span>
                <span className="block font-semibold">{b.name}</span>
                <span className="block text-sm text-gray-500">
                  {b.address}, {b.city} · {b.phone}
                </span>
              </span>
              <span className="text-gray-400">{openBranch === b.branch_id ? '−' : '+'}</span>
            </button>

            {openBranch === b.branch_id && (
              <div className="border-t border-gray-100 p-4 space-y-3">
                {officersLoading && <p className="text-gray-500 text-sm">Loading officers…</p>}
                {!officersLoading && officers.length === 0 && (
                  <p className="text-gray-500 text-sm">No officers available at this branch.</p>
                )}
                {officers.map((o) => {
                  const match = loanType ? o.specialisation.map((s) => s.toLowerCase()).includes(loanType.toLowerCase()) : false;
                  return (
                    <div key={o.officer_id} className="border border-gray-200 rounded p-3">
                      <button
                        onClick={() => loadSlots(o.officer_id)}
                        aria-expanded={openOfficer === o.officer_id}
                        className="w-full text-left flex justify-between items-center"
                      >
                        <span>
                          <span className="font-medium">{o.full_name}</span>
                          <span className="text-xs text-gray-500 ml-2">
                            {o.specialisation.join(', ')}
                          </span>
                        </span>
                        {match && (
                          <span className="text-xs bg-green-100 text-green-700 rounded px-2 py-0.5">
                            Specialist
                          </span>
                        )}
                      </button>

                      {openOfficer === o.officer_id && (
                        <div className="mt-3 space-y-3">
                          {slotsLoading && <p className="text-sm text-gray-500">Loading slots…</p>}
                          {!slotsLoading && slots.length === 0 && (
                            <p className="text-sm text-gray-500">No free slots in the next two weeks.</p>
                          )}
                          {applicationId === '' && slots.length > 0 && (
                            <p className="text-xs text-yellow-700">Select an application above to book.</p>
                          )}
                          {slotsByDate.map(([day, daySlots]) => (
                            <div key={day}>
                              <p className="text-xs font-semibold text-gray-600 mb-1">{day}</p>
                              <div className="flex flex-wrap gap-2">
                                {daySlots.map((s) => (
                                  <button
                                    key={s.slot_id}
                                    disabled={applicationId === '' || booking}
                                    onClick={() => book(s)}
                                    className="px-2 py-1 text-sm border border-indigo-300 text-indigo-700 rounded hover:bg-indigo-50 disabled:opacity-40 disabled:cursor-not-allowed"
                                  >
                                    {timeLabel(s.starts_at)}
                                  </button>
                                ))}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
