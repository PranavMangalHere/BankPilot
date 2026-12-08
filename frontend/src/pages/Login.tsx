import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/auth-context';
import { getErrorMessage } from '../services/api';

interface AuthForm {
  email: string;
  phone: string;
  password: string;
}

const input = 'w-full border border-gray-300 rounded px-3 py-2';
const label = 'block text-sm font-medium text-gray-700 mb-1';

export default function Login() {
  const { login, signup } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? '/dashboard';

  const [mode, setMode] = useState<'login' | 'signup'>('login');
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<AuthForm>();

  const onSubmit = async (data: AuthForm) => {
    setError(null);
    try {
      if (mode === 'login') await login(data.email, data.password);
      else await signup(data.email, data.phone, data.password);
      // New users go create a profile first.
      navigate(mode === 'signup' ? '/profile/create' : from, { replace: true });
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-md">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">
        {mode === 'login' ? 'Log in' : 'Sign up'}
      </h1>
      <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-lg shadow p-6 space-y-4">
        <div>
          <label className={label}>Email</label>
          <input type="email" className={input} {...register('email', { required: 'Required' })} />
          {errors.email && <p className="text-red-600 text-sm">{errors.email.message}</p>}
        </div>
        {mode === 'signup' && (
          <div>
            <label className={label}>Phone</label>
            <input
              className={input}
              {...register('phone', {
                required: 'Required',
                pattern: { value: /^\+?[0-9]{7,15}$/, message: '7-15 digits, optional leading +' },
              })}
            />
            {errors.phone && <p className="text-red-600 text-sm">{errors.phone.message}</p>}
          </div>
        )}
        <div>
          <label className={label}>Password</label>
          <input
            type="password"
            className={input}
            {...register('password', {
              required: 'Required',
              minLength: mode === 'signup' ? { value: 8, message: 'At least 8 characters' } : undefined,
            })}
          />
          {errors.password && <p className="text-red-600 text-sm">{errors.password.message}</p>}
        </div>
        {error && <p className="text-red-600 text-sm">{error}</p>}
        <button
          disabled={isSubmitting}
          className="w-full bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 disabled:opacity-50"
        >
          {mode === 'login' ? 'Log in' : 'Create account'}
        </button>
        <button
          type="button"
          onClick={() => {
            setMode(mode === 'login' ? 'signup' : 'login');
            setError(null);
          }}
          className="w-full text-sm text-indigo-600 hover:underline"
        >
          {mode === 'login' ? 'Need an account? Sign up' : 'Have an account? Log in'}
        </button>
      </form>
    </div>
  );
}
