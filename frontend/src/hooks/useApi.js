import { useState, useCallback, useRef, useEffect } from 'react'
import { api } from '../services/api'

/**
 * Unwraps either `{ data, meta }` envelopes or raw FastAPI Pydantic responses.
 */
function unwrapPayload(payload) {
  if (payload && typeof payload === 'object' && 'data' in payload && !Array.isArray(payload)) {
    return payload.data
  }
  return payload
}

export function useApi(endpointOrFn, options = {}) {
  const {
    immediate = true,
    params = {},
    onSuccess,
    onError,
    transform,
  } = options

  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(Boolean(immediate))
  const [called, setCalled] = useState(false)

  const abortControllerRef = useRef(null)
  const paramsKey = JSON.stringify(params)

  const execute = useCallback(async (overrideParams = {}) => {
    if (!endpointOrFn) {
      setLoading(false)
      return null
    }

    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
    }
    abortControllerRef.current = new AbortController()

    setLoading(true)
    setError(null)
    setCalled(true)

    try {
      let raw
      if (typeof endpointOrFn === 'function') {
        raw = await endpointOrFn(overrideParams)
      } else {
        const mergedParams = { ...params, ...overrideParams }
        const response = await api.get(endpointOrFn, {
          params: mergedParams,
          signal: abortControllerRef.current.signal,
        })
        raw = unwrapPayload(response.data)
      }

      const result = transform ? transform(raw) : raw
      setData(result)
      onSuccess?.(result)
      return result
    } catch (err) {
      if (err?.name === 'CanceledError' || err?.name === 'AbortError') return undefined
      setError(err)
      onError?.(err)
      return undefined
    } finally {
      setLoading(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [typeof endpointOrFn === 'string' ? endpointOrFn : 'fn', paramsKey])

  useEffect(() => {
    if (immediate) {
      execute()
    }
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort()
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [immediate, execute])

  const mutate = useCallback(async (method, body, mutateOptions = {}) => {
    if (typeof endpointOrFn !== 'string') return undefined
    setLoading(true)
    setError(null)
    try {
      const targetUrl = mutateOptions.url || endpointOrFn
      const response = await api[method](targetUrl, body)
      const raw = unwrapPayload(response.data)
      const result = transform ? transform(raw) : raw
      setData(result)
      onSuccess?.(result)
      return result
    } catch (err) {
      setError(err)
      onError?.(err)
      throw err
    } finally {
      setLoading(false)
    }
  }, [endpointOrFn, onSuccess, onError, transform])

  const reset = useCallback(() => {
    setData(null)
    setError(null)
    setLoading(false)
    setCalled(false)
  }, [])

  return {
    data,
    error,
    loading,
    called,
    execute,
    mutate,
    reset,
    get: (p) => execute(p),
    post: (body) => mutate('post', body),
    patch: (body) => mutate('patch', body),
    put: (body) => mutate('put', body),
    delete: () => mutate('delete'),
  }
}

export function usePaginatedList(endpoint, options = {}) {
  const {
    initialPage = 1,
    initialPageSize = 20,
    initialParams = {},
    immediate = true,
    onSuccess,
    onError,
  } = options

  const [data, setData] = useState([])
  const [pagination, setPagination] = useState({
    page: initialPage,
    pageSize: initialPageSize,
    total: 0,
    totalPages: 0,
  })
  const [loading, setLoading] = useState(Boolean(immediate))
  const [error, setError] = useState(null)
  const [extraParams, setExtraParams] = useState(initialParams)

  const paramsKey = JSON.stringify(extraParams)

  const fetchData = useCallback(async (page = pagination.page, pageSize = pagination.pageSize, params = {}) => {
    if (!endpoint) {
      setLoading(false)
      return null
    }
    setLoading(true)
    setError(null)

    try {
      const cleanParams = Object.fromEntries(
        Object.entries({ ...extraParams, ...params, page, size: pageSize }).filter(
          ([, v]) => v !== '' && v !== null && v !== undefined
        )
      )
      const response = await api.get(endpoint, { params: cleanParams })
      const payload = response.data

      let items = []
      let total = 0
      let totalPages = 0

      if (Array.isArray(payload)) {
        items = payload
        total = payload.length
        totalPages = 1
      } else if (Array.isArray(payload?.data)) {
        items = payload.data
        total = payload.meta?.total ?? items.length
        totalPages = payload.meta?.pages ?? Math.max(1, Math.ceil(total / pageSize))
      } else if (Array.isArray(payload?.items)) {
        items = payload.items
        total = payload.total ?? items.length
        totalPages = payload.pages ?? Math.max(1, Math.ceil(total / pageSize))
      } else if (Array.isArray(payload?.recommendations)) {
        items = payload.recommendations
        total = payload.total ?? payload.total_recommendations ?? items.length
        totalPages = 1
      } else if (Array.isArray(payload?.scenarios)) {
        items = payload.scenarios
        total = payload.total ?? items.length
        totalPages = Math.max(1, Math.ceil(total / pageSize))
      } else if (Array.isArray(payload?.batches)) {
        items = payload.batches
        total = payload.total ?? items.length
        totalPages = Math.max(1, Math.ceil(total / pageSize))
      } else if (payload?.data && typeof payload.data === 'object') {
        items = payload.data.items || payload.data.data || []
        total = payload.meta?.total ?? payload.data.total ?? items.length
        totalPages = payload.meta?.pages ?? Math.max(1, Math.ceil(total / pageSize))
      }

      setData(items)
      setPagination({
        page,
        pageSize,
        total,
        totalPages,
      })
      onSuccess?.(payload)
      return payload
    } catch (err) {
      setError(err)
      onError?.(err)
      return null
    } finally {
      setLoading(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [endpoint, paramsKey])

  useEffect(() => {
    if (immediate) {
      fetchData(initialPage, initialPageSize, extraParams)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [immediate, fetchData])

  const setPage = useCallback((page) => {
    fetchData(page, pagination.pageSize, extraParams)
  }, [fetchData, pagination.pageSize, extraParams])

  const setPageSize = useCallback((pageSize) => {
    fetchData(1, pageSize, extraParams)
  }, [fetchData, extraParams])

  const refresh = useCallback((overrideParams = {}) => {
    if (Object.keys(overrideParams).length > 0) {
      setExtraParams(prev => ({ ...prev, ...overrideParams }))
      return fetchData(1, pagination.pageSize, { ...extraParams, ...overrideParams })
    }
    return fetchData(pagination.page, pagination.pageSize, extraParams)
  }, [fetchData, pagination.page, pagination.pageSize, extraParams])

  return {
    data,
    pagination,
    loading,
    error,
    fetchData,
    setPage,
    setPageSize,
    refresh,
    goToPage: setPage,
    goToNextPage: () => setPage(Math.min(pagination.totalPages || 1, pagination.page + 1)),
    goToPrevPage: () => setPage(Math.max(1, pagination.page - 1)),
    goToFirstPage: () => setPage(1),
    goToLastPage: () => setPage(pagination.totalPages || 1),
  }
}

export function useInfiniteList(endpoint, options = {}) {
  const {
    initialParams = {},
    onSuccess,
    onError,
    pageSize = 20,
  } = options

  const [data, setData] = useState([])
  const [loading, setLoading] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState(null)
  const [hasMore, setHasMore] = useState(true)
  const [page, setPage] = useState(1)

  const fetchData = useCallback(async (pageNum = 1, append = false) => {
    if (pageNum === 1) setLoading(true)
    else setLoadingMore(true)
    setError(null)

    try {
      const response = await api.get(endpoint, {
        params: {
          ...initialParams,
          page: pageNum,
          size: pageSize,
        },
      })
      const payload = response.data
      const items = Array.isArray(payload?.data) ? payload.data : Array.isArray(payload) ? payload : []

      if (append) setData(prev => [...prev, ...items])
      else setData(items)

      setHasMore(items.length === pageSize)
      setPage(pageNum)
      onSuccess?.(payload)
      return payload
    } catch (err) {
      setError(err)
      onError?.(err)
      throw err
    } finally {
      setLoading(false)
      setLoadingMore(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [endpoint, pageSize])

  return {
    data,
    loading,
    loadingMore,
    error,
    hasMore,
    loadMore: () => {
      if (!loadingMore && hasMore && !loading) fetchData(page + 1, true)
    },
    refresh: () => fetchData(1, false),
  }
}

export function useMutation(endpoint, options = {}) {
  const { onSuccess, onError, onSettled } = options
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const mutate = useCallback(async (method, body = null, mutateOptions = {}) => {
    setLoading(true)
    setError(null)

    try {
      const url = mutateOptions.url || endpoint
      let response
      switch (method) {
        case 'post':
          response = await api.post(url, body)
          break
        case 'patch':
          response = await api.patch(url, body)
          break
        case 'put':
          response = await api.put(url, body)
          break
        case 'delete':
          response = await api.delete(url)
          break
        default:
          throw new Error(`Unsupported method: ${method}`)
      }

      const result = unwrapPayload(response.data)
      onSuccess?.(result, mutateOptions)
      onSettled?.(result, null, mutateOptions)
      return result
    } catch (err) {
      setError(err)
      onError?.(err, mutateOptions)
      onSettled?.(null, err, mutateOptions)
      throw err
    } finally {
      setLoading(false)
    }
  }, [endpoint, onSuccess, onError, onSettled])

  return {
    mutate,
    loading,
    error,
    create: (body, opts = {}) => mutate('post', body, opts),
    post: (body, opts = {}) => mutate('post', body, opts),
    update: (body, opts = {}) => mutate('patch', body, opts),
    patch: (body, opts = {}) => mutate('patch', body, opts),
    replace: (body, opts = {}) => mutate('put', body, opts),
    delete: (url) => mutate('delete', null, typeof url === 'string' ? { url } : url),
  }
}
