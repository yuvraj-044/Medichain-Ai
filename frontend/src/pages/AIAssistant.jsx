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
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: err?.response?.data?.detail || 'Unable to reach AI Copilot endpoint. Check backend server status.',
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
      <div className="card p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-[#C87555]">
            Grounded Decision Intelligence
          </div>
          <h1 className="font-display text-2xl font-bold text-[#221A1D] mt-1">AI Decision Assistant</h1>
          <p className="text-sm text-[#5B5052] mt-0.5">
            Answers strictly from live database metrics — never invents or alters stock figures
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
          <div className="card-sand p-5 space-y-2.5">
            <div className="text-xs font-semibold uppercase tracking-wider text-[#542B35] mb-2">
              Quick Executive Briefings
            </div>
            {quickActions.map((qa) => (
              <button
                key={qa.kind}
                type="button"
                disabled={loading}
                onClick={() => handleQuickSummary(qa.kind, qa.label)}
                className="w-full btn-outline btn-sm justify-start text-xs py-2.5"
              >
                <qa.icon className="w-4 h-4 text-[#C87555] flex-shrink-0" />
                <span className="truncate">{qa.label}</span>
              </button>
            ))}
          </div>

          <div className="card p-5 space-y-2.5">
            <div className="text-xs font-semibold uppercase tracking-wider text-[#542B35] mb-2">
              Suggested Questions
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
                className="w-full text-left text-xs p-3 rounded-xl border border-[#E4D9CB] bg-[#FAF7F2] hover:bg-[#F0E5D8] hover:border-[#C87555] text-[#221A1D] transition-colors"
              >
                {q}
              </button>
            ))}
          </div>
        </div>

        {/* Right: Conversation Surface */}
        <div className="xl:col-span-8 card flex flex-col" style={{ height: 580 }}>
          <div className="flex-1 overflow-y-auto p-6 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto">
                <div className="w-12 h-12 rounded-xl bg-[#F0E5D8] text-[#542B35] flex items-center justify-center mb-3">
                  <Bot className="w-6 h-6" />
                </div>
                <h3 className="font-display text-lg font-bold text-[#221A1D]">
                  Ready for Decision Analysis
                </h3>
                <p className="text-xs text-[#5B5052] mt-1.5 leading-relaxed">
                  Ask about stockout risks, demand forecasts, expiring batches, donor hospitals, or procurement plans. Optional external synthesis can be enabled via server environment configuration.
                </p>
              </div>
            ) : (
              messages.map((m, idx) => (
                <div key={idx} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  {m.role === 'assistant' && (
                    <div className="w-8 h-8 rounded-xl bg-[#542B35] text-white flex items-center justify-center flex-shrink-0">
                      <Bot className="w-4 h-4" />
                    </div>
                  )}
                  <div
                    className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm ${
                      m.role === 'user'
                        ? 'bg-[#C87555] text-white'
                        : 'bg-[#FAF7F2] text-[#221A1D] border border-[#E4D9CB]'
                    }`}
                  >
                    <div className="whitespace-pre-line leading-relaxed">{m.content}</div>
                    {m.sources?.length > 0 && (
                      <div className="mt-2.5 pt-2 border-t border-[#E4D9CB] flex flex-wrap items-center gap-1.5">
                        <span className="text-[10px] font-semibold uppercase text-[#766A68]">Sources:</span>
                        {m.sources.map((s, si) => (
                          <Badge key={si} variant="neutral">{s}</Badge>
                        ))}
                      </div>
                    )}
                  </div>
                  {m.role === 'user' && (
                    <div className="w-8 h-8 rounded-xl bg-[#F0E5D8] text-[#542B35] flex items-center justify-center flex-shrink-0">
                      <User className="w-4 h-4" />
                    </div>
                  )}
                </div>
              ))
            )}
            {loading && (
              <div className="flex items-center gap-2 text-xs font-medium text-[#542B35]">
                <Bot className="w-4 h-4 text-[#C87555]" />
                Querying live supply chain metrics...
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault()
              sendQuestion(inputValue)
            }}
            className="p-4 border-t border-[#E4D9CB] bg-[#FAF7F2] flex gap-2.5"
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
