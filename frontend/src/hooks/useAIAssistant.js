import { useState, useCallback } from 'react'
import { useMutation, useApi } from './useApi'

// Ask AI assistant
export function useAIAssistant(options = {}) {
  const [history, setHistory] = useState([])
  const [suggestedQuestions, setSuggestedQuestions] = useState([])

  const mutation = useMutation('/ai/assistant/ask', {
    onSuccess: (response) => {
      setHistory(prev => [...prev, {
        question: response.question,
        answer: response.answer,
        timestamp: new Date().toISOString(),
        sources: response.sources,
        confidence: response.confidence,
        method: response.method,
      }])
    },
  })

  const ask = useCallback(async (question) => {
    const response = await mutation.create({ question })
    return response
  }, [mutation])

  const getSuggestions = useCallback(async () => {
    const { data } = await useApi('/ai/assistant/suggestions', { immediate: false }).execute()
    if (data) setSuggestedQuestions(data)
    return data
  }, [])

  const getShortageSummary = useCallback(async () => {
    return useApi('/ai/assistant/shortage-summary', { immediate: false }).execute()
  }, [])

  const getExpirySummary = useCallback(async () => {
    return useApi('/ai/assistant/expiry-summary', { immediate: false }).execute()
  }, [])

  const getTransferRecommendations = useCallback(async () => {
    return useApi('/ai/assistant/transfer-recommendations', { immediate: false }).execute()
  }, [])

  const getProcurementRecommendations = useCallback(async () => {
    return useApi('/ai/assistant/procurement-recommendations', { immediate: false }).execute()
  }, [])

  const clearHistory = useCallback(() => {
    setHistory([])
  }, [])

  return {
    history,
    suggestedQuestions,
    loading: mutation.loading,
    error: mutation.error,
    ask,
    getSuggestions,
    getShortageSummary,
    getExpirySummary,
    getTransferRecommendations,
    getProcurementRecommendations,
    clearHistory,
  }
}

// Quick actions for AI assistant
export function useAIQuickActions() {
  const shortageMutation = useMutation('/ai/assistant/shortage-summary')
  const expiryMutation = useMutation('/ai/assistant/expiry-summary')
  const transferMutation = useMutation('/ai/assistant/transfer-recommendations')
  const procurementMutation = useMutation('/ai/assistant/procurement-recommendations')

  const getShortageSummary = useCallback(async () => shortageMutation.create({}), [shortageMutation])
  const getExpirySummary = useCallback(async () => expiryMutation.create({}), [expiryMutation])
  const getTransferRecommendations = useCallback(async () => transferMutation.create({}), [transferMutation])
  const getProcurementRecommendations = useCallback(async () => procurementMutation.create({}), [procurementMutation])

  return {
    getShortageSummary,
    getExpirySummary,
    getTransferRecommendations,
    getProcurementRecommendations,
    loading: shortageMutation.loading || expiryMutation.loading || transferMutation.loading || procurementMutation.loading,
  }
}