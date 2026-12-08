import { useState, useCallback, useRef, useEffect } from 'react'
import { api } from '../services/api'

// Generic API hook for any endpoint
export function useApi(endpoint, options = {}) {
  const {
    immediate = true,
    params = {},
    onSuccess,
    onError,
    transform,
  } = options

  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(immediate)
  const [called, setCalled] = useState(false)

  const abortControllerRef = useRef(null)

  const execute = useCallback(async (overrideParams = {}, overrideOptions = {}) => {
    // Cancel previous request
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
    }
    abortControllerRef.current = new AbortController()

    setLoading(true)
    setError(null)
    setCalled(true)

    try {
      const mergedParams = { ...params, ...overrideParams }
      const response = await api.get(endpoint, {
        params: mergedParams,
        signal: abortControllerRef.current.signal,
      })

      let result = response.data.data
      if (transform) {
        result = transform(result)
      }

      setData(result)
      onSuccess?.(result)
      return result
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err)
      onError?.(err)
      throw err
    } finally {
      setLoading(false)
    }
  }, [endpoint, params, onSuccess, onError, transform])

  const mutate = useCallback(async (method, body, mutateOptions = {}) => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
    }
    abortControllerRef.current = new AbortController()

    setLoading(true)
    setError(null)

    try {
      let response
      switch (method) {
        case 'post':
          response = await api.post(endpoint, body, { signal: abortControllerRef.current.signal })
          break
        case 'patch':
          response = await api.patch(endpoint, body, { signal: abortControllerRef.current.signal })
          break
        case 'put':
          response = await api.put(endpoint, body, { signal: abortControllerRef.current.signal })
          break
        case 'delete':
          response = await api.delete(endpoint, { signal: abortControllerRef.current.signal })
          break
        default:
          throw new Error(`Unsupported method: ${method}`)
      }

      let result = response.data.data
      if (transform) {
        result = transform(result)
      }

      setData(result)
      onSuccess?.(result)
      return result
    } catch (err) {
      if (err.name === 'AbortError') return
      setError(err)
      onError?.(err)
      throw err
    } finally {
      setLoading(false)
    }
  }, [endpoint, onSuccess, onError, transform])

  const reset = useCallback(() => {
    setData(null)
    setError(null)
    setLoading(false)
    setCalled(false)
  }, [])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort()
      }
    }
  }, [])

  return {
    data,
    error,
    loading,
    called,
    execute,
    mutate,
    reset,
    // Convenience methods
    get: (p) => execute(p),
    post: (body) => mutate('post', body),
    patch: (body) => mutate('patch', body),
    put: (body) => mutate('put', body),
    delete: () => mutate('delete'),
  }
}

// Paginated list hook
export function usePaginatedList(endpoint, options = {}) {
  const {
    initialPage = 1,
    initialPageSize = 10,
    initialParams = {},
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
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const fetchData = useCallback(async (page = pagination.page, pageSize = pagination.pageSize, params = {}) => {
    setLoading(true)
    setError(null)

    try {
      const response = await api.get(endpoint, {
        params: {
          ...initialParams,
          ...params,
          page,
          page_size: pageSize,
        },
      })

      const result = response.data.data
      setData(result.items || result.data || result)
      setPagination(prev => ({
        ...prev,
        page,
        pageSize,
        total: result.total || 0,
        totalPages: result.total_pages || result.pages || 0,
      }))
      onSuccess?.(result)
      return result
    } catch (err) {
      setError(err)
      onError?.(err)
      throw err
    } finally {
      setLoading(false)
    }
  }, [endpoint, initialParams, pagination.page, pagination.pageSize, onSuccess, onError])

  const setPage = useCallback((page) => {
    fetchData(page, pagination.pageSize)
  }, [fetchData, pagination.pageSize])

  const setPageSize = useCallback((pageSize) => {
    fetchData(1, pageSize)
  }, [fetchData])

  const refresh = useCallback(() => {
    fetchData(pagination.page, pagination.pageSize)
  }, [fetchData, pagination.page, pagination.pageSize])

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
    goToNextPage: () => setPage(pagination.page + 1),
    goToPrevPage: () => setPage(pagination.page - 1),
    goToFirstPage: () => setPage(1),
    goToLastPage: () => setPage(pagination.totalPages),
  }
}

// Infinite scroll hook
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
          page_size: pageSize,
        },
      })

      const result = response.data.data
      const items = result.items || result.data || result

      if (append) {
        setData(prev => [...prev, ...items])
      } else {
        setData(items)
      }

      setHasMore(items.length === pageSize)
      setPage(pageNum)
      onSuccess?.(result)
      return result
    } catch (err) {
      setError(err)
      onError?.(err)
      throw err
    } finally {
      setLoading(false)
      setLoadingMore(false)
    }
  }, [endpoint, initialParams, pageSize, onSuccess, onError])

  const loadMore = useCallback(() => {
    if (!loadingMore && hasMore && !loading) {
      fetchData(page + 1, true)
    }
  }, [fetchData, page, hasMore, loadingMore, loading])

  const refresh = useCallback(() => {
    fetchData(1, false)
  }, [fetchData])

  return {
    data,
    loading,
    loadingMore,
    error,
    hasMore,
    loadMore,
    refresh,
  }
}

// Mutation hook for create/update/delete
export function useMutation(endpoint, options = {}) {
  const {
    onSuccess,
    onError,
    onSettled,
    invalidateKeys = [],
  } = options

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const mutate = useCallback(async (method, body = null, mutateOptions = {}) => {
    setLoading(true)
    setError(null)

    try {
      let response
      const url = mutateOptions.url || endpoint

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

      const result = response.data.data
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
    create: (body) => mutate('post', body),
    update: (body) => mutate('patch', body),
    replace: (body) => mutate('put', body),
    delete: (url) => mutate('delete', null, { url }),
  }
}