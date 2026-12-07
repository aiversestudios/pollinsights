import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from 'recharts'
import { fmt, loadJobBooths, loadJobs, titleCase } from '../data'
import { useAsync } from '../useAsync'
import type { JobMetrics, JobsData, SupplySummary, Udyam } from '../types2'
import { EstBadge, Empty, SourceLinks, tip } from './common'
import Stat from '../components/Stat'
import { axisStroke, cursorFill, gender, gridStroke, legendStyle } from '../theme'

const SECTOR_LABEL: Record<string, string> = { urban: 'PLFS urban rates', total: 'PLFS rural+urban rates', rural: 'PLFS rural rates' }

export default function JobsPanel({ district, ac }: { district?: string; ac?: number }) {
  const q = useAsync(loadJobs, [])
  if (q.data === undefined && !q.error) return <div className="loading">Loading jobs model…</div>
  const j = q.data
  if (!j) return <Empty title="Jobs (Booth to State)">The jobs model file (<code>data/jobs.json</code>) is not available yet.</Empty>
  const seat = ac ? j.seats.find(s => s.ac_no === ac) : undefined
  const dist = district ? j.districts.find(d => d.slug === district || d.name === district) : seat ? j.districts.find(d => d.name === seat.district) : undefined
  if (ac && !seat) return <Empty title="Jobs (Booth to State)">No roll data for this seat yet, so no estimate.</Empty>
  if (district && !dist) return <><Drill j={j} /><Empty title="Jobs — district">None of our 23 seats are in this district yet, so there is no booth-level estimate. Seats will appear here once their rolls are added.</Empty></>
  return (
    <>
      <Drill j={j} dist={dist?.name} distSlug={dist?.slug ?? undefined} seat={seat ? `${seat.ac_no} · ${titleCase(seat.name)}` : undefined} />
      <div className="est-banner"><EstBadge /> {j.headline_note}</div>
      {seat ? <SeatJobs j={j} ac={seat.ac_no} /> : dist ? <Level j={j} m={dist} title={dist.name} rows={j.seats.filter(s => dist.ac_nos.includes(s.ac_no)).map(s => ({ key: String(s.ac_no), label: `${s.ac_no} · ${titleCase(s.name)}`, to: `/ac/${s.ac_no}/t/jobs`, m: s, voters: s.voters }))} rowLabel="Seat" udyam={dist.supply?.udyam} udyamNote={dist.supply?.note} sector={dist.sector_rates} supply={dist.supply_local} />
        : <Level j={j} m={j.state} title={`Telangana — ${j.state.coverage}`} rows={j.districts.map(d => ({ key: d.name, label: d.name, to: d.slug ? `/d/${d.slug}/jobs` : undefined, m: d, voters: undefined, udyam: d.supply?.udyam }))} rowLabel="District" udyam={j.state.supply?.udyam} udyamNote={j.state.supply?.note} supply={j.state.supply_local} />}
      <Method j={j} />
    </>
  )
}

function Drill({ j, dist, distSlug, seat }: { j: JobsData; dist?: string; distSlug?: string; seat?: string }) {
  return (
    <div className="drill small">
      <span className="muted">Drill:</span>
      <Link to="/jobs">State</Link><span className="sep">›</span>
      {dist ? (distSlug ? <Link to={`/d/${distSlug}/jobs`}>{dist}</Link> : <span>{dist}</span>) : <span className="muted">district</span>}<span className="sep">›</span>
      {seat ? <span className="here">{seat}</span> : <span className="muted">seat</span>}<span className="sep">›</span>
      <span className="muted">booth</span>
      <span className="muted" style={{ marginLeft: 'auto' }}>{j.seats.length} seats with roll data</span>
    </div>
  )
}

function Cards({ m }: { m: JobMetrics }) {
  return (
    <div className="stats wide">
      <Stat label="Est. job-seekers 18–59 (estimate)" value={fmt(m.est_jobseekers_18_59)} sub={`Men ${fmt(m.est_jobseekers_men_18_59)} · Women ${fmt(m.est_jobseekers_women_18_59)}`} />
      <Stat label="Est. young job-seekers 18–35 (estimate)" value={fmt(m.est_jobseekers_youth_18_35)} sub={`of ${fmt(m.youth_18_35)} voters aged 18–35`} />
      <Stat label="Est. labour force 18–59 (estimate)" value={fmt(m.est_labour_force_18_59)} sub={`of ${fmt(m.working_age_18_59)} voters aged 18–59`} />
      <Stat label="Women 18–59 outside labour force (estimate)" value={fmt(m.est_women_outside_labour_force_18_59)} sub={`of ${fmt(m.women_18_59)} women aged 18–59`} />
      <Stat label="Working age 18–59 (roll count)" value={fmt(m.working_age_18_59)} sub={`Men ${fmt(m.men_18_59)} · Women ${fmt(m.women_18_59)}`} />
    </div>
  )
}

function UdyamCard({ u, note, title = 'Supply side — registered MSMEs (Udyam)' }: { u?: Udyam; note?: string; title?: string }) {
  if (!u) return <section className="card"><h2>{title}</h2><p className="nodata-msg">Udyam registration counts not available for this level yet.</p></section>
  return (
    <section className="card">
      <h2>{title}</h2>
      <div className="stats">
        <Stat label="MSME registrations" value={fmt(u.registrations)} sub="official count" />
        <Stat label="Employment declared" value={fmt(u.reported_employment)} sub="self-reported at registration" />
        <Stat label="Women-owned" value={fmt(u.women_owned)} sub={u.registrations ? `${((u.women_owned / u.registrations) * 100).toFixed(1)}% of registrations` : undefined} />
        <Stat label="Micro / Small / Medium" value={`${fmt(u.micro)} / ${fmt(u.small)} / ${fmt(u.medium)}`} />
        <Stat label="Mfg / Services / Trading" value={`${fmt(u.manufacturing)} / ${fmt(u.services)} / ${fmt(u.trading)}`} />
      </div>
      {note && <p className="muted small">{note}</p>}
    </section>
  )
}

type Row = { key: string; label: string; to?: string; m: JobMetrics; voters?: number; udyam?: Udyam }
function Level({ j, m, title, rows, rowLabel, udyam, udyamNote, sector, supply }: { j: JobsData; m: JobMetrics; title: string; rows: Row[]; rowLabel: string; udyam?: Udyam; udyamNote?: string; sector?: string; supply?: SupplySummary }) {
  const chart = rows.map(r => ({ name: r.label.replace(/^\d+ · /, ''), men: r.m.est_jobseekers_men_18_59, women: r.m.est_jobseekers_women_18_59, youth: r.m.est_jobseekers_youth_18_35 }))
  const gaps = j.supply_gaps
  return (
    <>
      <section className="card">
        <div className="row between"><h2>Jobs model — {title}</h2>{sector && <span className="tag">{SECTOR_LABEL[sector] ?? sector}</span>}</div>
        <Cards m={m} />
        <ResponsiveContainer width="100%" height={Math.max(220, rows.length * 30)}>
          <BarChart data={chart} layout="vertical" margin={{ left: 30, right: 20 }}>
            <CartesianGrid stroke={gridStroke} horizontal={false} />
            <XAxis type="number" stroke={axisStroke} tickFormatter={v => (v >= 1000 ? Math.round(v / 1000) + 'k' : String(v))} />
            <YAxis type="category" dataKey="name" stroke={axisStroke} width={150} />
            <Tooltip {...tip} cursor={{ fill: cursorFill }} formatter={(v: any) => fmt(Number(v))} />
            <Legend wrapperStyle={legendStyle} />
            <Bar isAnimationActive={false} dataKey="men" stackId="a" name="Est. job-seekers, men 18–59" fill={gender.men} />
            <Bar isAnimationActive={false} dataKey="women" stackId="a" name="Est. job-seekers, women 18–59" fill={gender.women} radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
        <table className="mini">
          <thead><tr><th>{rowLabel}</th>{rows.some(r => r.voters != null) && <th className="num">Voters</th>}<th className="num">18–59</th><th className="num">Est. labour force</th><th className="num">Est. job-seekers 18–59</th><th className="num">Est. youth job-seekers 18–35</th>{rows.some(r => r.udyam) && <th className="num">MSMEs (Udyam)</th>}</tr></thead>
          <tbody>{rows.map(r => (
            <tr key={r.key}><td>{r.to ? <Link to={r.to}>{r.label}</Link> : r.label}</td>{rows.some(x => x.voters != null) && <td className="num">{fmt(r.voters)}</td>}<td className="num">{fmt(r.m.working_age_18_59)}</td><td className="num">{fmt(r.m.est_labour_force_18_59)}</td><td className="num">{fmt(r.m.est_jobseekers_18_59)}</td><td className="num">{fmt(r.m.est_jobseekers_youth_18_35)}</td>{rows.some(x => x.udyam) && <td className="num">{fmt(r.udyam?.registrations)}</td>}</tr>
          ))}</tbody>
        </table>
        <p className="muted small">Click a {rowLabel.toLowerCase()} to drill down. Est. = estimate.</p>
      </section>
      <SupplyCard j={j} sum={supply} title={`Supply side — where jobs and training are (${title})`} />
      <div className="grid2 eq">
        <UdyamCard u={udyam} note={udyamNote} />
        <section className="card">
          <h2>Supply side — still to source</h2>
          <ul className="gaps">{gaps.map(g => <li key={g.item}><b>{g.item}</b> <span className="pending">{g.status}</span><div className="muted small">{g.note}</div></li>)}</ul>
        </section>
      </div>
    </>
  )
}

function SeatJobs({ j, ac }: { j: JobsData; ac: number }) {
  const s = j.seats.find(x => x.ac_no === ac)!
  const b = useAsync(() => loadJobBooths(ac), [ac])
  const [sort, setSort] = useState<{ k: string; d: number }>({ k: 'est_jobseekers_18_59', d: -1 })
  const [qq, setQ] = useState('')
  const booths = useMemo(() => {
    const list = (b.data?.booths ?? []).filter(x => !qq || String(x.part_no) === qq || (x.station ?? '').toLowerCase().includes(qq.toLowerCase()))
    return [...list].sort((a: any, c: any) => ((a[sort.k] ?? -1) > (c[sort.k] ?? -1) ? 1 : -1) * sort.d)
  }, [b.data, sort, qq])
  const dist = j.districts.find(d => d.name === s.district)
  const th = (k: string, label: string) => <th className="num" onClick={() => setSort({ k, d: sort.k === k ? -sort.d : -1 })}>{label}{sort.k === k ? (sort.d < 0 ? ' ▼' : ' ▲') : ''}</th>
  const top = (b.data?.booths ?? []).slice().sort((a, c) => c.est_jobseekers_youth_18_35 - a.est_jobseekers_youth_18_35).slice(0, 10)
  return (
    <>
      <section className="card">
        <div className="row between"><h2>Jobs model — {s.ac_no} · {titleCase(s.name)}</h2><span className="tag">{SECTOR_LABEL[s.sector_rates]}</span></div>
        <Cards m={s} />
        {top.length > 0 && <p className="small">Booths with the most estimated young job-seekers: {top.map(x => <span key={x.part_no} className="chip">#{x.part_no} · {fmt(x.est_jobseekers_youth_18_35)}</span>)}</p>}
      </section>
      <section className="card">
        <div className="row between"><h2>Booths <EstBadge /></h2><input placeholder="Search booth no. or polling station" value={qq} onChange={e => setQ(e.target.value)} /></div>
        {!b.data ? <div className="loading">Loading booth estimates…</div> : (
          <div className="tablewrap">
            <table>
              <thead><tr>{th('part_no', 'Booth')}<th>Polling station</th>{th('voters', 'Voters')}{th('youth_18_35', '18–35')}{th('working_age_18_59', '18–59')}{th('women_18_59', 'Women 18–59')}{th('est_labour_force_18_59', 'Est. labour force')}{th('est_jobseekers_18_59', 'Est. job-seekers')}{th('est_jobseekers_youth_18_35', 'Est. youth job-seekers')}{th('est_women_outside_labour_force_18_59', 'Est. women outside LF')}</tr></thead>
              <tbody>{booths.map(x => (
                <tr key={x.part_no}><td className="num"><Link to={`/ac/${ac}/booth/${x.part_no}`}>{x.part_no}</Link></td><td className="small">{x.station ?? '—'}</td><td className="num">{fmt(x.voters)}</td><td className="num">{fmt(x.youth_18_35)}</td><td className="num">{fmt(x.working_age_18_59)}</td><td className="num">{fmt(x.women_18_59)}</td><td className="num">{fmt(x.est_labour_force_18_59)}</td><td className="num">{fmt(x.est_jobseekers_18_59)}</td><td className="num">{fmt(x.est_jobseekers_youth_18_35)}</td><td className="num">{fmt(x.est_women_outside_labour_force_18_59)}</td></tr>
              ))}</tbody>
            </table>
          </div>
        )}
        <p className="muted small">Booth estimates use the same state-level PLFS rates for every booth, so they mainly reflect each booth's age and sex mix. Small booths round to small numbers — treat them as indicative.</p>
      </section>
      <SupplyCard j={j} sum={s.supply_local} title={`Supply side — jobs and training in or next to ${titleCase(s.name)}`} seat={s.ac_no} />
      <div className="grid2 eq">
        <UdyamCard u={dist?.supply?.udyam} note={`${s.district} district — ${dist?.supply?.note ?? ''}`} title={`Supply side — MSMEs in ${s.district} district (Udyam)`} />
        <section className="card">
          <h2>MSMEs by PIN code on this seat's booth covers</h2>
          {!s.supply || s.supply.pincodes.length === 0 ? <p className="nodata-msg">No PIN codes were read from this seat's booth covers, or Udyam data is not loaded.</p> : (
            <>
              <table className="mini"><thead><tr><th>PIN</th><th className="num">Registrations</th><th className="num">Employment declared</th><th className="num">Women-owned</th></tr></thead>
                <tbody>{s.supply.pincodes.map(p => <tr key={p.pincode}><td>{p.pincode}</td><td className="num">{fmt(p.registrations)}</td><td className="num">{fmt(p.reported_employment)}</td><td className="num">{fmt(p.women_owned)}</td></tr>)}</tbody></table>
              <p className="muted small">{s.supply.booths_with_pincode} of {s.booth_count} booth covers have a PIN code. {s.supply.note}</p>
            </>
          )}
        </section>
      </div>
    </>
  )
}

const FACT_LABEL: Record<string, string> = {
  plots: 'plots', acres: 'acres', plots_occupied: 'plots occupied', sheds: 'sheds', sheds_occupied: 'sheds occupied', occupancy: 'occupancy',
  manpower: 'manpower', foundation: 'foundation', land_acres: 'land (acres)', min_development_cost_inr_crore: 'min. development cost ₹ crore',
  claimed_jobs: 'jobs claimed', type: 'type', iti_code: 'ITI code',
}
const STATUS_CLS: Record<string, string> = { operational: 'ok', delayed: 'warn' }

function SupplyCard({ j, sum, title, seat }: { j: JobsData; sum?: SupplySummary; title: string; seat?: number }) {
  const cat = j.supply_catalog
  const [kind, setKind] = useState<string>('all')
  if (!cat || !sum) return null
  const ids = new Set(sum.ids)
  const list = cat.entries.filter(e => ids.has(e.id) && (kind === 'all' || e.kind === kind))
  const usedSrc = [...new Set(cat.entries.filter(e => ids.has(e.id)).flatMap(e => e.sources))].map(k => cat.sources[k]).filter(Boolean)
  return (
    <section className="card">
      <h2>{title}</h2>
      {sum.total === 0 ? <p className="nodata-msg">No industrial estate, SEZ, IT tower, ITI or large employer from the official lists is located in this seat.{seat ? ' Residents commute to neighbouring seats — see the district view.' : ''}</p> : (
        <>
          <div className="stats">
            <Stat label="Industrial estates / parks" value={fmt(sum.counts.industrial_estate)} sub={sum.estates_with_plot_data ? `${fmt(sum.estate_plots)} plots · ${fmt(Math.round(sum.estate_acres))} acres (TSIIC, Feb 2019)` : undefined} />
            <Stat label="SEZs (IT / biotech)" value={fmt(sum.counts.it_sez)} sub="operational list, May 2024" />
            <Stat label="IT towers (announced)" value={fmt(sum.counts.it_park)} sub={sum.counts.it_park ? 'delayed per 2025–26 reports' : undefined} />
            <Stat label="ITIs" value={fmt(sum.counts.iti)} sub={`Govt ${sum.itis_govt} (ATC ${sum.itis_atc}) · Private ${sum.itis_private}`} />
            {sum.counts.large_employer > 0 && <Stat label="Large employers" value={fmt(sum.counts.large_employer)} sub={`${fmt(sum.employer_manpower)} manpower (DIC profile, Feb 2019)`} />}
          </div>
          <div className="chips">
            {['all', ...Object.keys(cat.kinds)].filter(k => k === 'all' || sum.counts[k]).map(k => (
              <button key={k} className={`chip btn ${kind === k ? 'on' : ''}`} onClick={() => setKind(k)}>{k === 'all' ? `All (${sum.total})` : `${cat.kinds[k]} (${sum.counts[k]})`}</button>
            ))}
          </div>
          <div className="tablewrap" style={{ maxHeight: 420 }}>
            <table className="mini">
              <thead><tr><th>Name</th><th>Locality</th><th>Seat(s)</th><th>Published facts</th><th>Status</th></tr></thead>
              <tbody>{list.map(e => (
                <tr key={e.id}>
                  <td>{e.name}{e.note && <div className="muted small">{e.note}</div>}</td>
                  <td className="small">{e.locality}</td>
                  <td className="small" title={e.ac_basis}>{e.ac_nos.length ? e.ac_nos.map(a => <Link key={a} className="chip" to={`/ac/${a}/t/jobs`}>{a}</Link>) : <span className="muted">near (outside our seats)</span>}</td>
                  <td className="small">{Object.entries(e.facts).map(([k, v]) => <span key={k} className="chip">{FACT_LABEL[k] ?? k}: {typeof v === 'number' ? fmt(v) : v}</span>)}</td>
                  <td className="small"><span className={`tag sm ${STATUS_CLS[e.status] ?? ''}`}>{e.status}</span> <a className="muted" href={cat.sources[e.sources[0]]?.url} target="_blank" rel="noreferrer">source</a></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
          <p className="muted small">{cat.note} Hover a seat number to see why the place is linked to that seat.</p>
          <SourceLinks sources={usedSrc} />
        </>
      )}
    </section>
  )
}

function Method({ j }: { j: JobsData }) {
  const R = j.plfs.rates
  const row = (k: string, label: string) => (
    <tr key={k}><td>{label}</td>{['rural', 'urban', 'total'].flatMap(s => R[k][s].map((v, i) => <td key={s + i} className="num">{v.toFixed(1)}</td>))}<td className="small muted">{j.plfs.tables[k]}</td></tr>
  )
  return (
    <section className="card method">
      <h3>Method, rates and sources</h3>
      <div className="tablewrap" style={{ maxHeight: 'none' }}>
        <table className="mini">
          <thead><tr><th>Telangana, {j.plfs.status_basis}, %</th><th className="num" colSpan={3}>Rural (M/F/P)</th><th className="num" colSpan={3}>Urban (M/F/P)</th><th className="num" colSpan={3}>Rural+urban (M/F/P)</th><th>Table</th></tr></thead>
          <tbody>
            {row('lfpr_15_29', 'Labour force participation, 15–29')}
            {row('lfpr_15_59', 'Labour force participation, 15–59')}
            {row('ur_15_29', 'Unemployment rate, 15–29')}
            {row('ur_15_59', 'Unemployment rate, 15–59')}
            {row('ur_15_plus', 'Unemployment rate, 15+')}
          </tbody>
        </table>
      </div>
      <p className="small muted">{j.plfs.title} — {j.plfs.period}. {j.plfs.geography}. All-India unemployment rate (15+): {j.plfs.comparison_all_india_ur_15_plus}%.</p>
      <ul className="small muted">
        {Object.entries(j.method.formula).map(([k, v]) => <li key={k}><code>{k}</code> = {v}</li>)}
        {j.method.assumptions.map((a, i) => <li key={i}>{a}</li>)}
        {j.udyam_caveats.map((a, i) => <li key={'u' + i}>Udyam: {a}</li>)}
      </ul>
      <SourceLinks sources={j.sources.map(s => ({ title: s.title, url: s.url, date: s.date }))} />
    </section>
  )
}
