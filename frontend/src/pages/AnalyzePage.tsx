import { useRef, useState } from 'react'
import { analyzeResume } from '../api/client'

type Mode = 'paste' | 'upload'

export default function AnalyzePage() {
  const [mode, setMode] = useState<Mode>('paste')
  const [text, setText] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [analysis, setAnalysis] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)

  const canSubmit = mode === 'paste' ? text.trim().length > 100 : file !== null

  const handleSubmit = async () => {
    if (!canSubmit) return
    setLoading(true)
    setError('')
    setAnalysis('')
    try {
      const result = await analyzeResume(mode === 'paste' ? text : file!)
      setAnalysis(result)
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Analysis failed')
    } finally {
      setLoading(false)
    }
  }

  const renderAnalysis = (raw: string) =>
    raw.split('\n').map((line, i) => {
      if (line.startsWith('## ')) return <h2 key={i} className="text-xl font-bold text-gray-900 mt-6 mb-3">{line.slice(3)}</h2>
      if (line.startsWith('### ')) return <h3 key={i} className="text-base font-semibold text-gray-800 mt-4 mb-2">{line.slice(4)}</h3>
      if (line.startsWith('- ') || line.startsWith('* ')) return <li key={i} className="ml-4 text-gray-700 text-sm mb-1">{line.slice(2)}</li>
      if (/^\d+\.\s/.test(line)) return <li key={i} className="ml-4 text-gray-700 text-sm mb-1 list-decimal">{line.replace(/^\d+\.\s/, '')}</li>
      if (line.trim() === '---') return <hr key={i} className="my-4 border-gray-200" />
      if (!line.trim()) return <div key={i} className="h-2" />
      return <p key={i} className="text-gray-700 text-sm mb-1 leading-relaxed">{line}</p>
    })

  return (
    <div className="max-w-3xl mx-auto px-4 py-10">
      <h1 className="text-3xl font-bold text-gray-900 mb-2">Resume Analyzer</h1>
      <p className="text-gray-500 mb-8">
        Paste or upload your resume. The agent will compare it against real AI/ML job postings
        and identify exactly what skills you need to close the gap.
      </p>

      {!analysis && (
        <>
          {/* Mode toggle */}
          <div className="flex gap-1 bg-gray-100 p-1 rounded-xl w-fit mb-6">
            {(['paste', 'upload'] as Mode[]).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                  mode === m ? 'bg-white shadow text-gray-900' : 'text-gray-500 hover:text-gray-700'
                }`}
              >
                {m === 'paste' ? 'Paste text' : 'Upload file'}
              </button>
            ))}
          </div>

          {mode === 'paste' ? (
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste your resume here..."
              rows={14}
              className="w-full border border-gray-300 rounded-xl px-4 py-3 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-violet-500 resize-none mb-4"
            />
          ) : (
            <div
              onClick={() => fileRef.current?.click()}
              className="border-2 border-dashed border-gray-300 hover:border-violet-400 rounded-xl p-12 text-center cursor-pointer transition-colors mb-4"
            >
              <div className="text-3xl mb-2">📄</div>
              {file ? (
                <p className="text-sm font-medium text-gray-900">{file.name}</p>
              ) : (
                <>
                  <p className="text-sm font-medium text-gray-700">Click to upload your resume</p>
                  <p className="text-xs text-gray-400 mt-1">.pdf, .docx, or .txt</p>
                </>
              )}
              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.docx,.doc,.txt"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
            </div>
          )}

          <button
            onClick={handleSubmit}
            disabled={!canSubmit || loading}
            className="w-full bg-violet-600 hover:bg-violet-700 disabled:opacity-50 text-white font-semibold py-3 rounded-xl transition-colors"
          >
            {loading ? 'Analyzing… (this takes ~30 seconds)' : 'Analyze my resume →'}
          </button>

          {loading && (
            <div className="mt-6 space-y-2">
              {['Searching job market for required skills…', 'Comparing your profile to market demand…', 'Generating recommendations…'].map((msg) => (
                <div key={msg} className="flex items-center gap-2 text-sm text-gray-500">
                  <div className="w-1.5 h-1.5 rounded-full bg-violet-400 animate-pulse" />
                  {msg}
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-4 mt-4">
          {error}
        </div>
      )}

      {analysis && (
        <div>
          <div className="bg-white border border-gray-200 rounded-2xl p-8 shadow-sm">
            <ul className="list-none p-0 m-0">
              {renderAnalysis(analysis)}
            </ul>
          </div>
          <button
            onClick={() => { setAnalysis(''); setText(''); setFile(null) }}
            className="mt-6 text-sm text-gray-400 hover:text-gray-600"
          >
            ← Analyze another resume
          </button>
        </div>
      )}
    </div>
  )
}
