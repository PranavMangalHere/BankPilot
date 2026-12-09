import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useLocation } from 'react-router-dom';
import { loanApi, getErrorMessage, type Application, type LoanPrefill, type RecommendResponse } from '../services/api';

interface LoanForm {
  loan_need: string;
  loan_amount: number;
}

const input = 'w-full border border-gray-300 rounded px-3 py-2';

export default function LoanApplication() {
  // The chat assistant can hand over a prefill; the customer still submits (and OTP-verifies) here.
  const prefill = (useLocation().state as { prefill?: LoanPrefill } | null)?.prefill;
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoanForm>({
    defaultValues: prefill
      ? { loan_need: prefill.loan_purpose, loan_amount: prefill.loan_amount }
      : undefined,
  });

  const [result, setResult] = useState<RecommendResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loanAmount, setLoanAmount] = useState<number | null>(null);

  const [applying, setApplying] = useState<number | null>(null);
  const [applied, setApplied] = useState<Record<number, Application>>({});
  const [applyError, setApplyError] = useState<Record<number, string>>({});
  const [tenure, setTenure] = useState<Record<number, number>>(
    prefill ? { [prefill.product_id]: prefill.tenure_months } : {},
  );
  const [purpose, setPurpose] = useState<Record<number, string>>(
    prefill ? { [prefill.product_id]: prefill.loan_purpose } : {},
  );

  const onSubmit = async (data: LoanForm) => {
    setError(null);
    setResult(null);
    try {
      setResult(await loanApi.recommend(data));
      setLoanAmount(data.loan_amount);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleApply = async (productId: number) => {
    if (loanAmount == null) return;
    setApplying(productId);
    setApplyError((prev) => ({ ...prev, [productId]: '' }));
    try {
      const application = await loanApi.apply({
        product_id: productId,
        loan_amount: loanAmount,
        tenure_months: tenure[productId] ?? 12,
        loan_purpose: purpose[productId]?.trim() || null,
      });
      setApplied((prev) => ({ ...prev, [productId]: application }));
    } catch (err) {
      setApplyError((prev) => ({ ...prev, [productId]: getErrorMessage(err) }));
    } finally {
      setApplying(null);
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
          {result.recommendations.map((r) => {
            const application = applied[r.product_id];
            return (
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

                {application ? (
                  <p className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2 mt-3">
                    Application submitted — code <strong>{application.application_code}</strong>,
                    status {application.status}.
                  </p>
                ) : (
                  <div className="mt-3 pt-3 border-t border-gray-100 space-y-2">
                    <div className="flex gap-2">
                      <div className="flex-1">
                        <label className="block text-xs text-gray-500 mb-1">Tenure (months)</label>
                        <input
                          type="number"
                          min={1}
                          className={input}
                          value={tenure[r.product_id] ?? 12}
                          onChange={(e) =>
                            setTenure((prev) => ({ ...prev, [r.product_id]: Number(e.target.value) }))
                          }
                        />
                      </div>
                      <div className="flex-[2]">
                        <label className="block text-xs text-gray-500 mb-1">Purpose (optional)</label>
                        <input
                          type="text"
                          className={input}
                          value={purpose[r.product_id] ?? ''}
                          onChange={(e) =>
                            setPurpose((prev) => ({ ...prev, [r.product_id]: e.target.value }))
                          }
                        />
                      </div>
                    </div>
                    {applyError[r.product_id] && (
                      <p className="text-red-600 text-sm">{applyError[r.product_id]}</p>
                    )}
                    <button
                      type="button"
                      disabled={applying === r.product_id}
                      onClick={() => handleApply(r.product_id)}
                      className="bg-green-600 text-white px-4 py-2 rounded hover:bg-green-700 disabled:opacity-50"
                    >
                      {applying === r.product_id ? 'Submitting…' : 'Apply for this loan'}
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
