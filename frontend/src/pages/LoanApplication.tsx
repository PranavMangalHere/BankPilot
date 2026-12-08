import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { loanApi, getErrorMessage, type RecommendResponse } from '../services/api';

interface LoanForm {
  loan_need: string;
  loan_amount: number;
}

const input = 'w-full border border-gray-300 rounded px-3 py-2';

export default function LoanApplication() {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoanForm>();

  const [result, setResult] = useState<RecommendResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (data: LoanForm) => {
    setError(null);
    setResult(null);
    try {
      setResult(await loanApi.recommend(data));
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-xl">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">Loan Application</h1>
      <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-lg shadow p-6 space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">What do you need the loan for?</label>
          <textarea
            rows={3}
            className={input}
            {...register('loan_need', {
              required: 'Required',
              maxLength: { value: 500, message: 'Max 500 characters' },
              validate: (v) => v.trim().length > 0 || 'Must not be blank',
            })}
          />
          {errors.loan_need && <p className="text-red-600 text-sm">{errors.loan_need.message}</p>}
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Loan amount</label>
          <input
            type="number"
            className={input}
            {...register('loan_amount', {
              required: 'Required',
              valueAsNumber: true,
              min: { value: 1, message: 'Must be greater than 0' },
              max: { value: 1_000_000_000, message: 'Too large' },
            })}
          />
          {errors.loan_amount && <p className="text-red-600 text-sm">{errors.loan_amount.message}</p>}
        </div>
        {error && <p className="text-red-600 text-sm">{error}</p>}
        <button
          disabled={isSubmitting}
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700 disabled:opacity-50"
        >
          {isSubmitting ? 'Analyzing…' : 'Get recommendations'}
        </button>
      </form>

      {result && (
        <div className="mt-6 space-y-3">
          {result.recommendations.length === 0 && (
            <p className="text-gray-600">No matching products found.</p>
          )}
          {result.recommendations.map((r) => (
            <div key={r.product_id} className="bg-white rounded-lg shadow p-4">
              <div className="flex justify-between">
                <h3 className="font-semibold">{r.product_name}</h3>
                <span className="text-indigo-600">{Math.round(r.eligibility_score * 100) / 100}</span>
              </div>
              <p className="text-sm text-gray-500">
                {r.loan_type} · {r.interest_rate_range[0]}–{r.interest_rate_range[1]}%
              </p>
              <p className="text-sm text-gray-700 mt-2">{r.reasoning}</p>
              {r.credit_score_unverified && (
                <p className="text-xs text-amber-600 mt-1">Credit score not verified</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
