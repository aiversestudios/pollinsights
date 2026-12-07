import { useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from 'recharts'
import { fmt, fmtDate, fmtDateTime, loadIssues } from '../data'
import { useAsync } from '../useAsync'
import type { IssueScope, IssuesLatest } from '../types2'
import { CAT_COLORS, Change, Empty, tip } from './common'
import Stat from '../components/Stat'
import { axisStroke, cursorFill, gridStroke, ink, legendStyle, sky } from '../theme'

export default function IssuesPanel({ ac, seatName }: { ac?: number; seatName?: string }) {
  const q = useAsync(loadIssues, [])
  if (q.data === undefined && !q.error) return <div className="loading">Loading issues…</div>
  const d = q.data
  if (!d) return <Empty title="Issues & Trends">The weekly news file (<code>data/issues/latest.json</code>) is not available yet. It is produced by the weekly refresh job.</Empty>
  const scope = ac ? d.seats[String(ac)] : d.state
  if (!scope) return <Empty title="Issues & Trends">No news items tagged to this seat yet.</Empty>
  return <IssuesView d={d} scope={scope} title={ac ? `${seatName ?? 'Seat ' + ac}` : 'Telangana (state-wide)'} isSeat={!!ac} />
}

function IssuesView({ d, scope, title, isSeat }: { d: IssuesLatest; scope: IssueScope; title: string; isSeat: boolean }) {
  const [cat, setCat] = useState<string>('all')
  const [trendCat, setTrendCat] = useState<string>('n_gn')
  const [more, setMore] = useState(false)
  const cw = d.current_week
  const top = scope.categories.filter(c => c.id !== 'other' && c.n > 0).slice(0, 8)
  const heads = useMemo(() => scope.headlines.filter(h => cat === 'all' || h.cats.includes(cat)), [scope, cat])
  const trend = scope.trend.map(t => ({ ...t, label: t.week.replace(/^\d{4}-/, '') }))
  const labelOf = (id: string) => d.categories.find(c => c.id === id)?.label ?? id
  const rising = scope.categories.filter(c => c.id !== 'other' && (c.change ?? 0) > 0).sort((a, b) => (b.change ?? 0) - (a.change ?? 0)).slice(0, 3)
  return (
    <>
      <section className="card">
        <div className="row between">
          <div>
            <h2>Issues &amp; Trends — {title}</h2>
            <div className="muted small">Week {cw.week} ({fmtDate(cw.start)} – {fmtDate(cw.end)}){!cw.complete && ' · week to date'} · refreshed {fmtDateTime(d.generated_at)}</div>
          </div>
          <span className="tag">Weekly refresh · Sundays 06:00 IST</span>
        </div>
        <div className="stats" style={{ marginTop: '.8rem' }}>
          <Stat label="Headlines this week" value={fmt(scope.n)} sub={`${fmt(scope.n_gn)} via Google News search`} />
          <div className="stat"><div className="stat-label">vs last week (Google News)</div><div className="stat-value"><Change v={scope.change} pct={scope.change_pct} /></div><div className="stat-sub">{scope.prev_n_gn != null ? `${fmt(scope.prev_n_gn)} in ${d.previous_week}` : '—'}</div></div>
          <Stat label="Top issue" value={top[0] ? top[0].label : '—'} sub={top[0] ? `${top[0].n} headlines` : undefined} />
          <Stat label="Rising fastest" value={rising[0] ? rising[0].label : '—'} sub={rising.map(r => `${r.label} +${r.change}`).join(' · ') || 'no rise vs last week'} />
        </div>
      </section>
      <div className="grid2 eq">
        <section className="card">
          <h2>Top issues this week</h2>
          {top.length === 0 ? <p className="muted">No tagged headlines this week.</p> : (
            <ResponsiveContainer width="100%" height={Math.max(180, top.length * 34)}>
              <BarChart data={top} layout="vertical" margin={{ left: 20, right: 30 }}>
                <CartesianGrid stroke={gridStroke} horizontal={false} />
                <XAxis type="number" stroke={axisStroke} allowDecimals={false} />
                <YAxis type="category" dataKey="label" stroke={axisStroke} width={130} />
                <Tooltip {...tip} cursor={{ fill: cursorFill }} />
                <Bar dataKey="n" name="Headlines" radius={[0, 4, 4, 0]} fill={sky} isAnimationActive={false}
                  shape={(p: any) => <rect x={p.x} y={p.y} width={p.width} height={p.height} rx={4} fill={CAT_COLORS[p.payload.id] ?? sky} />} />
              </BarChart>
            </ResponsiveContainer>
          )}
          <table className="mini">
            <thead><tr><th>Issue</th><th className="num">This week</th><th className="num">Google News</th><th className="num">Last week</th><th className="num">Change</th></tr></thead>
            <tbody>{scope.categories.filter(c => c.n > 0 || (c.prev_n_gn ?? 0) > 0).map(c => (
              <tr key={c.id}><td><span className="dot" style={{ background: CAT_COLORS[c.id] }} />{c.label}</td><td className="num">{c.n}</td><td className="num">{c.n_gn}</td><td className="num">{c.prev_n_gn ?? '—'}</td><td className="num"><Change v={c.change} pct={c.change_pct} /></td></tr>
            ))}</tbody>
          </table>
        </section>
        <section className="card">
          <div className="row between">
            <h2>Weekly trend</h2>
            <label className="select small">Show{' '}
              <select value={trendCat} onChange={e => setTrendCat(e.target.value)}>
                <option value="n_gn">All headlines</option>
                {d.categories.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}
              </select>
            </label>
          </div>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={trend} margin={{ left: 0, right: 16, top: 8 }}>
              <CartesianGrid stroke={gridStroke} vertical={false} />
              <XAxis dataKey="label" stroke={axisStroke} />
              <YAxis stroke={axisStroke} allowDecimals={false} />
              <Tooltip {...tip} />
              <Legend wrapperStyle={legendStyle} />
              {trendCat === 'n_gn'
                ? top.slice(0, 4).map(c => <Line key={c.id} type="monotone" dataKey={c.id} name={c.label} stroke={CAT_COLORS[c.id]} strokeWidth={1.5} dot={false} />)
                : null}
              <Line isAnimationActive={false} type="monotone" dataKey={trendCat} name={trendCat === 'n_gn' ? 'All headlines' : labelOf(trendCat)} stroke={trendCat === 'n_gn' ? ink : CAT_COLORS[trendCat]} strokeWidth={2.5} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
          <p className="muted small">Weekly counts of headlines found by Google News search (comparable across weeks). {d.weeks.some(w => w.backfilled) ? 'Some earlier weeks were back-filled with dated searches. ' : ''}{d.weeks.length < 3 ? `Only ${d.weeks.length} week(s) collected so far — the trend grows by one point every Sunday. ` : ''}{!cw.complete ? 'The latest week is week-to-date.' : ''}</p>
        </section>
      </div>
      <section className="card">
        <div className="row between">
          <h2>Latest headlines</h2>
          <div className="chips">
            <button className={`chip btn ${cat === 'all' ? 'on' : ''}`} onClick={() => setCat('all')}>All</button>
            {scope.categories.filter(c => c.n > 0).map(c => <button key={c.id} className={`chip btn ${cat === c.id ? 'on' : ''}`} onClick={() => setCat(c.id)}>{c.label} {c.n}</button>)}
          </div>
        </div>
        <ul className="heads">
          {heads.slice(0, more ? heads.length : 15).map((h, i) => (
            <li key={i}>
              <a href={h.url} target="_blank" rel="noreferrer" lang={h.lang}>{h.title}</a>
              <div className="meta">
                <span>{h.source || '—'}</span><span>{fmtDate(h.date)}</span>{h.lang === 'te' && <span className="tag sm">తెలుగు</span>}
                {h.cats.map(c => <span key={c} className="cat" style={{ borderColor: CAT_COLORS[c], color: CAT_COLORS[c] }}>{labelOf(c)}</span>)}
                {isSeat && h.match === 'search' && <span className="muted" title="Google News matched this seat in the article, not the headline">matched in article</span>}
              </div>
            </li>
          ))}
          {heads.length === 0 && <li className="muted">No headlines for this filter.</li>}
        </ul>
        {heads.length > 15 && <button className="chip btn" onClick={() => setMore(!more)}>{more ? 'Show fewer' : `Show all ${heads.length}`}</button>}
        <p className="muted small">Showing the most recent {scope.headlines.length} headlines {isSeat ? 'tagged to this seat' : 'state-wide'}; full weekly lists are in <code>data/issues/{cw.week}.json</code>.</p>
      </section>
      <section className="card method">
        <h3>How this is measured</h3>
        <ul className="small muted">
          <li><b>Sources:</b> {d.method.sources.join(' · ')}</li>
          <li><b>Tagging:</b> {d.method.tagging}</li>
          <li><b>Counting:</b> {d.method.counting}</li>
          <li><b>Stored:</b> {d.method.stored}</li>
          <li><b>Caveat:</b> {d.method.caveat}</li>
        </ul>
      </section>
    </>
  )
}
