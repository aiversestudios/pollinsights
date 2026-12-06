import { useEffect, useState } from 'react'
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]): { data?: T; error?: string } {
  const [st, setSt] = useState<{ data?: T; error?: string }>({})
  useEffect(() => {
    let live = true
    setSt({})
    fn().then(d => live && setSt({ data: d }), e => live && setSt({ error: String(e) }))
    return () => { live = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  return st
}
