import { useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import MapView from '../components/MapView'
import Legend from '../components/Legend'
import Breadcrumbs from '../components/Breadcrumbs'
import Stat from '../components/Stat'
import ScopeTabs from '../components/ScopeTabs'
import { fmt, loadAcsGeo, loadDistrictsGeo, loadState, pct, titleCase } from '../data'
import { METRICS } from '../metrics'
import { useAsync } from '../useAsync'

export default function DistrictPage() {
  const { slug = '' } = useParams()
  const nav = useNavigate()
  const [metric, setMetric] = useState('voters')
  const st = useAsync(loadState, [])
  const acs = useAsync(loadAcsGeo, [])
  const dg = useAsync(loadDistrictsGeo, [])
  const geo = useMemo(() => acs.data && { ...acs.data, features: acs.data.features.filter(f => f.properties.district_slug === slug) }, [acs.data, slug])
  const values = useMemo(() => {
    const out: Record<string, number | undefined> = {}
    st.data?.constituencies.forEach(c => { out[String(c.ac_no)] = (c as any)[metric] })
    return out
  }, [st.data, metric])
  if (st.error || acs.error) return <div className="err">Failed to load: {st.error || acs.error}</div>
  if (!st.data || !geo || !dg.data) return <div className="loading">Loading…</div>
  const dfeat = dg.data.features.find(f => f.properties.slug === slug)
  if (!dfeat) return <div className="err">Unknown district “{slug}”. <Link to="/">Back to Telangana</Link></div>
  const d = st.data.districts.find(x => x.slug === slug)
  const m = METRICS.find(x => x.key === metric)!
  const f = m.kind === 'share' ? (n: number) => pct(n) : fmt
  const seatVals = geo.features.map(x => values[String(x.properties.ac_no)]).filter((v): v is number => v != null)
  const seats = geo.features.map(x => x.properties).sort((a, b) => a.ac_no - b.ac_no)
  return (
    <>
      <Breadcrumbs items={[{ label: 'Telangana', to: '/' }, { label: dfeat.properties.name }]} />
      <ScopeTabs base={`/d/${slug}`} />
      <div className="grid2">
        <section className="card">
          <div className="row between">
            <div><p className="eyebrow">District</p><h2>{dfeat.properties.name} — assembly constituencies</h2></div>
            <label className="select">Colour by{' '}
              <select value={metric} onChange={e => setMetric(e.target.value)}>
                {METRICS.map(x => <option key={x.key} value={x.key}>{x.label}</option>)}
              </select>
            </label>
          </div>
          <MapView geo={geo} values={values} idProp="ac_no" labelProp="name" height={560}
            onSelect={id => nav(`/ac/${id}`)}
            tooltip={p => {
              const c = st.data!.constituencies.find(x => x.ac_no === p.ac_no)
              return `<b>${p.ac_no} · ${p.name}</b>${p.reservation !== 'GEN' ? ` (${p.reservation})` : ''}<br/>${c ? `${m.label}: ${f((c as any)[metric])}` : 'voter data not yet added'}`
            }} />
          {seatVals.length > 0 && <Legend min={Math.min(...seatVals)} max={Math.max(...seatVals)} format={f} />}
          <p className="muted small">Seat-to-district assignment for seats without roll data is approximate (largest boundary overlap; post-2008 seats can straddle 2016 district lines).</p>
        </section>
        <aside className="col">
          <section className="card">
            <h2>District summary</h2>
            {d ? (
              <div className="stats">
                <Stat label="Voters in our data" value={fmt(d.voters)} sub={`${d.constituency_count} seats`} />
                <Stat label="Booths" value={fmt(d.booth_count)} />
                <Stat label="Women" value={pct(d.female_share)} />
                <Stat label="First-time 18–22" value={pct(d.first_time_share)} />
                <Stat label="Youth 18–35" value={pct(d.youth_share)} />
                <Stat label="Seniors 60+" value={pct(d.senior_share)} />
              </div>
            ) : <p className="nodata-msg">Voter data not yet added for this district.</p>}
          </section>
          <section className="card">
            <h2>Seats</h2>
            <table className="mini">
              <thead><tr><th>#</th><th>Seat</th><th>Res.</th><th className="num">Voters</th></tr></thead>
              <tbody>
                {seats.map(p => {
                  const c = st.data!.constituencies.find(x => x.ac_no === p.ac_no)
                  return <tr key={p.ac_no} className={c ? '' : 'dim'}><td>{p.ac_no}</td><td><Link to={`/ac/${p.ac_no}`}>{c ? titleCase(c.name) : p.name}</Link></td><td>{p.reservation}</td><td className="num">{c ? fmt(c.voters) : 'not yet added'}</td></tr>
                })}
              </tbody>
            </table>
          </section>
        </aside>
      </div>
    </>
  )
}
