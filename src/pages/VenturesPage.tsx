import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import Breadcrumbs from '../components/Breadcrumbs'
import ScopeTabs from '../components/ScopeTabs'
import Md from '../components/Md'
import { fmtDate, loadDistrictsGeo, loadState, loadVentures, titleCase } from '../data'
import { useAsync } from '../useAsync'
import * as type from '../panels/ventureUtil'
import { SourceLinks } from '../panels/common'

export default function VenturesPage() {
  const { slug } = useParams()
  const v = useAsync(loadVentures, [])
  const dg = useAsync(loadDistrictsGeo, [])
  const st = useAsync(loadState, [])
  const [open, setOpen] = useState<string | null>(null)
  const dname = slug ? dg.data?.features.find(f => f.properties.slug === slug)?.properties.name ?? slug : undefined
  const crumbs = slug
    ? [{ label: 'Telangana', to: '/' }, { label: dname ?? slug, to: `/d/${slug}` }, { label: 'Big Government Ventures' }]
    : [{ label: 'Telangana', to: '/' }, { label: 'Big Government Ventures' }]
  const data = v.data as type.Ventures | null | undefined
  const seatName = (n: number) => { const c = st.data?.constituencies.find(x => x.ac_no === n); return c ? `${n} · ${titleCase(c.name)}` : `AC ${n}` }
  const seatsInDistrict = slug ? new Set(st.data?.constituencies.filter(c => st.data?.districts.find(d => d.slug === slug)?.ac_nos.includes(c.ac_no)).map(c => c.ac_no)) : null
  const relevant = (s: type.Sector) => !slug || !dname || s.affected_districts.length === 0 || s.affected_districts.some(d => d.toLowerCase() === dname.toLowerCase()) || s.affected_seats.some(a => seatsInDistrict?.has(a))
  const filledCount = data?.sectors.filter(type.isFilled).length ?? 0
  return (
    <>
      <Breadcrumbs items={crumbs} />
      <ScopeTabs base={slug ? `/d/${slug}` : '/'} />
      <section className="card">
        <div className="row between">
          <h2>Big Government Ventures{dname ? ` — ${dname}` : ' — Telangana'}</h2>
          {data && <span className={filledCount ? 'tag' : 'badge'}>{filledCount ? `${filledCount} of ${data.sectors.length} sectors researched` : 'Research in progress'}</span>}
        </div>
        <p className="muted small">Sector-by-sector view of large public works and schemes: current situation, existing schemes, gaps, proposed solutions, sources and the districts/seats affected. Only sourced content is shown; empty sections say so.{data?.updated_at || data?.generated_at ? ` Data as of ${fmtDate(data.updated_at ?? data.generated_at)}.` : ''}</p>
        {slug && <p className="muted small">Showing sectors that list {dname} (or one of its seats) as affected, plus state-wide sectors.</p>}
      </section>
      {v.data === undefined && !v.error && <div className="loading">Loading…</div>}
      {v.data === null && <div className="nodata-msg">ventures.json is not available.</div>}
      {data?.case_studies?.filter(c => c.pinned).map(c => <CaseStudy key={c.id} c={c} seatName={seatName} />)}
      <div className="sector-grid">
        {data?.sectors.filter(relevant).map(s => {
          const f = type.isFilled(s)
          const isOpen = open === s.id
          return (
            <article key={s.id} className={`card sector ${f ? 'filled' : ''} ${isOpen ? 'open' : ''}`}>
              <div className="sector-head"><span className="icon">{s.icon}</span><div style={{ flex: 1 }}><h3>{s.title}</h3><div className="muted small">{s.subtitle}</div></div>
                {f ? <button className="chip btn" onClick={() => setOpen(isOpen ? null : s.id)}>{isOpen ? 'Collapse' : 'Details'}</button> : <span className="pending small">to be sourced</span>}</div>
              {s.subtopics?.length > 0 && <div className="chips">{s.subtopics.map(t => <span key={t} className="chip">{t}</span>)}</div>}
              {s.case_studies?.map(id => { const c = data.case_studies?.find(x => x.id === id); return c && <a key={id} className="case-link" href={`#case-${id}`} onClick={e => { e.preventDefault(); document.getElementById(`case-${id}`)?.scrollIntoView({ behavior: 'smooth' }) }}>📌 Case study: {c.title}</a> })}
              {!f && <ul className="fields">{type.FIELDS.map(([k, label]) => <li key={k}><span>{label}</span><span className="pending">pending research</span></li>)}</ul>}
              {f && !isOpen && (
                <>
                  {s.current_situation && <p className="small clamp">{type.plain(s.current_situation)}</p>}
                  <ul className="fields">
                    <li><span>Existing schemes</span><span>{s.existing_schemes.length || <i className="pending">none listed</i>}</span></li>
                    <li><span>Gaps</span><span>{s.gaps.length || <i className="pending">none listed</i>}</span></li>
                    <li><span>Proposed solutions</span><span>{s.proposed_solutions.length || <i className="pending">none listed</i>}</span></li>
                    <li><span>Sources</span><span>{s.sources.length || <i className="pending">none</i>}</span></li>
                  </ul>
                </>
              )}
              {f && isOpen && <SectorDetail s={s} seatName={seatName} />}
            </article>
          )
        })}
      </div>
    </>
  )
}

function SectorDetail({ s, seatName }: { s: type.Sector; seatName: (n: number) => string }) {
  const src = (x: any) => type.resolveSource(x, s.sources)
  return (
    <div className="sector-detail">
      <h4>Current situation</h4>
      {s.current_situation ? <Md text={s.current_situation} /> : <p className="pending small">Not yet sourced.</p>}
      <h4>Existing schemes</h4>
      {s.existing_schemes.length ? <ul className="detail-list">{s.existing_schemes.map((x: any, i) => (
        <li key={i}><b>{x.name ?? x.title}</b>{x.department && <span className="muted"> · {x.department}</span>}{x.launched && <span className="muted"> · since {x.launched}</span>}
          {x.budget && <div className="small">Budget: {x.budget}</div>}{x.description && <div className="small">{x.description}</div>}<SourceLinks sources={src(x.source ?? x.sources)} label="Source" /></li>
      ))}</ul> : <p className="pending small">None listed yet.</p>}
      <h4>Gaps</h4>
      {s.gaps.length ? <ul className="detail-list">{s.gaps.map((x: any, i) => <li key={i}>{typeof x === 'string' ? x : x.text}<SourceLinks sources={src(x.source ?? x.sources)} label="Source" /></li>)}</ul> : <p className="pending small">None listed yet.</p>}
      <h4>Proposed solutions</h4>
      {s.proposed_solutions.length ? <ul className="detail-list">{s.proposed_solutions.map((x: any, i) => (
        <li key={i}>{typeof x === 'string' ? x : x.text}<div className="row small" style={{ marginTop: '.2rem' }}>{x.label && <span className="proposal">{x.label}</span>}{x.horizon && <span className="chip">{x.horizon}</span>}<span className={`cost ${!x.cost || /internal review/i.test(x.cost) ? 'review' : ''}`}>{x.cost || 'Cost: internal review needed'}</span></div>{(x.source || x.sources) && <SourceLinks sources={src(x.source ?? x.sources)} label="Source" />}</li>
      ))}</ul> : <p className="pending small">None listed yet.</p>}
      <h4>Affected districts / seats</h4>
      <p className="small">{[...s.affected_districts, ...s.affected_seats.map(seatName)].join(', ') || <span className="pending">Not specified.</span>}</p>
      <SourceLinks sources={s.sources} label="Sector sources" />
      {(s as any).last_checked && <div className="muted small">Last checked {fmtDate((s as any).last_checked)}</div>}
    </div>
  )
}

function CaseStudy({ c, seatName }: { c: type.CaseStudy; seatName: (n: number) => string }) {
  const src = (x: any) => type.resolveSource(x, c.sources)
  const cx = c as any
  const filled = !!(c.problem || c.current_government_approach || c.proposed_solutions?.length)
  return (
    <article id={`case-${c.id}`} className="card case">
      <div className="row between"><div><span className="pin">📌 Featured case study</span><h2>{c.title}</h2></div>{!filled && <span className="badge">Research in progress</span>}</div>
      {c.our_position && <blockquote className="position"><div className="stat-label">Our position</div>{c.our_position}{c.our_position_source && <div className="muted small">{c.our_position_source}</div>}</blockquote>}
      <div className="case-grid">
        <div className="case-col"><h4>The problem</h4>{c.problem ? <Md text={c.problem} /> : <p className="pending small">To be sourced.</p>}
          {cx.problem_details?.length > 0 && <ul className="detail-list">{cx.problem_details.map((d: any, i: number) => <li key={i}>{d.text}<SourceLinks sources={src(d.source ?? d.sources)} label="Source" /></li>)}</ul>}</div>
        <div className="case-col"><h4>Current government approach</h4>{c.current_government_approach ? <Md text={c.current_government_approach} /> : <p className="pending small">To be sourced.</p>}</div>
        <div className="case-col ours"><h4>Our alternative — renovation without demolition</h4>
          {c.proposed_solutions?.length ? <ul className="detail-list">{c.proposed_solutions.map((x: any, i: number) => (
            <li key={i}>{typeof x === 'string' ? x : x.text}<div className="row small" style={{ marginTop: '.2rem' }}>{x.label && <span className="proposal">{x.label}</span>}{x.horizon && <span className="chip">{x.horizon}</span>}<span className={`cost ${!x.cost || /internal review/i.test(x.cost) ? 'review' : ''}`}>{x.cost || 'Cost: internal review needed'}</span></div>{(x.source || x.sources) && <SourceLinks sources={src(x.source ?? x.sources)} label="Source" />}</li>
          ))}</ul> : <p className="pending small">Proposed solutions to be added with sources.</p>}
        </div>
      </div>
      {cx.current_government_approach_details?.length > 0 && <><h4>Timeline of the current approach</h4><ol className="tl">{[...cx.current_government_approach_details].sort((a: any, b: any) => String(a.date ?? '').localeCompare(String(b.date ?? ''))).map((d: any, i: number) => <li key={i}><span className="tl-date">{d.date ? fmtDate(d.date) : '—'}</span><div>{d.text}<SourceLinks sources={src(d.source ?? d.sources)} label="Source" /></div></li>)}</ol></>}
      {cx.costs_reported?.length > 0 && <><h4>Costs reported</h4><table className="mini"><tbody>{cx.costs_reported.map((k: any, i: number) => <tr key={i}><td>{k.label}</td><td className="num">{k.inr_crore != null ? `₹${Number(k.inr_crore).toLocaleString('en-IN')} cr` : '—'}</td><td><SourceLinks sources={src(k.source ?? k.sources)} label="Source" /></td></tr>)}</tbody></table></>}
      {c.affected_constituencies?.length > 0 && <p className="small">Seats along the Musi: {c.affected_constituencies.map(n => <Link key={n} className="chip" to={`/ac/${n}`}>{seatName(n)}</Link>)}</p>}
      {(c as any).timeline?.length > 0 && <><h4>Timeline</h4><ul className="detail-list">{(c as any).timeline.map((t: any, i: number) => <li key={i}><b>{t.date}</b> — {t.event ?? t.text}<SourceLinks sources={src(t.source ?? t.sources)} label="Source" /></li>)}</ul></>}
      {cx.affected_constituencies_basis && <div className="muted small">How seats were matched: {cx.affected_constituencies_basis.method} <SourceLinks sources={src(cx.affected_constituencies_basis.source)} label="Source" />
        {cx.affected_constituencies_basis.seats?.length > 0 && <table className="mini"><thead><tr><th>Seat</th><th className="num">River km in seat</th><th>Confidence</th><th>Note</th></tr></thead><tbody>{cx.affected_constituencies_basis.seats.map((x: any) => <tr key={x.ac_no}><td>{x.ac_no} · {x.name}</td><td className="num">{x.river_km_in_ac ?? '—'}</td><td>{x.confidence}</td><td className="small">{x.note}</td></tr>)}</tbody></table>}</div>}
      <SourceLinks sources={c.sources} label="Sources" />
      {cx.last_checked && <div className="muted small">Last checked {fmtDate(cx.last_checked)}</div>}
      <p className="muted small">Related sectors: {c.related_sectors.join(', ')}. Factual content is shown only with sources.</p>
    </article>
  )
}
