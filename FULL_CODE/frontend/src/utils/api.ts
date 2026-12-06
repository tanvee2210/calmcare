export const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');

export function getStoredToken(): string | null {
  return localStorage.getItem('calmcare_token');
}

export function setStoredToken(token: string) {
  localStorage.setItem('calmcare_token', token);
}

export function clearStoredToken() {
  localStorage.removeItem('calmcare_token');
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };

  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE}${endpoint}`;
  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    clearStoredToken();
    if (!window.location.pathname.includes('/login') && !window.location.pathname.includes('/register') && window.location.pathname !== '/') {
      window.location.href = '/login?expired=true';
    }
  }

  const rawText = await response.text();
  let parsedData: any = null;
  if (rawText && rawText.trim().length > 0) {
    try {
      parsedData = JSON.parse(rawText);
    } catch {
      parsedData = rawText;
    }
  }

  if (!response.ok) {
    let errorDetail = response.statusText || 'Network request failed';
    if (parsedData && typeof parsedData === 'object' && parsedData.detail) {
      if (typeof parsedData.detail === 'string') {
        errorDetail = parsedData.detail;
      } else if (Array.isArray(parsedData.detail)) {
        errorDetail = parsedData.detail.map((d: any) => d.msg || JSON.stringify(d)).join('; ');
      } else {
        errorDetail = JSON.stringify(parsedData.detail);
      }
    } else if (typeof parsedData === 'string' && parsedData.trim()) {
      errorDetail = parsedData;
    }
    throw new Error(errorDetail);
  }

  return (parsedData ?? {}) as T;
}

export async function downloadFile(endpoint: string, fallbackFilename: string): Promise<void> {
  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE}${endpoint}`;
  const response = await fetch(url, { headers });

  if (!response.ok) {
    let errorMsg = `Download failed with status ${response.status}`;
    const txt = await response.text();
    if (txt) {
      try {
        const errJson = JSON.parse(txt);
        errorMsg = errJson.detail || errorMsg;
      } catch {
        errorMsg = txt;
      }
    }
    throw new Error(errorMsg);
  }

  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json') || contentType.includes('text/html')) {
    const textSample = await response.text();
    throw new Error(`Server returned unexpected ${contentType} instead of PDF: ${textSample.slice(0, 150)}`);
  }

  const blob = await response.blob();
  if (blob.size < 100) {
    throw new Error('Downloaded file is empty or corrupted (under 100 bytes).');
  }

  // Determine filename
  let filename = fallbackFilename;
  const disposition = response.headers.get('content-disposition');
  if (disposition && disposition.includes('filename=')) {
    const match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
    if (match && match[1]) {
      filename = match[1].replace(/['"]/g, '').trim();
    }
  }

  const blobUrl = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = blobUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => window.URL.revokeObjectURL(blobUrl), 2000);
}

export const api = {
  get: <T>(endpoint: string) => request<T>(endpoint, { method: 'GET' }),
  post: <T>(endpoint: string, body?: any) =>
    request<T>(endpoint, {
      method: 'POST',
      body: body instanceof FormData ? body : JSON.stringify(body),
    }),
  put: <T>(endpoint: string, body?: any) =>
    request<T>(endpoint, {
      method: 'PUT',
      body: body instanceof FormData ? body : JSON.stringify(body),
    }),
  delete: <T>(endpoint: string) => request<T>(endpoint, { method: 'DELETE' }),
  download: downloadFile,
  baseUrl: API_BASE,
};
