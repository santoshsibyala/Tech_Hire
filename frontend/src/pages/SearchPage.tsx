import { useState } from 'react'
import { searchJobs } from '../api/client'

const EXAMPLES = [
  'What Python skills are most in demand for AI roles?',
  'Which companies are hiring for LLM engineer positions?',
  'What salary ranges are offered for ML engineers?',
  'What cloud skills do AI engineers need?',
]

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [answer, setAnswer] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSearch = async (q = query) => {
    if (!q.trim()) return
    setQuery(q)
    setLoading(true)
    setError('')
    setAnswer('')
    try {
      const result = await searchJobs(q)
      setAnswer(result)
    } catch {
      setError('Search failed. Is the API server running on port 8000?')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-3xl mx-auto px-4 py-10">
      <h1 className="text-3xl font-bold text-gray-900 mb-2">Market Search</h1>
      <p className="text-gray-500 mb-8">
        Ask anything about AI/ML job market requirements. Answers are grounded in real job postings.
      </p>

      {/* Search bar */}
      <div className="flex gap-2 mb-4">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          placeholder="What skills are required for ML engineer roles?"
          className="flex-1 border border-gray-300 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-violet-500 focus:border-transparent"
        />
        <button
          onClick={() => handleSearch()}
          disabled={loading || !query.trim()}
          className="bg-violet-600 hover:bg-violet-700 disabled:opacity-50 text-white font-semibold px-5 py-3 rounded-xl transition-colors"
        >
          {loading ? '...' : 'Search'}
        </button>
      </div>

      {/* Example queries */}
      {!answer && !loading && (
        <div className="mb-8">
          <p className="text-xs text-gray-400 uppercase tracking-wide mb-3">Try an example</p>
          <div className="flex flex-col gap-2">
            {EXAMPLES.map((ex) => (
              <button
                key={ex}
                onClick={() => handleSearch(ex)}
                className="text-left text-sm text-violet-600 hover:text-violet-800 hover:underline"
              >
                → {ex}
              </button>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-4">
          {error}
        </div>
      )}

      {loading && (
        <div className="border border-gray-200 rounded-2xl p-6 animate-pulse">
          <div className="h-4 bg-gray-200 rounded mb-3 w-3/4" />
          <div className="h-4 bg-gray-200 rounded mb-3" />
          <div className="h-4 bg-gray-200 rounded w-5/6" />
        </div>
      )}

      {answer && (
        <div className="border border-violet-200 bg-violet-50 rounded-2xl p-6">
          <div className="flex items-center gap-2 mb-4">
            <div className="w-2 h-2 rounded-full bg-violet-500" />
            <span className="text-xs font-semibold text-violet-600 uppercase tracking-wide">
              Answer grounded in {' '}
              <span className="font-bold">real job postings</span>
            </span>
          </div>
          <p className="text-gray-800 text-sm leading-relaxed whitespace-pre-wrap">{answer}</p>
          <button
            onClick={() => { setAnswer(''); setQuery('') }}
            className="mt-4 text-xs text-gray-400 hover:text-gray-600"
          >
            Clear
          </button>
        </div>
      )}
    </div>
  )
}
