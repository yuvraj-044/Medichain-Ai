import { useState, useEffect, useRef } from 'react'
import {
  Send,
  Bot,
  User,
  RefreshCw,
  Copy,
  ThumbsUp,
  ThumbsDown,
  Sparkles,
  Lightbulb,
  AlertTriangle,
  Pill,
  Building2,
  Package,
  TrendingUp,
  Clock,
  Zap,
  X,
  Mic,
  MicOff,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useAIAssistant } from '../hooks'
import {
  Card,
  Button,
  Input,
  Badge,
  EmptyState,
  Modal,
} from '../components/common'

export default function AIAssistant() {
  const [messages, setMessages] = useState([])
  const [inputValue, setInputValue] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [showSuggestions, setShowSuggestions] = useState(true)
  const [selectedQuickAction, setSelectedQuickAction] = useState(null)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  const {
    sendMessage,
    getQuickSummary,
    getSuggestions,
    loading: assistantLoading,
    error: assistantError,
  } = useAIAssistant()

  const suggestions = [
    { label: 'Network Overview', query: 'Give me an overview of the entire hospital network status', icon: Building2 },
    { label: 'Critical Shortages', query: 'What are the current critical medicine shortages?', icon: AlertTriangle },
    { label: 'Expiring Medicines', query: 'Which medicines are expiring in the next 30 days?', icon: Clock },
    { label: 'Redistribution Opportunities', query: 'Are there any redistribution opportunities available?', icon: Sparkles },
    { label: 'Procurement Recommendations', query: 'What procurement actions are recommended?', icon: Package },
    { label: 'Consumption Trends', query: 'Show me consumption trends for the last 30 days', icon: TrendingUp },
  ]

  const quickActions = [
    { label: 'Stockout Risk Summary', action: () => getQuickSummary('stockout_risk'), icon: AlertTriangle },
    { label: 'Expiry Risk Summary', action: () => getQuickSummary('expiry_risk'), icon: Clock },
    { label: 'Transfer Recommendations', action: () => getQuickSummary('transfer_recommendations'), icon: Sparkles },
    { label: 'Procurement Plan', action: () => getQuickSummary('procurement_plan'), icon: Package },
  ]

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = async (e) => {
    e.preventDefault()
    if (!inputValue.trim() && !selectedQuickAction) return

    const query = selectedQuickAction || inputValue.trim()
    setInputValue('')
    setSelectedQuickAction(null)
    setShowSuggestions(false)
    setIsLoading(true)

    const userMessage = { role: 'user', content: query, timestamp: new Date() }
    setMessages(prev => [...prev, userMessage])

    try {
      const response = await sendMessage(query)
      const assistantMessage = {
        role: 'assistant',
        content: response.answer,
        sources: response.sources,
        suggestions: response.suggestions,
        timestamp: new Date(),
      }
      setMessages(prev => [...prev, assistantMessage])
    } catch (err) {
      const errorMessage = {
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        error: true,
        timestamp: new Date(),
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleQuickAction = (action) => {
    setSelectedQuickAction(action)
    setTimeout(() => {
      const form = inputRef.current?.closest('form')
      form?.requestSubmit()
    }, 0)
  }

  const handleSuggestionClick = (suggestion) => {
    setInputValue(suggestion)
  }

  const handleFeedback = (messageIndex, positive) => {
    // Send feedback to backend
    console.log('Feedback:', messageIndex, positive)
  }

  const copyMessage = (content) => {
    navigator.clipboard.writeText(content)
  }

  const formatMessage = (content) => {
    // Simple markdown-like formatting
    return content
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/`(.*?)`/g, '<code className="px-1.5 py-0.5 bg-neutral-100 dark:bg-neutral-800 rounded text-sm font-mono">$1</code>')
      .replace(/\n/g, '<br />')
  }

  return (
    <div className="h-[calc(100vh-140px)] flex flex-col">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 p-4 border-b border-neutral-200 dark:border-neutral-700">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-neutral-900 dark:text-white">AI Assistant</h1>
            <p className="text-sm text-neutral-500 dark:text-neutral-400">Ask questions about your hospital network</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={assistantLoading ? 'warning' : 'success'} dot>
            {assistantLoading ? 'Thinking...' : 'Ready'}
          </Badge>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-6" ref={messagesEndRef}>
        {messages.length === 0 && showSuggestions && (
          <div className="space-y-6">
            {/* Welcome message */}
            <div className="flex gap-3">
              <div className="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center flex-shrink-0">
                <Bot className="w-5 h-5" />
              </div>
              <div className="flex-1">
                <p className="text-neutral-900 dark:text-white">Hello! I'm your MediChain AI Assistant. I can help you with:</p>
                <ul className="mt-3 space-y-2 text-sm text-neutral-700 dark:text-neutral-300">
                  <li className="flex items-center gap-2"><Sparkles className="w-4 h-4 text-primary-500" /> Network status and insights</li>
                  <li className="flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-danger-500" /> Critical shortages and alerts</li>
                  <li className="flex items-center gap-2"><Clock className="w-4 h-4 text-warning-500" /> Expiry risks and waste prevention</li>
                  <li className="flex items-center gap-2"><Sparkles className="w-4 h-4 text-success-500" /> Redistribution recommendations</li>
                  <li className="flex items-center gap-2"><Package className="w-4 h-4 text-info-500" /> Procurement planning</li>
                  <li className="flex items-center gap-2"><TrendingUp className="w-4 h-4 text-primary-500" /> Consumption trends and forecasts</li>
                </ul>
              </div>
            </div>

            {/* Quick actions */}
            <div>
              <h3 className="text-sm font-semibold text-neutral-900 dark:text-white mb-3">Quick Actions</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {quickActions.map((action, index) => (
                  <button
                    key={index}
                    onClick={() => handleQuickAction(action.label)}
                    className="p-3 border border-neutral-200 dark:border-neutral-700 rounded-lg text-left hover:border-primary-300 dark:hover:border-primary-700 transition-colors"
                  >
                    <div className="flex items-center gap-2">
                      <action.icon className="w-5 h-5 text-primary-500" />
                      <span className="font-medium text-neutral-900 dark:text-white">{action.label}</span>
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {/* Suggested questions */}
            <div>
              <h3 className="text-sm font-semibold text-neutral-900 dark:text-white mb-3">Suggested Questions</h3>
              <div className="flex flex-wrap gap-2">
                {suggestions.map((suggestion, index) => (
                  <button
                    key={index}
                    onClick={() => handleSuggestionClick(suggestion.query)}
                    className="px-3 py-1.5 text-sm border border-neutral-200 dark:border-neutral-700 rounded-full text-neutral-700 dark:text-neutral-300 hover:border-primary-300 dark:hover:border-primary-700 hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-colors"
                  >
                    {suggestion.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {messages.map((message, index) => (
          <div key={index} className={clsx('flex gap-3', message.role === 'user' && 'flex-row-reverse')}>
            <div className={clsx(
              'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0',
              message.role === 'user'
                ? 'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400'
                : 'bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400'
            )}>
              {message.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>
            <div className={clsx(
              'max-w-[70%] rounded-2xl px-4 py-3',
              message.role === 'user'
                ? 'bg-primary-500 text-white rounded-br-none'
                : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-900 dark:text-white rounded-bl-none'
            )}>
              <div className="prose prose-sm dark:prose-invert max-w-none" dangerouslySetInnerHTML={{ __html: formatMessage(message.content) }} />

              {message.sources && message.sources.length > 0 && (
                <div className="mt-3 pt-3 border-t border-neutral-200 dark:border-neutral-700">
                  <p className="text-xs font-medium text-neutral-500 dark:text-neutral-400 mb-1">Sources:</p>
                  <div className="flex flex-wrap gap-1">
                    {message.sources.map((source, i) => (
                      <Badge key={i} variant="outline" size="sm">{source}</Badge>
                    ))}
                  </div>
                </div>
              )}

              {message.suggestions && message.suggestions.length > 0 && (
                <div className="mt-3 pt-3 border-t border-neutral-200 dark:border-neutral-700">
                  <p className="text-xs font-medium text-neutral-500 dark:text-neutral-400 mb-1">Suggested follow-ups:</p>
                  <div className="flex flex-wrap gap-1">
                    {message.suggestions.map((suggestion, i) => (
                      <button
                        key={i}
                        onClick={() => handleSuggestionClick(suggestion)}
                        className="px-2 py-1 text-xs border border-neutral-200 dark:border-neutral-700 rounded-full text-neutral-600 dark:text-neutral-400 hover:border-primary-300 dark:hover:border-primary-700 hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-colors"
                      >
                        {suggestion}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex items-center gap-2 mt-2">
                <span className="text-xs text-neutral-400 dark:text-neutral-500">
                  {message.timestamp.toLocaleTimeString()}
                </span>
                {message.role === 'assistant' && !message.error && (
                  <>
                    <button
                      onClick={() => handleFeedback(index, true)}
                      className="p-1 text-neutral-400 hover:text-success-500 transition-colors"
                      title="Helpful"
                    >
                      <ThumbsUp className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleFeedback(index, false)}
                      className="p-1 text-neutral-400 hover:text-danger-500 transition-colors"
                      title="Not helpful"
                    >
                      <ThumbsDown className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => copyMessage(message.content)}
                      className="p-1 text-neutral-400 hover:text-primary-500 transition-colors"
                      title="Copy"
                    >
                      <Copy className="w-4 h-4" />
                    </button>
                  </>
                )}
              </div>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center flex-shrink-0">
              <Bot className="w-4 h-4 animate-pulse" />
            </div>
            <div className="bg-neutral-100 dark:bg-neutral-800 text-neutral-900 dark:text-white rounded-2xl rounded-bl-none px-4 py-3">
              <div className="flex gap-1">
                <span className="w-2 h-2 bg-primary-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                <span className="w-2 h-2 bg-primary-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                <span className="w-2 h-2 bg-primary-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
              </div>
            </div>
          </div>
        )}

        {assistantError && (
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-danger-100 dark:bg-danger-900/30 text-danger-600 dark:text-danger-400 flex items-center justify-center flex-shrink-0">
              <AlertTriangle className="w-4 h-4" />
            </div>
            <div className="bg-danger-50 dark:bg-danger-900/20 text-danger-900 dark:text-danger-100 rounded-2xl rounded-bl-none px-4 py-3 border border-danger-200 dark:border-danger-800">
              {assistantError}
            </div>
          </div>
        )}
      </div>

      {/* Input */}
      <form onSubmit={handleSend} className="p-4 border-t border-neutral-200 dark:border-neutral-700">
        <div className="flex items-end gap-2">
          <div className="flex-1 relative">
            <textarea
              ref={inputRef}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder="Ask me anything about your hospital network..."
              className="w-full px-4 py-3 pr-12 border border-neutral-300 dark:border-neutral-600 rounded-xl bg-white dark:bg-neutral-800 text-neutral-900 dark:text-white placeholder-neutral-500 dark:placeholder-neutral-400 resize-none focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent min-h-[52px] max-h-[150px]"
              rows={1}
              disabled={isLoading}
            />
            {inputValue && (
              <button
                type="button"
                onClick={() => setInputValue('')}
                className="absolute right-3 bottom-3 p-1 text-neutral-400 hover:text-neutral-600 dark:hover:text-neutral-300"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>
          <Button
            type="submit"
            disabled={!inputValue.trim() && !selectedQuickAction || isLoading}
            className="h-12 w-12 p-0"
            aria-label="Send message"
          >
            {isLoading ? (
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <Send className="w-5 h-5" />
            )}
          </Button>
        </div>
        <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-2 text-center">
          Press Enter to send • Shift+Enter for new line
        </p>
      </form>
    </div>
  )
}