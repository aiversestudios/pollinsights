import { useMemo, useState } from 'react'
import { fmt, loadPromisesRaw, loadVentures } from '../data'
import { useAsync } from '../useAsync'
import { Empty, SourceLinks } from './common'
import { horizonLane, isPending, isUnpriced, normalizePromises, type Src } from './promises'
import { StatusBadge } from './PromisesPanel'

interface Item { label?: string; rationale?: string; costBasis?: string; id: string; title: string; origin: string; kind: 'venture' | 'case' | 'promise' | 'roadmap'; lane: ReturnType<typeof horizonLane>; targetDays?: number
  cost?: string; costCrore?: number; sources: Src[]; costSources: Src[]; status?: string; seats: number[] }

const LANES = [
  { id: '100d', label: '100 days', sub: 'Day 1 – 100', glow: '#3fb9a0' },
  { id: '365d', label: '365 days', sub: 'Day 101 – 365', glow: '#58a6ff' },
  { id: '1000d', label: '1000 days', sub: 'Day 366 – 1000', glow: '#b07fe0' },
  { id: 'unscheduled', label: 'To be scheduled', sub: 'Timeline needs internal review', glow: '#d6b15c' },
] as const
const arr = (v: any): any[] => (Array.isArray(v) ? v : [])
const srcs = (v: any): Src[] => arr(v).map(x => (typeof x === 'string' ? { url: x } : x))

export default function RoadmapPanel({ ac, seatName }: { ac?: number; seatName?: string }) {
  const pq = useAsync(loadPromisesRaw, [])
  const vq = useAsync(loadVentures, [])
  const [kinds, setKinds] = useState({ venture: true, case: true, promise: true, roadmap: true })
  const items = useMemo(() => {
    const out: Item[] = []
    const v = vq.data
    arr(v?.sectors).forEach((s: any) => arr(s.proposed_solutions).forEach((p: any, i: number) => {
      const seats = arr(p.affected_seats ?? s.affected_seats).map(Number)
      out.push({ label: p.label, id: `v-${s.id}-${i}`, title: p.text ?? p.title ?? '', origin: `Venture · ${s.title}`, kind: 'venture', lane: horizonLane(p.horizon, p.target_days),
        targetDays: p.target_days, cost: p.cost, costCrore: p.cost_crore ?? p.cost_inr_crore, sources: srcs(p.sources ?? p.source), costSources: srcs(p.cost_source ?? p.cost_sources), seats })
    }))
    arr(v?.case_studies).forEach((c: any) => arr(c.proposed_solutions).forEach((p: any, i: number) => {
      out.push({ label: p.label, id: `c-${c.id}-${i}`, title: p.text ?? p.title ?? '', origin: `Case study · ${c.title}`, kind: 'case', lane: horizonLane(p.horizon, p.target_days),
        targetDays: p.target_days, cost: p.cost, costCrore: p.cost_crore ?? p.cost_inr_crore, sources: srcs(p.sources ?? p.source), costSources: srcs(p.cost_source ?? p.cost_sources), seats: arr(c.affected_constituencies).map(Number) })
    }))
    const pf = normalizePromises(pq.data)
    pf?.promises.filter(p => p.hasRoadmap || (!pf.raw?.local_items && isPending(p.status) && p.status !== 'not_tracked')).forEach(p => out.push({ label: p.roadmapLabel, rationale: p.rationale, costBasis: p.costBasis, id: `p-${p.id}`, title: p.text, origin: p.kind === 'local' ? `Pending local project${p.owner ? ' · ' + p.owner : ''}` : `Pending promise · ${p.party}${p.group ? ' · ' + p.group : ''}`, kind: p.kind === 'local' ? 'roadmap' : 'promise',
      lane: horizonLane(p.horizon, p.targetDays), targetDays: p.targetDays, cost: p.cost, costCrore: p.costCrore, sources: [...p.sources, ...p.deliverySources], costSources: p.costSource ?? [], status: p.status, seats: p.seats }))
    arr(pf?.raw?.roadmap).forEach((r: any, i: number) => out.push({ id: `r-${i}`, title: r.text ?? r.title ?? '', origin: r.origin ?? 'Roadmap', kind: 'roadmap', lane: horizonLane(r.horizon, r.target_days),
      targetDays: r.target_days, cost: r.cost, costCrore: r.cost_crore, sources: srcs(r.sources), costSources: srcs(r.cost_source ?? r.cost_sources), seats: arr(r.ac_nos ?? r.affected_seats).map(Number) }))
    return out.filter(x => x.title && (!ac || x.seats.length === 0 || x.seats.includes(ac)))
  }, [pq.data, vq.data, ac])
  if ((pq.data === undefined && !pq.error) || (vq.data === undefined && !vq.error)) return <div className="loading">Loading roadmap…</div>
  const shown = items.filter(i => kinds[i.kind])
  const priced = shown.filter(i => i.costCrore != null)
  const unpriced = shown.filter(i => isUnpriced(i.cost, i.costCrore))
  const totalCr = priced.reduce((a, b) => a + (b.costCrore ?? 0), 0)
  const kindCount = (k: Item['kind']) => items.filter(i => i.kind === k).length
  return (
    <>
      <section className="card roadmap-head">
        <div className="row between">
          <div><h2>Roadmap — If Given Power{ac ? ` · ${seatName}` : ''}</h2>
            <div className="muted small">The aspirant's campaign proposals — pending promises, local projects and venture solutions — on a 1000-day delivery timeline. These are proposals, not government commitments. Costs are shown only where a sourced figure exists; everything else says “Cost: internal review needed”.</div></div>
          <div className="row">
            {(['promise', 'venture', 'case', 'roadmap'] as const).filter(k => kindCount(k) > 0).map(k => (
              <label key={k} className="chip btn on-toggle"><input type="checkbox" checked={kinds[k]} onChange={e => setKinds({ ...kinds, [k]: e.target.checked })} /> {({ promise: 'Manifesto promises', venture: 'Venture proposals', case: 'Musi case study', roadmap: 'Local projects' })[k]} ({kindCount(k)})</label>
            ))}
          </div>
        </div>
        <div className="stats" style={{ marginTop: '.8rem' }}>
          <div className="stat"><div className="stat-label">Items on roadmap</div><div className="stat-value">{fmt(shown.length)}</div><div className="stat-sub">{LANES.map(l => `${l.label}: ${shown.filter(i => i.lane === l.id).length}`).join(' · ')}</div></div>
          <div className="stat"><div className="stat-label">Total sourced cost (project estimates)</div><div className="stat-value">{priced.length ? `₹${fmt(Math.round(totalCr))} cr` : '—'}</div><div className="stat-sub">{priced.length} priced item{priced.length === 1 ? '' : 's'} · reported project estimates, may overlap</div></div>
          <div className="stat"><div className="stat-label">Unpriced</div><div className="stat-value warn">{fmt(unpriced.length)}</div><div className="stat-sub">Cost: internal review needed</div></div>
        </div>
      </section>
      {items.length === 0 ? (
        <Empty title="Nothing on the roadmap yet">No pending promises or proposed solutions have been published yet (they come from <code>data/promises.json</code> and <code>data/ventures.json</code>, both being researched). The timeline fills in automatically as sourced items are added.</Empty>
      ) : (
        <div className="timeline">
          <div className="axis">
            <div className="axis-line" />
            {[0, 100, 365, 1000].map(d => <div key={d} className="tick" style={{ left: `${(d / 1000) * 100}%` }}><span>Day {d}</span></div>)}
          </div>
          <div className={`lanes n${LANES.filter(l => l.id !== 'unscheduled' || shown.some(i => i.lane === 'unscheduled')).length}`}>
            {LANES.filter(l => l.id !== 'unscheduled' || shown.some(i => i.lane === 'unscheduled')).map(l => {
              const li = shown.filter(i => i.lane === l.id).sort((a, b) => (a.targetDays ?? 9999) - (b.targetDays ?? 9999))
              const lp = li.filter(i => i.costCrore != null).reduce((a, b) => a + (b.costCrore ?? 0), 0)
              return (
                <div key={l.id} className="lane" style={{ ['--glow' as any]: l.glow }}>
                  <div className="lane-head"><div className="lane-title">{l.label}</div><div className="muted small">{l.sub}</div>
                    <div className="small">{li.length} items · {lp ? `₹${fmt(Math.round(lp))} cr sourced` : 'no sourced cost'} · {li.filter(i => isUnpriced(i.cost, i.costCrore)).length} unpriced</div></div>
                  {li.map(i => (
                    <div key={i.id} className="node">
                      <div className="node-dot" />
                      <div className="node-body">
                        <div className="muted small">{i.origin}{i.targetDays != null && ![100, 365, 1000].includes(i.targetDays) && ` · target day ${i.targetDays}`}</div>
                        <div className="node-title">{i.title}</div>
                        <div className="proposal small">{i.label ?? 'Proposal — not a government commitment'}</div>
                        {i.rationale && <details className="small muted"><summary>Why this horizon</summary>{i.rationale}</details>}
                        <div className="row" style={{ marginTop: '.3rem' }}>
                          {i.costCrore != null ? <span className="cost">₹{fmt(i.costCrore)} cr</span> : i.cost && !isUnpriced(i.cost) ? <span className="cost">{i.cost}</span> : <span className="cost review">Cost: internal review needed</span>}
                          {i.status && <StatusBadge s={i.status} />}
                        </div>
                        {(i.costCrore != null || (i.cost && !isUnpriced(i.cost))) && <>{i.costBasis && <div className="small muted">Cost basis: {i.costBasis}</div>}<SourceLinks sources={i.costSources} label="Cost source" /></>}
                        {i.sources.length > 0 && <SourceLinks sources={i.sources.slice(0, 1)} label={i.sources.length > 1 ? `Source (+${i.sources.length - 1} more in Promises tab)` : 'Source'} />}
                      </div>
                    </div>
                  ))}
                  {li.length === 0 && <div className="muted small lane-empty">No items in this lane yet.</div>}
                </div>
              )
            })}
          </div>
        </div>
      )}
      <p className="muted small">Pending promises are placed in a lane only when the source data gives a horizon or target day; otherwise they sit under “To be scheduled”. The Talking Points tab (phase 3) will turn these into speech lines.</p>
    </>
  )
}
