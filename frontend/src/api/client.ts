// In dev: Vite proxies /api → localhost:8000 (see vite.config.ts)
// In production: set VITE_API_URL to your Railway backend URL
const BASE = import.meta.env.VITE_API_URL ?? '/api'

export interface Job {
  id: string
  title: string
  company: string
  location: string
  tags: string[]
  url: string
  salary_min: number
  salary_max: number
  date_posted: string
  category?: string
}

export interface JobsResponse {
  total: number
  page: number
  page_size: number
  jobs: Job[]
}

export async function fetchJobs(tag?: string, category?: string, page = 1): Promise<JobsResponse> {
  const params = new URLSearchParams({ page: String(page), page_size: '12' })
  if (tag) params.set('tag', tag)
  if (category) params.set('category', category)
  const res = await fetch(`${BASE}/jobs?${params}`)
  if (!res.ok) throw new Error('Failed to fetch jobs')
  return res.json()
}

export async function searchJobs(query: string): Promise<string> {
  const res = await fetch(`${BASE}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  })
  if (!res.ok) throw new Error('Search failed')
  const data = await res.json()
  return data.answer
}

export async function analyzeResume(input: string | File): Promise<string> {
  const form = new FormData()
  if (input instanceof File) {
    form.append('file', input)
  } else {
    form.append('resume_text', input)
  }
  const res = await fetch(`${BASE}/analyze`, { method: 'POST', body: form })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail ?? 'Analysis failed')
  }
  const data = await res.json()
  return data.analysis
}
