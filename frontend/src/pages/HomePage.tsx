import { useNavigate } from 'react-router-dom'

const features = [
  {
    icon: '🔍',
    title: 'Real Job Data',
    desc: 'Scraped from live AI/ML job boards — not synthetic, not outdated.',
  },
  {
    icon: '🧠',
    title: 'Semantic Search',
    desc: 'Ask anything about the market. Answers grounded in actual postings via RAG.',
  },
  {
    icon: '📋',
    title: 'Skills Gap Analysis',
    desc: 'Upload your resume. Get an honest comparison against what the market wants.',
  },
]

export default function HomePage() {
  const navigate = useNavigate()
  return (
    <div className="max-w-5xl mx-auto px-4 py-20 text-center">
      <div className="inline-block bg-violet-100 text-violet-700 text-sm font-semibold px-4 py-1.5 rounded-full mb-6">
        AI Engineering Job Intelligence
      </div>

      <h1 className="text-5xl font-bold text-gray-900 tracking-tight mb-4">
        Know exactly what the<br />
        <span className="text-violet-600">AI job market wants</span>
      </h1>

      <p className="text-xl text-gray-500 max-w-2xl mx-auto mb-10">
        TechHire Intel scrapes real AI/ML job postings, embeds them into a vector
        database, and uses GPT-4o to tell you what skills you're missing.
      </p>

      <div className="flex gap-4 justify-center mb-20">
        <button
          onClick={() => navigate('/analyze')}
          className="bg-violet-600 hover:bg-violet-700 text-white font-semibold px-6 py-3 rounded-xl transition-colors"
        >
          Analyze my resume →
        </button>
        <button
          onClick={() => navigate('/search')}
          className="border border-gray-300 hover:border-gray-400 text-gray-700 font-semibold px-6 py-3 rounded-xl transition-colors"
        >
          Search the market
        </button>
      </div>

      <div className="grid md:grid-cols-3 gap-6 text-left">
        {features.map((f) => (
          <div key={f.title} className="bg-gray-50 border border-gray-200 rounded-2xl p-6">
            <div className="text-3xl mb-3">{f.icon}</div>
            <h3 className="font-semibold text-gray-900 mb-1">{f.title}</h3>
            <p className="text-gray-500 text-sm">{f.desc}</p>
          </div>
        ))}
      </div>

      <div className="mt-16 bg-gray-900 rounded-2xl p-6 text-left font-mono text-sm">
        <p className="text-gray-500 mb-2"># pipeline</p>
        <p className="text-green-400">scrape_jobs.py <span className="text-gray-500">→</span> clean.py <span className="text-gray-500">→</span> embed.py</p>
        <p className="text-violet-400 mt-1">→ ChromaDB <span className="text-gray-500">→</span> RAG pipeline <span className="text-gray-500">→</span> GPT-4o agent</p>
      </div>
    </div>
  )
}
