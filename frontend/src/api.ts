export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')).replace(/\/+$/, '')

export type Project = { id: string; name: string; category: string; original_request: string; status: string; created_at: string; updated_at: string }

async function request<T = any>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, { ...options, headers: { ...(options.body && !(options.body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}), ...options.headers } })
  if (!response.ok) { const error = await response.json().catch(() => null); throw new Error((typeof error?.detail === 'string' ? error.detail : error?.detail ? JSON.stringify(error.detail) : '') || `Request failed (${response.status}).`) }
  if (response.status === 204) return undefined as T
  return response.json()
}
export const api = {
  get<T = any>(endpoint: string): Promise<T> { return request<T>(endpoint) },
  post<T = any>(endpoint: string, data?: unknown): Promise<T> { return request<T>(endpoint, { method: 'POST', ...(data !== undefined ? { body: JSON.stringify(data) } : {}) }) },
  put<T = any>(endpoint: string, data?: unknown): Promise<T> { return request<T>(endpoint, { method: 'PUT', ...(data !== undefined ? { body: JSON.stringify(data) } : {}) }) },
  delete<T = any>(endpoint: string): Promise<T> { return request<T>(endpoint, { method: 'DELETE' }) },
  upload(endpoint: string, data: FormData) { return request(endpoint, {method:'POST',body:data}) },
  download(endpoint: string): string { return `${API_BASE_URL}${endpoint}` },
}
export async function getProjects(): Promise<Project[]> { return api.get<Project[]>('/api/projects') }
export async function createProject(data: { name: string; category: string; original_request: string }): Promise<Project> { return api.post<Project>('/api/projects', data) }
export async function analyzeProject(projectId: string) { return api.post(`/api/projects/${projectId}/analyze`) }
