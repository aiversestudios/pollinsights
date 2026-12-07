import { useMemo, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { fmtDate, loadPromisesRaw } from '../data'
import { useAsync } from '../useAsync'
import { Empty, SourceLinks, tip } from './common'
import { normalizePromises, STATUS_LABEL, STATUS_ORDER, type Promise_ } from './promises'
import { axisStroke, coral, cursorFill, dim, gold2, gridStroke, leaf, legendStyle, muted, sky } from '../theme'

export const STATUS_COLOR: Record<string, string> = {
  delivered: leaf, partially_delivered: '#c9d97a', in_progress: sky, stalled: coral, not_started: '#d98a7a', unknown: dim, unverified: gold2, not_tracked: dim,
  dropped: muted, withdrawn: muted,
}
export const StatusBadge = ({ s }: { s: string }) => <span className="status" style={{ borderColor: STATUS_COLOR[s] ?? dim, color: STATUS_COLOR[s] ?? muted }}>{STATUS_LABEL[s] ?? s}</span>
const cap = (s: string) => s.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())

export default function PromisesPanel({ ac, seatName }: { ac?: number; seatName?: string }) {
  const q = useAsync(loadPromisesRaw, [])
  const pf = useMemo(() => normalizePromises(q.data), [q.data])
  const [party, setParty] = useState('all'); const [cat, setCat] = useState('all'); const [status, setStatus] = useState('all')
  const [scope, setScope] = useState<'all' | 'local' | 'state'>('all'); const [text, setText] = useState('')
  if (q.data === undefined && !q.error) return <div className="loading">Loading promises…</div>
  if (!pf || pf.promises.length === 0) return <Empty title="Promises vs Delivery">The promises file (<code>data/promises.json</code>) has not been published yet. It is being researched now — every promise will carry its manifesto source and delivery evidence. Nothing is shown until then.</Empty>
  const inScope = (p: Promise_) => !ac || p.scope === 'state' || p.scope === 'statewide' || p.seats.includes(ac)
  const base = pf.promises.filter(inScope)
  const list = base.filter(p => (party === 'all' || p.party === party) && (cat === 'all' || p.category === cat) && (status === 'all' || p.status === status)
    && (scope === 'all' || (scope === 'local' ? p.seats.length > 0 || p.scope === 'constituency' : p.scope === 'state' || p.scope === 'statewide'))
    && (!text || (p.text + ' ' + (p.detail ?? '')).toLowerCase().includes(text.toLowerCase())))
    .sort((a, b) => Number(!!ac && b.seats.includes(ac)) - Number(!!ac && a.seats.includes(ac)))
  const parties = [...new Set(base.map(p => p.party))].sort()
  const score = parties.filter(pt => base.some(p => p.party === pt && p.status !== 'not_tracked')).map(pt => {
    const row: Record<string, any> = { party: pt }
    STATUS_ORDER.forEach(s => { row[s] = base.filter(p => p.party === pt && p.status === s).length })
    return row
  })
  const totals = STATUS_ORDER.map(s => ({ s, n: base.filter(p => p.status === s).length })).filter(x => x.n > 0)
  const localN = ac ? base.filter(p => p.seats.includes(ac)).length : 0
  return (
    <>
      <section className="card">
        <div className="row between">
          <div><h2>Promises vs Delivery — {ac ? seatName : 'Telangana'}</h2>
            <div className="muted small">{base.length} promises{ac ? ` (state-wide + ${localN} specific to this seat)` : ''}{pf.meta.generated_at || pf.meta.updated_at ? ` · data as of ${fmtDate(pf.meta.generated_at ?? pf.meta.updated_at)}` : ''}</div></div>
          <div className="row">{totals.map(t => <span key={t.s} className="row" style={{ gap: '.3rem' }}><StatusBadge s={t.s} /><b>{t.n}</b></span>)}</div>
        </div>
        {score.length > 0 && (
          <ResponsiveContainer width="100%" height={Math.max(120, score.length * 46 + 40)}>
            <BarChart data={score} layout="vertical" margin={{ left: 20, right: 20 }}>
              <CartesianGrid stroke={gridStroke} horizontal={false} />
              <XAxis type="number" stroke={axisStroke} allowDecimals={false} />
              <YAxis type="category" dataKey="party" stroke={axisStroke} width={110} />
              <Tooltip {...tip} cursor={{ fill: cursorFill }} />
              <Legend wrapperStyle={legendStyle} />
              {STATUS_ORDER.filter(s => totals.some(t => t.s === s)).map(s => <Bar key={s} dataKey={s} stackId="a" name={STATUS_LABEL[s]} fill={STATUS_COLOR[s]} />)}
            </BarChart>
          </ResponsiveContainer>
        )}
        {pf.meta.note && <p className="muted small">{String(pf.meta.note)}</p>}
        {pf.meta.ethics && <p className="muted small">{String(pf.meta.ethics)}</p>}
        {pf.meta.parties && <p className="muted small">{Object.entries(pf.meta.parties as Record<string, string>).map(([k, v]) => `${k} = ${v}`).join(' · ')}</p>}
      </section>
      <section className="card">
        <div className="row filters">
          <input placeholder="Search promises" value={text} onChange={e => setText(e.target.value)} />
          <select value={party} onChange={e => setParty(e.target.value)}><option value="all">All parties</option>{parties.map(p => <option key={p}>{p}</option>)}</select>
          <select value={cat} onChange={e => setCat(e.target.value)}><option value="all">All categories</option>{pf.categories.map(c => <option key={c} value={c}>{cap(c)}</option>)}</select>
          <select value={status} onChange={e => setStatus(e.target.value)}><option value="all">All statuses</option>{pf.statuses.map(s => <option key={s} value={s}>{STATUS_LABEL[s] ?? s}</option>)}</select>
          {ac && <select value={scope} onChange={e => setScope(e.target.value as any)}><option value="all">State-wide + local</option><option value="local">This seat only</option><option value="state">State-wide only</option></select>}
          <span className="muted small">{list.length} shown</span>
        </div>
        <div className="promises">
          {list.map(p => (
            <article key={p.id} className="promise" style={{ borderLeftColor: STATUS_COLOR[p.status] ?? dim }}>
              <div className="row between">
                <div className="row"><span className="party">{p.party}</span><span className="chip">{cap(p.category)}</span>{p.seats.length > 0 ? <span className="chip">Seat {p.seats.join(', ')}</span> : <span className="chip">State-wide</span>}{p.election && <span className="muted small">{p.election}</span>}</div>
                <StatusBadge s={p.status} />
              </div>
              {(p.group || p.owner) && <div className="muted small" style={{ marginTop: '.3rem' }}>{p.group ?? ''}{p.owner ? `Implementing agency: ${p.owner}` : ''}</div>}
              <h3>{p.text}</h3>
              {p.detail && <p className="small">{p.detail}</p>}
              {p.statusNote && <p className="small evidence"><b>Delivery evidence:</b> {p.statusNote}</p>}
              {p.deliveryNote && <p className="small muted"><b>Note:</b> {p.deliveryNote}</p>}
              {p.status === 'not_tracked' && <p className="small muted">Delivery is tracked only for the ruling party (INC). This promise is listed for comparison.</p>}
              {p.status === 'unverified' && <p className="small muted">Unverified: no dated evidence of delivery was found.</p>}
              {p.acBasis && <p className="small muted">Seat link: {p.acBasis}</p>}
              <SourceLinks sources={p.sources} label={p.kind === 'local' ? 'Project source' : 'Promise source'} />
              {p.deliverySources.length > 0 && <SourceLinks sources={p.deliverySources} label="Delivery evidence" />}
              {p.hasRoadmap && <div className="mini-roadmap small"><span className="proposal">{p.roadmapLabel ?? 'Proposal — not a government commitment'}</span> {p.targetDays && <span className="chip">{p.targetDays}-day plan</span>} <span className={`cost ${p.costCrore == null ? 'review' : ''}`}>{p.cost ?? 'Cost: internal review needed'}</span></div>}
              {p.lastChecked && <div className="muted small">Last checked {fmtDate(p.lastChecked)}</div>}
            </article>
          ))}
          {list.length === 0 && <p className="muted">No promises match these filters.</p>}
        </div>
      </section>
    </>
  )
}
