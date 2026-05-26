const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface FetchOptions extends RequestInit {
  token?: string | null;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function apiFetch<T = unknown>(
  path: string,
  options: FetchOptions = {}
): Promise<T> {
  const { token, headers: extraHeaders, ...rest } = options;
  const headers: Record<string, string> = {
    ...(extraHeaders as Record<string, string>),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  // Don't set Content-Type for FormData (browser sets it with boundary)
  if (!(rest.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE}${path}`, { headers, ...rest });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(body.detail || res.statusText, res.status);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

// ─── Auth ────────────────────────────────────────────────────────
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserResponse {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
}

export const authApi = {
  signup: (email: string, password: string, full_name: string) =>
    apiFetch<UserResponse>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name }),
    }),
  login: (email: string, password: string) =>
    apiFetch<TokenResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: (token: string) => apiFetch<UserResponse>("/api/auth/me", { token }),
  refresh: (refresh_token: string) =>
    apiFetch<TokenResponse>("/api/auth/refresh", {
      method: "POST",
      body: JSON.stringify({ refresh_token }),
    }),
};

// ─── Projects ────────────────────────────────────────────────────
export interface Project {
  id: string;
  title: string;
  original_filename: string;
  file_size: number;
  mime_type: string;
  status: string;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectList {
  projects: Project[];
  total: number;
}

export const projectsApi = {
  list: (token: string, page = 1) =>
    apiFetch<ProjectList>(`/api/projects/?page=${page}`, { token }),
  get: (token: string, id: string) =>
    apiFetch<Project>(`/api/projects/${id}`, { token }),
  update: (token: string, id: string, data: { title?: string }) =>
    apiFetch<Project>(`/api/projects/${id}`, {
      token,
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  delete: (token: string, id: string) =>
    apiFetch<void>(`/api/projects/${id}`, { token, method: "DELETE" }),
};

// ─── Uploads ─────────────────────────────────────────────────────
export const uploadsApi = {
  upload: (
    token: string,
    file: File,
    title?: string,
    onProgress?: (percent: number) => void
  ): Promise<Project> => {
    return new Promise((resolve, reject) => {
      const form = new FormData();
      form.append("file", file);
      if (title) form.append("title", title);

      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${API_BASE}/api/uploads/`);
      xhr.setRequestHeader("Authorization", `Bearer ${token}`);

      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable && onProgress) {
          onProgress(Math.round((e.loaded / e.total) * 100));
        }
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText));
        } else {
          try {
            const body = JSON.parse(xhr.responseText);
            reject(new ApiError(body.detail || "Upload failed", xhr.status));
          } catch {
            reject(new ApiError("Upload failed", xhr.status));
          }
        }
      };

      xhr.onerror = () => reject(new ApiError("Network error", 0));
      xhr.send(form);
    });
  },
};

// ─── Transcripts ─────────────────────────────────────────────────
export interface Transcript {
  id: string;
  project_id: string;
  content: string;
  language: string | null;
  duration_seconds: number | null;
  created_at: string;
}

export const transcriptsApi = {
  get: (token: string, projectId: string) =>
    apiFetch<Transcript>(`/api/transcriptions/${projectId}`, { token }),
  retry: (token: string, projectId: string) =>
    apiFetch<{ message: string }>(`/api/transcriptions/${projectId}/retry`, {
      token,
      method: "POST",
    }),
};

// ─── Proposals ───────────────────────────────────────────────────
export interface Proposal {
  id: string;
  project_id: string;
  title: string;
  content_markdown: string;
  content_json: Record<string, unknown> | null;
  template: string;
  created_at: string;
  updated_at: string;
}

export const proposalsApi = {
  get: (token: string, projectId: string) =>
    apiFetch<Proposal>(`/api/proposals/${projectId}`, { token }),
  update: (
    token: string,
    projectId: string,
    data: { title?: string; content_markdown?: string }
  ) =>
    apiFetch<Proposal>(`/api/proposals/${projectId}`, {
      token,
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  regenerate: (token: string, projectId: string) =>
    apiFetch<{ message: string }>(`/api/proposals/${projectId}/regenerate`, {
      token,
      method: "POST",
    }),
  pdfUrl: (projectId: string) =>
    `${API_BASE}/api/proposals/${projectId}/pdf`,
};
