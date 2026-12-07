import { useMemo } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import Breadcrumbs from '../components/Breadcrumbs'
import Stat from '../components/Stat'
import MapView from '../components/MapView'
import { AgeChart, GenderChart } from '../components/Charts'
import BoothTable from '../components/BoothTable'
import BoothCard from '../components/BoothCard'
import BoothMap, { loadBoothPoints } from '../components/BoothMap'
import { fmt, loadAcsGeo, loadConstituency, loadState, pct, titleCase } from '../data'
import { useAsync } from '../useAsync'
import IssuesPanel from '../panels/IssuesPanel'
import PromisesPanel from '../panels/PromisesPanel'
import RoadmapPanel from '../panels/RoadmapPanel'
import JobsPanel from '../panels/JobsPanel'
import TalkingPointsPanel from '../panels/TalkingPointsPanel'

const TABS: { id: string; label: string; soon?: string }[] = [
  { id: 'overview', label: 'Voters & Booths' },
  { id: 'promises', label: 'Promises vs Delivery' },
  { id: 'issues', label: 'Issues & Trends' },
  { id: 'talking', label: 'Talking Points' },
  { id: 'roadmap', label: 'Roadmap (If Given Power)' },
  { id: 'jobs', label: 'Jobs (Booth to State)' },
]

export default function ConstituencyPage() {
  const { ac = '', part, tab: tabParam } = useParams()
  const acNo = Number(ac)
  const nav = useNavigate()
  const tab = tabParam && TABS.some(t => t.id === tabParam) ? tabParam : 'overview'
  const setTab = (t: string) => nav(t === 'overview' ? `/ac/${acNo}` : `/ac/${acNo}/t/${t}`)
  const st = useAsync(loadState, [])
  const geoAll = useAsync(loadAcsGeo, [])
  const hasData = st.data?.constituencies.some(c => c.ac_no === acNo)
  const cd = useAsync(() => (hasData ? loadConstituency(acNo) : Promise.resolve(undefined)), [acNo, hasData])
  const pts = useAsync(() => (hasData ? loadBoothPoints(acNo) : Promise.resolve(null)), [acNo, hasData])
  const feat = geoAll.data?.features.find(f => f.properties.ac_no === acNo)
  const geo = useMemo(() => feat && { type: 'FeatureCollection' as const, features: [feat] }, [feat])
  if (st.error || geoAll.error) return <div className="err">Failed to load: {st.error || geoAll.error}</div>
  if (!st.data || !geoAll.data) return <div className="loading">Loading…</div>
  if (!feat) return <div className="err">Unknown constituency {ac}. <Link to="/">Back</Link></div>
  const p = feat.properties
  const crumbs = [{ label: 'Telangana', to: '/' }, { label: p.district, to: `/d/${p.district_slug}` }, { label: `${acNo} · ${p.name}`, to: part ? `/ac/${acNo}` : undefined }]
  if (!hasData) {
    return (
      <>
        <Breadcrumbs items={crumbs} />
        <section className="card">
          <p className="eyebrow">Assembly constituency</p>
          <h1>{acNo} · {p.name} {p.reservation !== 'GEN' && <span className="tag">{p.reservation}</span>}</h1>
          <p className="lede">Parliamentary constituency: {p.pc_name}</p>
          <p className="nodata-msg">Voter data not yet added for this seat.</p>
        </section>
      </>
    )
  }
  if (cd.error) return <div className="err">Failed to load seat data: {cd.error}</div>
  const c = cd.data
  if (!c) return <><Breadcrumbs items={crumbs} /><div className="loading">Loading seat data…</div></>
  const booth = part ? c.booths.find(b => String(b.part_no) === part) : undefined
  if (booth) crumbs.push({ label: `Booth ${booth.part_no}`, to: undefined })
  const o = c.ocr
  const mism = c.booths.filter(b => b.printed_minus_ocr != null && b.printed_minus_ocr !== 0).length
  return (
    <>
      <Breadcrumbs items={crumbs} />
      <section className="card head">
        <div>
          <p className="eyebrow">Assembly constituency</p>
          <h1>{c.ac_no} · {titleCase(c.name)} {c.reservation !== 'GENERAL' && <span className="tag">{c.reservation}</span>}</h1>
          <p className="lede">{c.district} district · Parliamentary constituency {c.parliamentary_constituency}</p>
        </div>
        <div className="minimap">{geo && <MapView geo={geo} values={{ [String(acNo)]: 1 }} idProp="ac_no" labelProp="name" height={140} highlight={String(acNo)} />}</div>
      </section>
      <div className="tabs" role="tablist">
        {TABS.map(t => (
          <button key={t.id} role="tab" aria-selected={tab === t.id} className={tab === t.id ? 'on' : ''} onClick={() => setTab(t.id)}>
            {t.label}{t.soon && <span className="soon">phase 3</span>}
          </button>
        ))}
      </div>
      {TABS.filter(t => t.id === tab && t.soon).map(t => (
        <section key={t.id} className="card placeholder">
          <h2>{t.label}</h2>
          <p className="badge">Coming in phase 3</p>
          <p className="muted">{t.soon}</p>
          <p className="muted small">No data is shown here yet — nothing on this tab is estimated or made up.</p>
        </section>
      ))}
      {tab === 'promises' && <PromisesPanel ac={acNo} seatName={titleCase(c.name)} />}
      {tab === 'issues' && <IssuesPanel ac={acNo} seatName={titleCase(c.name)} />}
      {tab === 'roadmap' && <RoadmapPanel ac={acNo} seatName={titleCase(c.name)} />}
      {tab === 'jobs' && <JobsPanel ac={acNo} />}
      {tab === 'talking' && <TalkingPointsPanel ac={acNo} seatName={titleCase(c.name)} />}
      {tab === 'overview' && (
        <>
          <div className="stats wide">
            <Stat label="Voters" value={fmt(c.voters)} sub={c.voters_source} />
            <Stat label="Booths" value={fmt(c.booth_count)} />
            <Stat label="Men / Women / Third" value={`${fmt(o.male)} / ${fmt(o.female)} / ${fmt(o.third)}`} sub={`Women ${pct(c.female_share)}`} />
            <Stat label="First-time 18–22" value={fmt(o.age['18-22'])} sub={pct(c.first_time_share)} />
            <Stat label="Youth 18–35" value={fmt(o.youth_18_35)} sub={pct(c.youth_share)} />
            <Stat label="Seniors 60+" value={fmt(o.age['60+'])} sub={pct(c.senior_share)} />
            <Stat label="Working age 18–59" value={fmt(o.working_age_18_59)} sub={`Women 18–59: ${fmt(o.women_18_59)}`} />
            <Stat label="Households (house nos.)" value={fmt(c.households)} sub={`Avg ${c.avg_household_size ?? '—'} voters / house no.`} />
            <Stat label="Printed vs OCR" value={mism === 0 ? 'All booths match' : `${mism} booths differ`} sub={`Printed ${fmt(c.printed.total)} · OCR ${fmt(o.voters)}`} />
          </div>
          <div className="grid2 eq">
            <section className="card"><h2>Age profile</h2><AgeChart c={o} /><p className="muted small">Age unknown/unreadable: {fmt(o.age.unknown)}</p></section>
            <section className="card"><h2>Gender split</h2><GenderChart c={o} /><p className="muted small">Gender from OCR of each roll entry; printed cover totals: men {fmt(c.printed.male)}, women {fmt(c.printed.female)}, third {fmt(c.printed.third)}.</p></section>
          </div>
          <section className="card">
            <h2>Booth map</h2>
            {geo && pts.data ? <BoothMap geo={geo} booths={c.booths} points={pts.data} onSelect={pn => nav(`/ac/${acNo}/booth/${pn}`)} />
              : pts.data === null ? <p className="nodata-msg">Booth locations are not available for this seat yet.</p> : <div className="loading">Loading booth locations…</div>}
          </section>
          <section className="card">
            <h2>Booths</h2>
            <BoothTable booths={c.booths} onOpen={pn => nav(`/ac/${acNo}/booth/${pn}`)} />
          </section>
        </>
      )}
      {booth && <BoothCard ac={acNo} b={booth} onClose={() => nav(`/ac/${acNo}`)} />}
    </>
  )
}
