import { useEffect, useState } from 'react'
import { fetchJobs, type Job } from '../api/client'

const CATEGORIES = [
  'AI/ML Engineer',
  'AI Engineer',
  'AI Backend Engineer',
  'AI Frontend Engineer',
  'AI Fullstack Engineer',
]

const TAGS = ['python', 'react', 'typescript', 'nodejs', 'llm', 'machine-learning']

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [tag, setTag] = useState('')
  const [category, setCategory] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    setLoading(true)
    setError('')
    fetchJobs(tag || undefined, category || undefined, page)
      .then((data) => {
        setJobs(data.jobs)
        setTotal(data.total)
      })
      .catch(() => setError('Failed to load jobs. Is the API server running?'))
      .finally(() => setLoading(false))
  }, [tag, category, page])

  const totalPages = Math.ceil(total / 12)

  return (
    <div className="max-w-5xl mx-auto px-4 py-10">
      <h1 className="text-3xl font-bold text-gray-900 mb-2">Browse Jobs</h1>
      <p className="text-gray-500 mb-6">{total} AI/ML roles from RemoteOK</p>

      {/* Category filter */}
      <div className="mb-3">
        <p className="text-xs text-gray-400 uppercase tracking-wide mb-2">Role type</p>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => { setCategory(''); setPage(1) }}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              !category ? 'bg-violet-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            All roles
          </button>
          {CATEGORIES.map((c) => (
            <button
              key={c}
              onClick={() => { setCategory(c); setTag(''); setPage(1) }}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                category === c ? 'bg-violet-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {/* Tag filter */}
      <div className="flex flex-wrap gap-2 mb-8">
        <p className="text-xs text-gray-400 uppercase tracking-wide w-full mb-1">Tech tag</p>
        <button
          onClick={() => { setTag(''); setPage(1) }}
          className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
            !tag ? 'bg-gray-800 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
          }`}
        >
          Any
        </button>
        {TAGS.map((t) => (
          <button
            key={t}
            onClick={() => { setTag(t); setPage(1) }}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              tag === t ? 'bg-gray-800 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-4 mb-6">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid md:grid-cols-2 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-36 bg-gray-100 rounded-2xl animate-pulse" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid md:grid-cols-2 gap-4">
            {jobs.map((job) => (
              <a
                key={job.id}
                href={job.url}
                target="_blank"
                rel="noopener noreferrer"
                className="border border-gray-200 rounded-2xl p-5 hover:border-violet-300 hover:shadow-sm transition-all block"
              >
                <div className="flex items-start justify-between gap-2 mb-2">
                  <h3 className="font-semibold text-gray-900 text-sm leading-snug">{job.title}</h3>
                  {job.salary_min > 0 && (
                    <span className="text-xs text-green-700 bg-green-50 border border-green-200 px-2 py-0.5 rounded-full whitespace-nowrap">
                      ${Math.round(job.salary_min / 1000)}k+
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2 mb-3">
                  <p className="text-violet-600 text-sm font-medium">{job.company}</p>
                  {job.category && (
                    <span className="text-xs bg-violet-50 text-violet-600 border border-violet-200 px-2 py-0.5 rounded-full">
                      {job.category}
                    </span>
                  )}
                </div>
                <div className="flex flex-wrap gap-1">
                  {job.tags.slice(0, 5).map((t) => (
                    <span key={t} className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-md">
                      {t}
                    </span>
                  ))}
                </div>
              </a>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex justify-center gap-2 mt-8">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="px-4 py-2 rounded-lg border border-gray-200 text-sm disabled:opacity-40 hover:bg-gray-50"
              >
                ← Prev
              </button>
              <span className="px-4 py-2 text-sm text-gray-600">
                {page} / {totalPages}
              </span>
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="px-4 py-2 rounded-lg border border-gray-200 text-sm disabled:opacity-40 hover:bg-gray-50"
              >
                Next →
              </button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
