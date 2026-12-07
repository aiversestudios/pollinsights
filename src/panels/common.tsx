import type { ReactNode } from 'react'
import { coral, dim, gold, gold2, leaf, sand, sky, tip as chartTip } from '../theme'
import { sourceFlags } from './promises'

export const CAT_COLORS: Record<string, string> = {
  water: sky, roads: gold, housing: sand, jobs: leaf, health: coral, education: '#7eb8e0',
  power: gold2, drainage: '#3d7c72', garbage: '#a3b87a', law_order: '#c4b08a', farmers: '#6fbf7a', welfare: '#e8c97a',
  musi: '#5aa8b8', other: dim,
}
export const tip = chartTip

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
