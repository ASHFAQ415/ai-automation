const API_KEY_STORAGE = 'faltu_api_key';

type AuthListener = () => void;
const authListeners = new Set<AuthListener>();

export function getApiBase(): string {
  if (typeof window === 'undefined') return '';
  const origin = window.location.origin;
  if (origin.includes('localhost') || origin.includes('127.0.0.1')) {
    return origin;
  }
  return origin;
}

export function getStoredApiKey(): string {
  try {
    return sessionStorage.getItem(API_KEY_STORAGE) || '';
  } catch {
    return '';
  }
}

export function setStoredApiKey(key: string): void {
  try {
    if (key.trim()) {
      sessionStorage.setItem(API_KEY_STORAGE, key.trim());
    } else {
      sessionStorage.removeItem(API_KEY_STORAGE);
    }
  } catch {
    // Ignore storage quota / privacy mode errors
  }
}

export function onAuthRequired(listener: AuthListener): () => void {
  authListeners.add(listener);
  return () => {
    authListeners.delete(listener);
  };
}

export function notifyAuthRequired(): void {
  authListeners.forEach((fn) => fn());
}

export function getAuthHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const key = getStoredApiKey();
  if (key) {
    return { ...extra, 'X-Api-Key': key };
  }
  return { ...extra };
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    ...getAuthHeaders(),
    ...(options.headers as Record<string, string> | undefined),
  };
  if (options.body && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${getApiBase()}${path}`, { ...options, headers });
  if (res.status === 401 || res.status === 403) {
    notifyAuthRequired();
  }
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errJson = (await res.json()) as { detail?: string; error?: string };
      detail = errJson.detail || errJson.error || detail;
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return (await res.json()) as T;
  }
  return res as unknown as T;
}

export async function apiDownloadBlob(path: string): Promise<Blob> {
  const res = await fetch(`${getApiBase()}${path}`, { headers: getAuthHeaders() });
  if (res.status === 401 || res.status === 403) {
    notifyAuthRequired();
  }
  if (!res.ok) {
    throw new Error(`Download failed (${res.status})`);
  }
  return res.blob();
}
