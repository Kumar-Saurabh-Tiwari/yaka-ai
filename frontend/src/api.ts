import JSZip from 'jszip'

const API_URL = import.meta.env.VITE_API_URL ?? ''

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('yaka_token')
  const headers = new Headers(options.headers)
  headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(`${API_URL}${path}`, { ...options, headers })
  if (!response.ok) {
    let detail = 'Request failed'
    try {
      const body = await response.json()
      detail = body.detail ?? detail
    } catch {
      // Keep the fallback detail.
    }
    const error = new Error(detail) as Error & { status?: number }
    error.status = response.status
    throw error
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export type User = { id: string; email: string; role: string }
export type Project = { id: string; name: string; description: string | null }
export type Target = {
  id: string
  project_id: string
  kind: string
  locator: string
  authorization_confirmed: boolean
  owner_reference: string
}
export type Assessment = {
  id: string
  project_id: string
  target_id: string
  mode: string
  status: string
  progress: number
}

export type Provider = {
  id: string
  name: string
  provider_type: string
  base_url: string
  model: string
  enabled: boolean
}

export type Usage = {
  id: string
  provider_type: string
  model: string
  operation: string
  input_tokens: number | null
  output_tokens: number | null
  estimated_cost: number
}

export type Finding = {
  id: string
  assessment_id: string
  title: string
  description: string
  severity: string
  confidence: number
  verification_status: string
  evidence: string
  file_path: string | null
  line: number | null
  cwe: string | null
  owasp: string | null
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  register: (email: string, password: string) =>
    request<User>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<User>('/api/auth/me'),
  projects: () => request<Project[]>('/api/projects'),
  createProject: (name: string, description: string) =>
    request<Project>('/api/projects', {
      method: 'POST',
      body: JSON.stringify({ name, description }),
    }),
  createTarget: (
    projectId: string,
    kind: string,
    locator: string,
    ownerReference: string,
  ) =>
    request<Target>(`/api/projects/${projectId}/targets`, {
      method: 'POST',
      body: JSON.stringify({
        kind,
        locator,
        authorization_confirmed: true,
        owner_reference: ownerReference,
        scope: { all: true },
      }),
    }),
  uploadCodebase: async (projectId: string, files: FileList, ownerReference: string) => {
    const zip = new JSZip()
    for (const file of Array.from(files)) {
      const relativePath = (file as File & { webkitRelativePath?: string }).webkitRelativePath
        || file.name
      zip.file(relativePath.replace(/^[^/]+\//, ''), file)
    }
    const archive = await zip.generateAsync({ type: 'blob' })
    const token = localStorage.getItem('yaka_token')
    const form = new FormData()
    form.append('owner_reference', ownerReference)
    form.append('archive', archive, 'codebase.zip')
    const response = await fetch(`${API_URL}/api/projects/${projectId}/codebase-upload`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    })
    if (!response.ok) {
      const body = await response.json().catch(() => ({ detail: 'Upload failed' }))
      throw new Error(body.detail ?? 'Upload failed')
    }
    return response.json() as Promise<Target>
  },
  assessments: (projectId: string) =>
    request<Assessment[]>(`/api/projects/${projectId}/assessments`),
  createAssessment: (projectId: string, targetId: string, mode: string) =>
    request<Assessment>(`/api/projects/${projectId}/assessments`, {
      method: 'POST',
      body: JSON.stringify({ target_id: targetId, mode }),
    }),
  providers: () => request<Provider[]>('/api/providers'),
  createProvider: (name: string, baseUrl: string, model: string) =>
    request<Provider>('/api/providers', {
      method: 'POST',
      body: JSON.stringify({
        name,
        provider_type: 'ollama',
        base_url: baseUrl,
        model,
      }),
    }),
  testProvider: (providerId: string) =>
    request<Record<string, unknown>>('/api/providers/test', {
      method: 'POST',
      body: JSON.stringify({ provider_id: providerId }),
    }),
  usage: () => request<Usage[]>('/api/usage'),
  generatePrompt: (prompt: string) =>
    request<{ response: string }>('/api/providers/generate', {
      method: 'POST',
      body: JSON.stringify({ prompt }),
    }),
  findings: (assessmentId: string) =>
    request<Finding[]>(`/api/assessments/${assessmentId}/findings`),
  downloadReport: async (assessmentId: string, format: string) => {
    const token = localStorage.getItem('yaka_token')
    const response = await fetch(`${API_URL}/api/reports/${assessmentId}/${format}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!response.ok) throw new Error(`Report download failed (${response.status})`)
    return response.blob()
  },
  remediateFinding: (findingId: string) =>
    request<Record<string, unknown>>(`/api/findings/${findingId}/remediate`, { method: 'POST' }),
  remediations: (findingId: string) =>
    request<Array<Record<string, unknown>>>(`/api/findings/${findingId}/remediations`),
  approveRemediation: (findingId: string, remediationId: string) =>
    request<Record<string, unknown>>(`/api/findings/${findingId}/remediations/${remediationId}/approve`, { method: 'POST' }),
}
