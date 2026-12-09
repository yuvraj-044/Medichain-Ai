import { useState, useRef, useEffect } from 'react'
import {
  Send,
  Bot,
  User,
  Sparkles,
  AlertTriangle,
  Clock,
  Package,
  Trash2,
  Cpu,
} from 'lucide-react'
import { useAIAssistant } from '../hooks'
import { Button, Badge } from '../components/common'

export default function AIAssistant() {
  const [messages, setMessages] = useState([])
  const [inputValue, setInputValue] = useState('')
  const messagesEndRef = useRef(null)

  const {
    suggestedQuestions,
    status,
    loading,
    ask,
    getQuickSummary,
    clearHistory,
  } = useAIAssistant()

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendQuestion = async (query) => {
    if (!query.trim() || loading) return
    setInputValue('')
    setMessages((prev) => [...prev, { role: 'user', content: query, timestamp: new Date() }])
    try {
      const response = await ask(query)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: response.answer,
          sources: response.sources,
          confidence: response.confidence,
          method: response.method,
          provider: response.provider,
          suggestions: response.suggestions,
          timestamp: new Date(),
        },
      ])
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Unable to reach AI Copilot endpoint. Check backend server status.',
          error: true,
          timestamp: new Date(),
        },
      ])
    }
  }

  const handleQuickSummary = async (kind, label) => {
    if (loading) return
    setMessages((prev) => [...prev, { role: 'user', content: label, timestamp: new Date() }])
    try {
      const res = await getQuickSummary(kind)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.answer,
          sources: res.sources,
          method: res.method,
          timestamp: new Date(),
        },
      ])
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: 'Summary generation failed.', error: true, timestamp: new Date() },
      ])
    }
  }

  const quickActions = [
    { label: 'Summarize current shortage risks', kind: 'stockout_risk', icon: AlertTriangle },
    { label: 'Summarize expiry risks', kind: 'expiry_risk', icon: Clock },
    { label: 'Show transfer recommendations', kind: 'transfer_recommendations', icon: Sparkles },
    { label: 'Show procurement plan', kind: 'procurement_plan', icon: Package },
  ]

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500 dark:text-success-400">
            Grounded Decision Intelligence
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">AI Supply Copilot</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Answers strictly from live SQLite/PostgreSQL telemetry — never fabricates stock numbers
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={status?.llm_configured ? 'low' : 'medium'}>
            <Cpu className="w-3 h-3" />
            {status?.llm_configured ? `LLM: ${status.active_provider.toUpperCase()}` : 'DETERMINISTIC RULE ENGINE'}
          </Badge>
          {messages.length > 0 && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => { setMessages([]); clearHistory() }}
              leftIcon={<Trash2 className="w-3.5 h-3.5" />}
            >
              Clear
            </Button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: Quick Summaries & Suggested Prompts */}
        <div className="xl:col-span-4 space-y-4">
          <div className="card p-4 space-y-2">
            <div className="font-mono text-xs uppercase text-neutral-500 mb-2">
              1-Click Executive Briefings
            </div>
            {quickActions.map((qa) => (
              <button
                key={qa.kind}
                type="button"
                disabled={loading}
                onClick={() => handleQuickSummary(qa.kind, qa.label)}
                className="w-full btn-secondary justify-start text-xs py-2.5"
              >
                <qa.icon className="w-4 h-4 text-primary-500 dark:text-success-400 flex-shrink-0" />
                <span className="truncate">{qa.label}</span>
              </button>
            ))}
          </div>

          <div className="card p-4 space-y-2">
            <div className="font-mono text-xs uppercase text-neutral-500 mb-2">
              Suggested Queries
            </div>
            {(suggestedQuestions.length > 0
              ? suggestedQuestions
              : [
                  'What are the current critical shortage risks across the network?',
                  'Which batches are expiring in the next 30 days?',
                  'What are the recommended redistribution transfers?',
                  'What is the current inventory status across the network?',
                ]
            ).map((q, i) => (
              <button
                key={i}
                type="button"
                disabled={loading}
                onClick={() => sendQuestion(q)}
                className="w-full text-left text-xs p-2.5 rounded border border-neutral-200 dark:border-neutral-800 hover:border-primary-500 dark:hover:border-success-400 transition-colors"
              >
                {q}
              </button>
            ))}
          </div>
        </div>

        {/* Right: Chat Terminal */}
        <div className="xl:col-span-8 card flex flex-col" style={{ height: 580 }}>
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto">
                <div className="w-12 h-12 rounded-md bg-primary-500/10 text-primary-500 dark:text-success-400 flex items-center justify-center mb-3">
                  <Bot className="w-6 h-6" />
                </div>
                <h3 className="font-display text-lg font-bold">Ready for Supply Telemetry Queries</h3>
                <p className="text-xs text-neutral-500 mt-1 leading-relaxed">
                  Ask about shortages, demand forecasts, expiring batches, eligible donor hospitals, or procurement costs. Add an optional <code className="font-mono">OPENAI_API_KEY</code> or <code className="font-mono">GEMINI_API_KEY</code> in <code className="font-mono">backend/.env</code> to upgrade to full LLM synthesis.
                </p>
              </div>
            ) : (
              messages.map((m, idx) => (
                <div key={idx} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  {m.role === 'assistant' && (
                    <div className="w-8 h-8 rounded-md bg-primary-500 dark:bg-success-400 text-white dark:text-neutral-950 flex items-center justify-center flex-shrink-0">
                      <Bot className="w-4 h-4" />
                    </div>
                  )}
                  <div
                    className={`max-w-[82%] rounded-lg px-4 py-3 text-sm ${
                      m.role === 'user'
                        ? 'bg-primary-500 text-white dark:bg-success-400 dark:text-neutral-950'
                        : 'bg-neutral-100 dark:bg-neutral-800/80 text-neutral-900 dark:text-neutral-100 border border-neutral-200 dark:border-neutral-700'
                    }`}
                  >
                    <div className="whitespace-pre-line leading-relaxed">{m.content}</div>
                    {m.sources?.length > 0 && (
                      <div className="mt-2 pt-2 border-t border-neutral-200/70 dark:border-neutral-700 flex flex-wrap items-center gap-1.5">
                        <span className="font-mono text-[10px] uppercase text-neutral-500">Sources:</span>
                        {m.sources.map((s, si) => (
                          <Badge key={si} variant="neutral">{s}</Badge>
                        ))}
                      </div>
                    )}
                  </div>
                  {m.role === 'user' && (
                    <div className="w-8 h-8 rounded-md bg-neutral-200 dark:bg-neutral-700 flex items-center justify-center flex-shrink-0">
                      <User className="w-4 h-4" />
                    </div>
                  )}
                </div>
              ))
            )}
            {loading && (
              <div className="flex items-center gap-2 text-xs font-mono text-neutral-500">
                <Bot className="w-4 h-4 animate-pulse text-primary-500" />
                Querying live hospital telemetry...
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault()
              sendQuestion(inputValue)
            }}
            className="p-4 border-t border-neutral-200 dark:border-neutral-800 flex gap-2"
          >
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder="Ask about stockout risks, expiring batches, donor hospitals..."
              className="input flex-1"
              disabled={loading}
            />
            <Button type="submit" disabled={loading || !inputValue.trim()} leftIcon={<Send className="w-4 h-4" />}>
              Ask
            </Button>
          </form>
        </div>
      </div>
    </div>
  )
}
