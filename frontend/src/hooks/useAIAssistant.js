import { useState, useCallback, useEffect } from 'react'
import { aiAssistantService } from '../services/aiAssistantService'

export function useAIAssistant() {
  const [history, setHistory] = useState([])
  const [suggestedQuestions, setSuggestedQuestions] = useState([])
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    aiAssistantService.getStatus().then(setStatus).catch(() => {})
    aiAssistantService.getSuggestions().then((s) => {
      if (Array.isArray(s)) setSuggestedQuestions(s)
    }).catch(() => {})
  }, [])

  const ask = useCallback(async (question, hospitalId = null, medicineId = null) => {
    setLoading(true)
    setError(null)
    try {
      const response = await aiAssistantService.ask(question, hospitalId, medicineId)
      setHistory((prev) => [
        ...prev,
        {
          question,
          answer: response.answer,
          timestamp: response.timestamp || new Date().toISOString(),
          sources: response.sources || [],
          confidence: response.confidence,
          method: response.method,
          provider: response.provider,
          suggestions: response.suggestions || [],
        },
      ])
      return response
    } catch (err) {
      setError(err)
      throw err
    } finally {
      setLoading(false)
    }
  }, [])

  const getSuggestions = useCallback(async () => {
    const data = await aiAssistantService.getSuggestions()
    if (Array.isArray(data)) setSuggestedQuestions(data)
    return data
  }, [])

  const getQuickSummary = useCallback(async (kind) => {
    setLoading(true)
    try {
      if (kind === 'stockout_risk') return await aiAssistantService.getShortageSummary()
      if (kind === 'expiry_risk') return await aiAssistantService.getExpirySummary()
      if (kind === 'transfer_recommendations') return await aiAssistantService.getTransferRecommendations()
      if (kind === 'procurement_plan') return await aiAssistantService.getProcurementRecommendations()
      return await aiAssistantService.ask(kind)
    } finally {
      setLoading(false)
    }
  }, [])

  const clearHistory = useCallback(() => setHistory([]), [])

  return {
    history,
    suggestedQuestions,
    status,
    loading,
    error,
    ask,
    sendMessage: ask,
    getQuickSummary,
    getSuggestions,
    getShortageSummary: () => aiAssistantService.getShortageSummary(),
    getExpirySummary: () => aiAssistantService.getExpirySummary(),
    getTransferRecommendations: () => aiAssistantService.getTransferRecommendations(),
    getProcurementRecommendations: () => aiAssistantService.getProcurementRecommendations(),
    clearHistory,
  }
}

export function useAIQuickActions() {
  return useAIAssistant()
}
