import axios, { AxiosError } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const TOKEN_KEY = 'bankpilot_token';

export const getToken = (): string | null => localStorage.getItem(TOKEN_KEY);
export const setToken = (token: string | null) =>
  token ? localStorage.setItem(TOKEN_KEY, token) : localStorage.removeItem(TOKEN_KEY);

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
});

apiClient.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

apiClient.interceptors.response.use(
  (res) => res,
  (err: AxiosError) => {
    // Expired/invalid token: drop it. Skip login itself (wrong password also 401s).
    if (err.response?.status === 401 && !err.config?.url?.includes('/auth/login')) {
      setToken(null);
    }
    return Promise.reject(err);
  },
);

/** Turn an axios/FastAPI error into a readable message. */
export function getErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return detail.map((d) => d.msg).join('; ');
    if (!err.response) return 'Cannot reach the server';
  }
  return 'Something went wrong';
}

// ---- Types (mirror backend schemas) ----
export interface User {
  user_id: number;
  email: string;
  phone: string;
  user_type: string;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export interface ProfileInput {
  first_name: string;
  last_name: string;
  date_of_birth?: string | null;
  gender?: string | null;
  occupation?: string | null;
  annual_income?: number | null;
  employment_type?: string | null;
  credit_score?: number | null;
}

export interface Profile extends ProfileInput {
  profile_id: number;
  user_id: number;
  profile_photo_url: string | null;
  credit_score: number | null;
  profile_status: string;
  created_at: string;
  updated_at: string;
}

export interface Product {
  product_id: number;
  product_code: string;
  product_name: string;
  loan_type: string;
  description: string | null;
  min_amount: string;
  max_amount: string;
  min_tenure_months: number;
  max_tenure_months: number;
  min_interest_rate: string;
  max_interest_rate: string;
  processing_fee: string | null;
  min_credit_score: number;
  min_annual_income: string | null;
  collateral_required: boolean;
  documents_required: string[];
  is_active: boolean;
}

export interface Recommendation {
  product_id: number;
  product_name: string;
  loan_type: string;
  interest_rate_range: number[];
  eligibility_score: number;
  credit_score_unverified: boolean;
  reasoning: string;
}

export interface RecommendResponse {
  recommendations: Recommendation[];
  reasoning: string[];
}

export interface ApplyRequest {
  product_id: number;
  loan_amount: number;
  tenure_months: number;
  loan_purpose?: string | null;
}

export interface Application {
  application_id: number;
  application_code: string;
  product_id: number | null;
  product_name: string | null;
  loan_amount_requested: string;
  tenure_months_requested: number;
  loan_purpose: string | null;
  status: string;
  submitted_date: string | null;
  created_at: string;
}

// ---- Endpoints ----
export const authApi = {
  signup: (body: { email: string; phone: string; password: string }) =>
    apiClient.post<User>('/api/auth/signup', body).then((r) => r.data),
  login: (body: { email: string; password: string }) =>
    apiClient.post<{ access_token: string }>('/api/auth/login', body).then((r) => r.data),
  me: () => apiClient.get<User>('/api/auth/me').then((r) => r.data),
};

export const profileApi = {
  create: (body: ProfileInput) =>
    apiClient.post<Profile>('/api/profiles/create', body).then((r) => r.data),
  me: () => apiClient.get<Profile>('/api/profiles/me').then((r) => r.data),
  update: (id: number, body: Partial<ProfileInput>) =>
    apiClient.put<Profile>(`/api/profiles/${id}`, body).then((r) => r.data),
};

export const ALLOWED_PHOTO_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const MAX_PHOTO_BYTES = 5 * 1024 * 1024;

/** Public URL for a stored photo path such as "photos/<uuid>.png". */
export const photoUrl = (path: string | null | undefined): string | null =>
  path ? `${API_BASE_URL}/uploads/${path}` : null;

export const uploadApi = {
  // Needs an existing profile. The multipart header overrides the JSON default,
  // otherwise axios would serialise the FormData as JSON.
  photo: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return apiClient
      .post<{ profile_photo_url: string }>('/api/upload/photo', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      .then((r) => r.data);
  },
};

export const productApi = {
  list: () =>
    apiClient
      .get<{ count: number; products: Product[] }>('/api/products')
      .then((r) => r.data.products),
  get: (id: number) => apiClient.get<Product>(`/api/products/${id}`).then((r) => r.data),
};

export const loanApi = {
  recommend: (body: { loan_need: string; loan_amount: number }) =>
    apiClient.post<RecommendResponse>('/api/loans/recommend', body).then((r) => r.data),
  apply: (body: ApplyRequest) =>
    apiClient.post<Application>('/api/loans/apply', body).then((r) => r.data),
  myApplications: () =>
    apiClient
      .get<{ applications: Application[] }>('/api/loans/applications')
      .then((r) => r.data.applications),
};

// ---- Notifications ----
export interface NotificationItem {
  notification_id: number;
  event_type: string;
  channel: string;
  template_key: string;
  body: string;
  status: string;
  read_at: string | null;
  created_at: string;
}

export interface NotificationListResponse {
  notifications: NotificationItem[];
  total: number;
  page: number;
  page_size: number;
}

export const notificationApi = {
  list: (page = 1, pageSize = 20) =>
    apiClient
      .get<NotificationListResponse>('/api/notifications', { params: { page, page_size: pageSize } })
      .then((r) => r.data),
  unreadCount: () =>
    apiClient.get<{ unread_count: number }>('/api/notifications/unread-count').then((r) => r.data),
  markRead: (id: number) =>
    apiClient.post(`/api/notifications/${id}/read`).then((r) => r.data),
  markAllRead: () =>
    apiClient.post('/api/notifications/read-all').then((r) => r.data),
};

// ---- Branches & bookings ----
export interface Branch {
  branch_id: number;
  branch_code: string;
  name: string;
  city: string;
  address: string;
  phone: string;
}

export interface Officer {
  officer_id: number;
  full_name: string;
  specialisation: string[];
  branch_id: number;
}

export interface Slot {
  slot_id: number;
  officer_id: number;
  starts_at: string;
  duration_minutes: number;
}

export interface Booking {
  booking_id: number;
  application_id: number;
  application_code: string;
  loan_type: string;
  slot_id: number;
  officer_name: string;
  branch_name: string;
  starts_at: string;
  duration_minutes: number;
  status: 'booked' | 'cancelled' | string;
  created_at: string;
  cancelled_at: string | null;
}

/** Must match backend BOOKING_CANCEL_CUTOFF_HOURS; the server stays authoritative. */
export const BOOKING_CANCEL_CUTOFF_HOURS = 2;

export const branchApi = {
  list: () => apiClient.get<Branch[]>('/api/branches').then((r) => r.data),
  officers: (branchId: number, loanType?: string) =>
    apiClient
      .get<Officer[]>(`/api/branches/${branchId}/officers`, {
        params: loanType ? { loan_type: loanType } : undefined,
      })
      .then((r) => r.data),
  slots: (officerId: number) =>
    apiClient.get<Slot[]>(`/api/officers/${officerId}/slots`).then((r) => r.data),
};

export const bookingApi = {
  create: (body: { application_id: number; slot_id: number }) =>
    apiClient.post<Booking>('/api/bookings', body).then((r) => r.data),
  list: () => apiClient.get<Booking[]>('/api/bookings').then((r) => r.data),
  cancel: (id: number) =>
    apiClient.post<Booking>(`/api/bookings/${id}/cancel`).then((r) => r.data),
};

// ---- Chat assistant ----
export interface LoanPrefill {
  product_id: number;
  loan_amount: number;
  tenure_months: number;
  loan_purpose: string;
}

export interface SuggestedAmounts {
  loan_type: string;
  min: number;
  max: number;
  tenure_months: [number, number];
}

export interface ChatReply {
  thread_id: string;
  reply: string;
  questions_asked: number;
  intake_complete: boolean;
  expired: boolean;
  suggested_amounts: SuggestedAmounts | null;
  prefill: LoanPrefill | null;
  recommendations: Recommendation[];
}

export const chatApi = {
  send: (message: string, threadId?: string | null) =>
    apiClient
      .post<ChatReply>('/api/chat/message', { message, thread_id: threadId ?? undefined })
      .then((r) => r.data),
  close: (threadId: string) =>
    apiClient.post(`/api/chat/conversations/${threadId}/close`).then((r) => r.data),
};

export default apiClient;
