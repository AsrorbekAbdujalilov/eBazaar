import { useEffect, useRef, useState } from 'react'
import { useAuth } from '../store/auth'
import type { WsEvent } from '../api/types'

/**
 * WebSocket hook with exponential-backoff reconnect.
 * Returns `connected`; callers fall back to polling while it is false.
 * JWT goes in the ?token= query string.
 */
export function useSocket(path: string | null, onEvent: (e: WsEvent) => void) {
  const access = useAuth((s) => s.access)
  const [connected, setConnected] = useState(false)
  const handler = useRef(onEvent)
  useEffect(() => {
    handler.current = onEvent
  })

  useEffect(() => {
    if (!path || !access) return
    let ws: WebSocket | null = null
    let timer: ReturnType<typeof setTimeout> | undefined
    let attempt = 0
    let stopped = false

    const open = () => {
      const proto = location.protocol === 'https:' ? 'wss' : 'ws'
      const token = useAuth.getState().access ?? access
      ws = new WebSocket(`${proto}://${location.host}${path}?token=${encodeURIComponent(token)}`)
      ws.onopen = () => {
        attempt = 0
        setConnected(true)
      }
      ws.onmessage = (m) => {
        try {
          handler.current(JSON.parse(m.data) as WsEvent)
        } catch {
          /* ignore malformed */
        }
      }
      ws.onclose = () => {
        setConnected(false)
        if (stopped) return
        timer = setTimeout(open, Math.min(15000, 1000 * 2 ** attempt++))
      }
      ws.onerror = () => ws?.close()
    }
    open()
    return () => {
      stopped = true
      clearTimeout(timer)
      ws?.close()
      setConnected(false)
    }
  }, [path, access])

  return connected
}
