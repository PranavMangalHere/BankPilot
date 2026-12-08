import { useObjectUrl } from '../hooks/useObjectUrl';
import { formValuesToProfileInput, type ProfileFormValues } from '../utils/profileForm';

interface Props {
  values: ProfileFormValues;
  photo: File | null;
  onEdit: () => void;
  onConfirm: () => void;
  submitting?: boolean;
  error?: string | null;
  confirmLabel?: string;
}

const formatDate = (iso: string) => {
  // Parse parts manually: new Date('YYYY-MM-DD') is UTC and can shift the day.
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(y, m - 1, d).toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });
};

export default function ProfilePreview({
  values,
  photo,
  onEdit,
  onConfirm,
  submitting = false,
  error,
  confirmLabel = 'Confirm & save',
}: Props) {
  // Show exactly what will be sent: trimmed, blanks as null.
  const data = formValuesToProfileInput(values);

  const photoSrc = useObjectUrl(photo);

  const rows: [string, string | null][] = [
    ['Date of birth', data.date_of_birth ? formatDate(data.date_of_birth) : null],
    ['Gender', data.gender ?? null],
    ['Occupation', data.occupation ?? null],
    ['Employment type', data.employment_type ?? null],
    ['Annual income', data.annual_income != null ? data.annual_income.toLocaleString() : null],
    ['Credit score (self-reported)', data.credit_score != null ? String(data.credit_score) : null],
  ];

  return (
    <div className="bg-white rounded-lg shadow p-6 space-y-5">
      <p className="text-sm text-gray-600">Please check your details before saving.</p>

      <div className="flex items-center gap-4">
        <div className="h-20 w-20 rounded-full bg-gray-100 border border-gray-300 overflow-hidden flex items-center justify-center text-gray-400 text-xs">
          {photoSrc ? <img src={photoSrc} alt="Profile" className="h-full w-full object-cover" /> : 'No photo'}
        </div>
        <h2 className="text-xl font-semibold text-gray-900">
          {data.first_name} {data.last_name}
        </h2>
      </div>

      <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
        {rows.map(([name, value]) => (
          <div key={name}>
            <dt className="text-gray-500">{name}</dt>
            <dd className={value ? 'text-gray-900' : 'text-gray-400'}>{value ?? '—'}</dd>
          </div>
        ))}
      </dl>

      {error && <p className="text-red-600 text-sm">{error}</p>}

      <div className="flex gap-3">
        <button
          type="button"
          onClick={onConfirm}
          disabled={submitting}
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 disabled:opacity-50"
        >
          {submitting ? 'Saving…' : confirmLabel}
        </button>
        <button
          type="button"
          onClick={onEdit}
          disabled={submitting}
          className="border border-gray-300 px-4 py-2 rounded hover:bg-gray-50 disabled:opacity-50"
        >
          Edit
        </button>
      </div>
    </div>
  );
}
