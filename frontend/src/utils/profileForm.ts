import type { Profile, ProfileInput } from '../services/api';

/** Shape of the form fields. Inputs hold strings; income is a number or NaN. */
export interface ProfileFormValues {
  first_name: string;
  last_name: string;
  date_of_birth: string;
  gender: string;
  occupation: string;
  employment_type: string;
  annual_income: number;
  credit_score: number;
}

export const GENDERS = ['Male', 'Female', 'Other'];
export const EMPLOYMENT_TYPES = ['Salaried', 'Self-employed', 'Business'];

export const emptyProfileValues: ProfileFormValues = {
  first_name: '',
  last_name: '',
  date_of_birth: '',
  gender: '',
  occupation: '',
  employment_type: '',
  annual_income: NaN,
  credit_score: NaN,
};

/** Existing profile -> form defaults (null becomes empty input). */
export function profileToFormValues(p: Profile): ProfileFormValues {
  return {
    first_name: p.first_name,
    last_name: p.last_name,
    date_of_birth: p.date_of_birth ?? '',
    gender: p.gender ?? '',
    occupation: p.occupation ?? '',
    employment_type: p.employment_type ?? '',
    annual_income: p.annual_income == null ? NaN : Number(p.annual_income),
    credit_score: p.credit_score == null ? NaN : p.credit_score,
  };
}

/** Form values -> API body. Trims text; blank optionals become null (never '' or NaN). */
export function formValuesToProfileInput(v: ProfileFormValues): ProfileInput {
  const text = (s: string) => s.trim() || null;
  return {
    first_name: v.first_name.trim(),
    last_name: v.last_name.trim(),
    date_of_birth: v.date_of_birth || null,
    gender: text(v.gender),
    occupation: text(v.occupation),
    employment_type: text(v.employment_type),
    annual_income: Number.isFinite(v.annual_income) ? v.annual_income : null,
    credit_score: Number.isFinite(v.credit_score) ? v.credit_score : null,
  };
}

/** Today as YYYY-MM-DD in local time, for the date input's max. */
export function todayISO(): string {
  const d = new Date();
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}
