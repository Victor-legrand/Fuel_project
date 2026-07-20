/** Appels API typés, un par endpoint backend. */

import { API_URL, api, getToken, setToken } from './client';
import type {
  Activity,
  ActivitySummary,
  DigestiveProfile,
  FuelingEvent,
  FuelingPlan,
  IntegrationStatus,
  Me,
  Product,
  Profile,
} from '../types';

// ---- Auth
export async function register(email: string, password: string): Promise<void> {
  const { access_token } = await api<{ access_token: string }>('/auth/register', {
    method: 'POST',
    body: { email, password },
  });
  await setToken(access_token);
}

export async function login(email: string, password: string): Promise<void> {
  const { access_token } = await api<{ access_token: string }>('/auth/login', {
    method: 'POST',
    body: { email, password },
  });
  await setToken(access_token);
}

export const logout = () => setToken(null);

// ---- Profil
export const getMe = () => api<Me>('/me');
export const updateProfile = (profile: Partial<Profile>) =>
  api<Profile>('/me/profile', { method: 'PUT', body: profile });

// ---- Produits
export const getProducts = () => api<Product[]>('/products');
export const createProduct = (product: Omit<Product, 'id'>) =>
  api<Product>('/products', { method: 'POST', body: product });

// ---- Activités
export const createActivity = (activity: Record<string, unknown>) =>
  api<Activity>('/activities', { method: 'POST', body: activity });
export const getActivities = () => api<Activity[]>('/activities');
export const getActivity = (id: number) => api<Activity>(`/activities/${id}`);
export const generatePlan = (id: number) =>
  api<FuelingPlan>(`/activities/${id}/generate-plan`, { method: 'POST' });
export const getPlan = (id: number) => api<FuelingPlan>(`/activities/${id}/plan`);
export const startActivity = (id: number) =>
  api<Activity>(`/activities/${id}/start`, { method: 'POST' });
export const confirmEvent = (activityId: number, eventId: number, minute?: number) =>
  api<FuelingEvent>(`/activities/${activityId}/fueling-events/${eventId}/confirm`, {
    method: 'POST',
    body: minute !== undefined ? { minute } : {},
  });
export const delayEvent = (activityId: number, eventId: number, minutes = 5) =>
  api<FuelingEvent>(`/activities/${activityId}/fueling-events/${eventId}/delay`, {
    method: 'POST',
    body: { minutes },
  });
export const skipEvent = (activityId: number, eventId: number) =>
  api<FuelingEvent>(`/activities/${activityId}/fueling-events/${eventId}/skip`, {
    method: 'POST',
  });
export const addManualIntake = (activityId: number, minute: number, carbsG: number) =>
  api<{ ok: boolean }>(`/activities/${activityId}/intake`, {
    method: 'POST',
    body: { minute, carbs_g: carbsG },
  });
export const submitFeedback = (activityId: number, feedback: Record<string, unknown>) =>
  api<{ ok: boolean }>(`/activities/${activityId}/feedback`, {
    method: 'POST',
    body: feedback,
  });

export const getActivitySummary = (id: number) =>
  api<ActivitySummary>(`/activities/${id}/summary`);

// ---- Profil digestif & intégrations
export const getDigestiveProfile = () => api<DigestiveProfile>('/digestive-profile');
export const getIntegrationsStatus = () => api<IntegrationStatus[]>('/integrations/status');

// ---- Strava (MVP 2)
export const getStravaAuthorizeUrl = () =>
  api<{ authorize_url: string }>('/integrations/strava/connect');
export const importStravaActivities = () =>
  api<{ imported: number; message: string }>('/integrations/strava/import', { method: 'POST' });

// ---- Import GPX (multipart, hors client JSON)
export async function importGPX(fileUri: string, fileName: string, sport: string) {
  const token = await getToken();
  const form = new FormData();
  // React Native accepte {uri, name, type} comme partie de FormData.
  form.append('file', { uri: fileUri, name: fileName, type: 'application/gpx+xml' } as unknown as Blob);
  const response = await fetch(`${API_URL}/imports/gpx?sport=${sport}`, {
    method: 'POST',
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    body: form,
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({ detail: `Erreur ${response.status}` }));
    throw new Error(typeof data.detail === 'string' ? data.detail : `Erreur ${response.status}`);
  }
  return (await response.json()) as {
    activity_id: number;
    duration_min: number;
    distance_km: number | null;
    elevation_gain_m: number | null;
    message: string;
  };
}
