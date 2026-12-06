import type { Constituency, Geo, StateData } from './types'

const cache = new Map<string, Promise<any>>()
const base = import.meta.env.BASE_URL
export function getJSON<T>(path: string): Promise<T> {
  if (!cache.has(path)) {
    cache.set(path, fetch(base + path).then(r => {
      if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`)
      return r.json()
    }))
  }
  return cache.get(path)!
}
export const loadState = () => getJSON<StateData>('data/state.json')
export const loadConstituency = (ac: number) => getJSON<Constituency>(`data/constituencies/${ac}.json`)
export const loadDistrictsGeo = () => getJSON<Geo>('geo/districts.geojson')
export const loadAcsGeo = () => getJSON<Geo>('geo/acs.geojson')

export const fmt = (n: number | null | undefined) => (n == null ? '—' : n.toLocaleString('en-IN'))
export const pct = (x: number | null | undefined, d = 1) => (x == null ? '—' : (x * 100).toFixed(d) + '%')
export const titleCase = (s: string) => s.toLowerCase().replace(/\b\w/g, c => c.toUpperCase())

/** Like getJSON but resolves to null when the file is missing (404) or not valid JSON — for data that may not exist yet. */
const optCache = new Map<string, Promise<any>>()
export function getOptionalJSON<T>(path: string): Promise<T | null> {
  if (!optCache.has(path)) {
    optCache.set(path, fetch(base + path).then(async r => {
      if (!r.ok) return null
      const t = await r.text()
      try { return JSON.parse(t) } catch { return null }
    }).catch(() => null))
  }
  return optCache.get(path)!
}
export const loadIssues = () => getOptionalJSON<import('./types2').IssuesLatest>('data/issues/latest.json')
export const loadJobs = () => getOptionalJSON<import('./types2').JobsData>('data/jobs.json')
export const loadJobBooths = (ac: number) => getOptionalJSON<import('./types2').JobBooths>(`data/jobs/${ac}.json`)
export const loadPromisesRaw = () => getOptionalJSON<any>('data/promises.json')
export const loadVentures = () => getOptionalJSON<any>('data/ventures.json')

export const signed = (n: number | null | undefined) => (n == null ? '—' : (n > 0 ? '+' : '') + n.toLocaleString('en-IN'))
export const fmtDate = (iso: string | null | undefined) => {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(+d)) return iso
  return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Kolkata' })
}
export const fmtDateTime = (iso: string | null | undefined) => {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(+d)) return iso
  return d.toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Kolkata' }) + ' IST'
}
