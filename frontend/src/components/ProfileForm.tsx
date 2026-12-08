import type { ReactNode } from 'react';
import { useForm } from 'react-hook-form';
import {
  EMPLOYMENT_TYPES,
  GENDERS,
  emptyProfileValues,
  todayISO,
  type ProfileFormValues,
} from '../utils/profileForm';

interface Props {
  defaultValues?: ProfileFormValues;
  onSubmit: (values: ProfileFormValues) => void | Promise<void>;
  submitLabel?: string;
  /** Extra content (e.g. the photo picker) rendered above the submit button. */
  children?: ReactNode;
}

const input = 'w-full border border-gray-300 rounded px-3 py-2';
const label = 'block text-sm font-medium text-gray-700 mb-1';
const errorText = 'text-red-600 text-sm mt-1';

const nameRules = {
  validate: (v: string) => {
    const t = v.trim();
    if (!t) return 'Required';
    if (t.length > 100) return 'At most 100 characters';
    return true;
  },
};

export default function ProfileForm({
  defaultValues = emptyProfileValues,
  onSubmit,
  submitLabel = 'Continue',
  children,
}: Props) {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ProfileFormValues>({ defaultValues });

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="bg-white rounded-lg shadow p-6 space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label htmlFor="first_name" className={label}>First name</label>
          <input id="first_name" className={input} {...register('first_name', nameRules)} />
          {errors.first_name && <p className={errorText}>{errors.first_name.message}</p>}
        </div>
        <div>
          <label htmlFor="last_name" className={label}>Last name</label>
          <input id="last_name" className={input} {...register('last_name', nameRules)} />
          {errors.last_name && <p className={errorText}>{errors.last_name.message}</p>}
        </div>
      </div>

      <div>
        <label htmlFor="date_of_birth" className={label}>Date of birth</label>
        <input
          id="date_of_birth"
          type="date"
          max={todayISO()}
          min="1900-01-01"
          className={input}
          {...register('date_of_birth', {
            validate: (v) => !v || (v <= todayISO() && v >= '1900-01-01') || 'Enter a valid past date',
          })}
        />
        {errors.date_of_birth && <p className={errorText}>{errors.date_of_birth.message}</p>}
      </div>

      <div>
        <label htmlFor="gender" className={label}>Gender</label>
        <select id="gender" className={input} {...register('gender')}>
          <option value="">Select…</option>
          {GENDERS.map((g) => (
            <option key={g}>{g}</option>
          ))}
        </select>
      </div>

      <div>
        <label htmlFor="occupation" className={label}>Occupation</label>
        <input
          id="occupation"
          className={input}
          {...register('occupation', { maxLength: { value: 100, message: 'At most 100 characters' } })}
        />
        {errors.occupation && <p className={errorText}>{errors.occupation.message}</p>}
      </div>

      <div>
        <label htmlFor="employment_type" className={label}>Employment type</label>
        <select id="employment_type" className={input} {...register('employment_type')}>
          <option value="">Select…</option>
          {EMPLOYMENT_TYPES.map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
      </div>

      <div>
        <label htmlFor="annual_income" className={label}>Annual income</label>
        <input
          id="annual_income"
          type="number"
          step="0.01"
          inputMode="decimal"
          className={input}
          {...register('annual_income', {
            valueAsNumber: true,
            validate: (v) => {
              if (Number.isNaN(v)) return true; // optional
              if (v < 0) return 'Must be 0 or more';
              if (Math.abs(v * 100 - Math.round(v * 100)) > 1e-6) return 'At most 2 decimal places';
              if (v >= 1e13) return 'Value is too large';
              return true;
            },
          })}
        />
        {errors.annual_income && <p className={errorText}>{errors.annual_income.message}</p>}
      </div>

      <div>
        <label htmlFor="credit_score" className={label}>Credit score (CIBIL, optional)</label>
        <input
          id="credit_score"
          type="number"
          step="1"
          inputMode="numeric"
          placeholder="300 - 900"
          className={input}
          {...register('credit_score', {
            valueAsNumber: true,
            validate: (v) => {
              if (Number.isNaN(v)) return true; // optional
              if (!Number.isInteger(v)) return 'Must be a whole number';
              if (v < 300 || v > 900) return 'Must be between 300 and 900';
              return true;
            },
          })}
        />
        {errors.credit_score && <p className={errorText}>{errors.credit_score.message}</p>}
      </div>

      {children}

      <button
        disabled={isSubmitting}
        className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 disabled:opacity-50"
      >
        {isSubmitting ? 'Please wait…' : submitLabel}
      </button>
    </form>
  );
}
