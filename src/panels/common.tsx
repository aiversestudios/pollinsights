import { sourceFlags } from './promises'
import type { ReactNode } from 'react'

export const CAT_COLORS: Record<string, string> = {
  water: '#3a95b8', roads: '#d6a35c', housing: '#b07fe0', jobs: '#58c48a', health: '#e06c75', education: '#61afef',
  power: '#e5c07b', drainage: '#4fb8b0', garbage: '#8f9b6a', law_order: '#c678dd', farmers: '#98c379', welfare: '#e07fb0',
  musi: '#56b6c2', other: '#6e7681',
}
export const tip = { contentStyle: { background: '#161b22', border: '1px solid #30363d', color: '#e6edf3' }, itemStyle: { color: '#e6edf3' }, labelStyle: { color: '#8b949e' } }

export function SourceLinks({ sources, label = 'Sources' }: { sources?: { title?: string; url?: string; date?: string | null; publisher?: string; accessed?: string }[] | null; label?: string }) {
  if (!sources || sources.length === 0) return <div className="srcs muted small">{label}: <span className="pending">none yet</span></div>
  return (
    <div className="srcs small">
      <span className="muted">{label}: </span>
      {sources.map((s, i) => (
        <span key={i} className="src">
          {s.url ? <a href={s.url} target="_blank" rel="noreferrer">{s.title || s.publisher || hostOf(s.url)}</a> : <span>{s.title}</span>}
          {s.publisher && s.title && <span className="muted"> · {s.publisher.replace(/\s*\((opinion|opinion\/analysis|analysis)\)\s*$/i, '')}</span>}
          {s.date ? <span className="muted"> · {s.date}</span> : s.accessed ? <span className="muted"> · undated, accessed {s.accessed}</span> : null}
          {sourceFlags(s).map(f => <span key={f} className={`flag ${f}`}>{f}</span>)}
        </span>
      ))}
    </div>
  )
}
export const hostOf = (u: string) => { try { return new URL(u).hostname.replace(/^www\./, '') } catch { return u } }

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <section className="card placeholder"><h2>{title}</h2><p className="nodata-msg">{children}</p></section>
}

export function EstBadge() { return <span className="est">estimate</span> }

export function Change({ v, pct }: { v: number | null | undefined; pct?: number | null }) {
  if (v == null) return <span className="muted small">no prior week</span>
  const cls = v > 0 ? 'up' : v < 0 ? 'down' : 'flat'
  return <span className={`chg ${cls}`}>{v > 0 ? '▲' : v < 0 ? '▼' : '■'} {v > 0 ? '+' : ''}{v}{pct != null ? ` (${pct > 0 ? '+' : ''}${Math.round(pct * 100)}%)` : ''}</span>
}
