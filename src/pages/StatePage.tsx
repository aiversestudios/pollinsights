import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import MapView from '../components/MapView'
import Legend from '../components/Legend'
import Breadcrumbs from '../components/Breadcrumbs'
import Stat from '../components/Stat'
import ScopeTabs from '../components/ScopeTabs'
import { fmt, loadDistrictsGeo, loadState, pct, titleCase } from '../data'
import { METRICS } from '../metrics'
import { useAsync } from '../useAsync'

export default function StatePage() {
  const nav = useNavigate()
  const [metric, setMetric] = useState('voters')
  const st = useAsync(loadState, [])
  const geo = useAsync(loadDistrictsGeo, [])
  const m = METRICS.find(x => x.key === metric)!
  const values = useMemo(() => {
    const out: Record<string, number | undefined> = {}
    st.data?.districts.forEach(d => { out[d.slug] = (d as any)[metric] })
    return out
  }, [st.data, metric])
  if (st.error || geo.error) return <div className="err">Failed to load: {st.error || geo.error}</div>
  if (!st.data || !geo.data) return <div className="loading">Loading Telangana…</div>
  const s = st.data
  const f = m.kind === 'share' ? (n: number) => pct(n) : fmt
  const vs = Object.values(values).filter((v): v is number => v != null)
  return (
    <>
      <Breadcrumbs items={[{ label: 'Telangana' }]} />
      <ScopeTabs base={'/'} />
      <div className="grid2">
        <section className="card">
          <div className="row between">
            <div><p className="eyebrow">Statewide</p><h2>Districts</h2></div>
            <label className="select">Colour by{' '}
              <select value={metric} onChange={e => setMetric(e.target.value)}>
                {METRICS.map(x => <option key={x.key} value={x.key}>{x.label}</option>)}
              </select>
            </label>
          </div>
          <MapView geo={geo.data} values={values} idProp="slug" labelProp="name" height={560}
            onSelect={id => nav(`/d/${id}`)}
            tooltip={p => {
              const d = s.districts.find(x => x.slug === p.slug)
              return `<b>${p.name}</b><br/>${d ? `${m.label}: ${f((d as any)[metric])}<br/>${d.constituency_count} seats with data` : 'voter data not yet added'}`
            }} />
          {vs.length > 0 && <Legend min={Math.min(...vs)} max={Math.max(...vs)} format={f} />}
          <p className="muted small">Click a district to see its assembly constituencies.</p>
        </section>
        <aside className="col">
          <section className="card">
            <p className="eyebrow">Coverage</p>
            <h2>Telangana — roll coverage</h2>
            <div className="stats">
              <Stat label="Voters in our data" value={fmt(s.voters)} sub={`${s.coverage.constituencies_with_data} of ${s.coverage.constituencies_total} seats`} />
              <Stat label="Booths" value={fmt(s.booth_count)} />
              <Stat label="Women" value={pct(s.female_share)} />
              <Stat label="First-time 18–22" value={pct(s.first_time_share)} />
              <Stat label="Seniors 60+" value={pct(s.senior_share)} />
              <Stat label="Districts covered" value={`${s.coverage.districts_with_data} / ${s.coverage.districts_total}`} />
            </div>
            <p className="muted small">Source: {s.source}. Other seats show boundaries only until their rolls are added.</p>
          </section>
          <section className="card">
            <h2>Seats with voter data</h2>
            <table className="mini">
              <thead><tr><th>#</th><th>Seat</th><th>District</th><th className="num">Voters</th></tr></thead>
              <tbody>
                {s.constituencies.map(c => (
                  <tr key={c.ac_no}><td>{c.ac_no}</td><td><Link to={`/ac/${c.ac_no}`}>{titleCase(c.name)}</Link></td><td>{c.district}</td><td className="num">{fmt(c.voters)}</td></tr>
                ))}
              </tbody>
            </table>
          </section>
        </aside>
      </div>
    </>
  )
}
