import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useNavigate } from 'react-router-dom';
import { profileApi, getErrorMessage } from '../services/api';

interface ProfileForm {
  first_name: string;
  last_name: string;
  date_of_birth?: string;
  gender?: string;
  occupation?: string;
  annual_income?: number;
  employment_type?: string;
}

const input = 'w-full border border-gray-300 rounded px-3 py-2';
const label = 'block text-sm font-medium text-gray-700 mb-1';

export default function ProfileCreate() {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ProfileForm>();

  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (data: ProfileForm) => {
    setError(null);
    try {
      await profileApi.create({
        ...data,
        // Empty optional fields must be null, not empty string or NaN.
        date_of_birth: data.date_of_birth || null,
        gender: data.gender || null,
        occupation: data.occupation || null,
        employment_type: data.employment_type || null,
        annual_income: Number.isNaN(data.annual_income) ? null : data.annual_income,
      });
      navigate('/dashboard');
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-xl">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Create Profile</h1>
      <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-lg shadow p-6 space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className={label}>First name</label>
            <input className={input} {...register('first_name', { required: 'Required', maxLength: 100 })} />
            {errors.first_name && <p className="text-red-600 text-sm">{errors.first_name.message}</p>}
          </div>
          <div>
            <label className={label}>Last name</label>
            <input className={input} {...register('last_name', { required: 'Required', maxLength: 100 })} />
            {errors.last_name && <p className="text-red-600 text-sm">{errors.last_name.message}</p>}
          </div>
        </div>
        <div>
          <label className={label}>Date of birth</label>
          <input type="date" className={input} {...register('date_of_birth')} />
        </div>
        <div>
          <label className={label}>Gender</label>
          <select className={input} {...register('gender')}>
            <option value="">Select…</option>
            <option>Male</option>
            <option>Female</option>
            <option>Other</option>
          </select>
        </div>
        <div>
          <label className={label}>Occupation</label>
          <input className={input} {...register('occupation')} />
        </div>
        <div>
          <label className={label}>Employment type</label>
          <select className={input} {...register('employment_type')}>
            <option value="">Select…</option>
            <option>Salaried</option>
            <option>Self-employed</option>
            <option>Business</option>
          </select>
        </div>
        <div>
          <label className={label}>Annual income</label>
          <input
            type="number"
            step="0.01"
            className={input}
            {...register('annual_income', { valueAsNumber: true, min: { value: 0, message: 'Must be ≥ 0' } })}
          />
          {errors.annual_income && <p className="text-red-600 text-sm">{errors.annual_income.message}</p>}
        </div>
        {error && <p className="text-red-600 text-sm">{error}</p>}
        <button className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700">Save profile</button>
      </form>
    </div>
  );
}
