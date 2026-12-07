// Phase 3 — Talking Points. Renders public/data/talking_points/*.json (built offline by pipeline/build_talking_points.py).
// Nothing is generated here: the client only picks a language/audience and fills booth-card templates with booth totals.
import { useMemo, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { fmtDate, fmtDateTime, getOptionalJSON } from '../data'
import { useAsync } from '../useAsync'
import { Empty, SourceLinks } from './common'
import { StatusBadge } from './PromisesPanel'
import { coral, dim, gold, leaf, muted, sky } from '../theme'

export type Lang = 'en' | 'te' | 'hi'
type T = Partial<Record<Lang, string>>
type Src = { title?: string; url?: string; publisher?: string; date?: string | null; accessed?: string }
type Head = { title: string; url: string; source?: string; date?: string }
interface Point { kind: string; ref?: string; status?: string; text: T; sources?: Src[]; caution?: T; estimate?: boolean; headlines?: Head[]; position_note?: string }
interface Commit { kind: string; proposal: true; label?: string; horizon_days?: number; cost?: { inr_crore: number | null; text: string; basis?: string | null }; rationale_en?: string; text: T; sources?: Src[] }
interface Audience { label: T; hook: T; points: Point[]; commitment?: Commit | null }
interface GovItem { ref: string; status: string; scope?: string; text: T; sources?: Src[] }
export interface BoothRow { p: number; st?: string; tags: string[]; c: string[]; v: Record<string, number | null> }
export interface SeatTP {
  ac_no: number; name: T; district: string; old_city: boolean; languages: Lang[]; generated_at: string
  data_as_of: Record<string, any>
  speech: { opening: (Point & { issue: string; issue_label: T; n: number; scope: string; headlines: Head[] }) | null; points: Point[]; commitment: Commit | null; closing: { text: T } }
  audiences: Record<string, Audience>
  governance: { note: T; government: GovItem[]; opposition: GovItem[]; acknowledge: GovItem[] }
  dos: T[]; donts: T[]
  booth_cards: { templates: Record<string, T>; median_voters: number; seat_avg: Record<string, number>; rules: string; booths: BoothRow[] }
}

export const loadTPSeat = (ac: number) => getOptionalJSON<SeatTP>(`data/talking_points/${ac}.json`)
export const loadTPState = () => getOptionalJSON<any>('data/talking_points/state.json')

const LANG_LABEL: Record<Lang, string> = { en: 'EN', te: 'తెలుగు', hi: 'हिंदी' }
const UI: Record<string, Record<Lang, string>> = {
  speech: { en: 'Speech outline', te: 'ప్రసంగ రూపురేఖ', hi: 'भाषण की रूपरेखा' },
  opening: { en: 'Opening', te: 'ప్రారంభం', hi: 'शुरुआत' },
  points: { en: 'Three points', te: 'మూడు అంశాలు', hi: 'तीन बातें' },
  commitment: { en: 'Commitment', te: 'హామీ', hi: 'वादा' },
  closing: { en: 'Closing', te: 'ముగింపు', hi: 'समापन' },
  gov: { en: 'Governance suggestions', te: 'పాలనా సూచనలు', hi: 'शासन के सुझाव' },
  govSit: { en: 'If you are the sitting MLA / government', te: 'మీరు సిట్టింగ్ ఎమ్మెల్యే / ప్రభుత్వం అయితే', hi: 'अगर आप मौजूदा विधायक / सरकार हैं' },
  govOpp: { en: 'If in opposition', te: 'ప్రతిపక్షంలో ఉంటే', hi: 'अगर आप विपक्ष में हैं' },
  ack: { en: 'Delivered — acknowledge (credibility)', te: 'అమలైనవి – ఒప్పుకోండి', hi: 'लागू हो चुका – इसे मानें' },
  dodont: { en: "Do / Don't", te: 'చేయాల్సినవి / చేయకూడనివి', hi: 'क्या करें / क्या न करें' },
  booths: { en: 'Booth worker cards', te: 'బూత్ కార్యకర్త కార్డులు', hi: 'बूथ कार्यकर्ता कार्ड' },
  headlines: { en: 'This week’s headlines', te: 'ఈ వారం వార్తలు', hi: 'इस हफ़्ते की ख़बरें' },
  general: { en: 'General', te: 'సాధారణ', hi: 'आम' },
  audience: { en: 'Audience', te: 'శ్రోతలు', hi: 'श्रोता' },
  verify: { en: 'verify', te: 'ధృవీకరించండి', hi: 'जाँचें' },
  door: { en: 'Door-to-door', te: 'ఇంటింటి ప్రచారం', hi: 'घर-घर' },
}
const STATUS_T: Record<string, Record<Lang, string>> = {
  delivered: { en: 'Delivered', te: 'అమలైంది', hi: 'लागू' }, partial: { en: 'Partly delivered', te: 'పాక్షికం', hi: 'आधा-अधूरा' },
  in_progress: { en: 'In progress', te: 'పనులు జరుగుతున్నాయి', hi: 'काम चल रहा' }, stalled: { en: 'Stalled', te: 'ఆగిపోయింది', hi: 'रुका हुआ' },
  not_started: { en: 'Not started', te: 'మొదలుకాలేదు', hi: 'शुरू नहीं' }, unverified: { en: 'Unverified', te: 'ధృవీకరణ కాలేదు', hi: 'पुष्टि नहीं' },
}
const tx = (t: T | undefined | null, l: Lang) => (t ? t[l] ?? t.en ?? '' : '')
const ui = (k: string, l: Lang) => UI[k]?.[l] ?? UI[k]?.en ?? k
const Status = ({ s, l }: { s?: string; l: Lang }) => (s ? (l === 'en' ? <StatusBadge s={s} /> : <span className="status" style={{ borderColor: dim, color: muted }}>{STATUS_T[s]?.[l] ?? s}</span>) : null)

export function useLang(available: Lang[]): [Lang, (l: Lang) => void] {
  const [l, setL] = useState<Lang>(() => (localStorage.getItem('tp-lang') as Lang) || 'en')
  const set = (x: Lang) => { setL(x); localStorage.setItem('tp-lang', x) }
  const eff: Lang = available.includes(l) ? l : 'en'
  return [eff, set]
}

export function LangToggle({ langs, lang, setLang }: { langs: Lang[]; lang: Lang; setLang: (l: Lang) => void }) {
  return (
    <div className="seg" role="group" aria-label="Language">
      {(['en', 'te', 'hi'] as Lang[]).map(x => (
        <button key={x} className={lang === x ? 'on' : ''} disabled={!langs.includes(x)} title={langs.includes(x) ? '' : 'Hindi version is generated for Old City seats only'} onClick={() => setLang(x)}>{LANG_LABEL[x]}</button>
      ))}
    </div>
  )
}

function AsOf({ d }: { d: Record<string, any> }) {
  return (
    <span className="asof">Generated from data as of {fmtDateTime(d.issues)} · news week {d.issues_week} ({fmtDate(d.issues_window?.[0])} – {fmtDate(d.issues_window?.[1])}) · promises {fmtDate(d.promises)} · jobs {fmtDate(d.jobs)}</span>
  )
}

function Heads({ items }: { items?: Head[] }) {
  if (!items?.length) return null
  return (
    <ul className="tp-heads">
      {items.map((h, i) => <li key={i}><a href={h.url} target="_blank" rel="noreferrer">{h.title}</a> <span className="muted small">· {h.source} · {fmtDate(h.date)}</span></li>)}
    </ul>
  )
}

function PointView({ p, l, n }: { p: Point; l: Lang; n?: number }) {
  return (
    <li className="tp-point">
      <div className="row" style={{ gap: '.4rem' }}>
        {n != null && <span className="tp-num">{n}</span>}
        {p.status && <Status s={p.status} l={l} />}
        {p.estimate && <span className="est">estimate</span>}
        {p.caution && <span className="flag partisan" title={tx(p.caution, l)}>⚠ {ui('verify', l)}</span>}
      </div>
      <p className="tp-text" lang={l}>{tx(p.text, l)}</p>
      {p.caution && <p className="small warn">{tx(p.caution, l)}</p>}
      {p.position_note && <p className="small muted">Position: {p.position_note}</p>}
      <Heads items={p.headlines} />
      {p.sources && p.sources.length > 0 && <SourceLinks sources={p.sources} />}
    </li>
  )
}

function CommitView({ c, l }: { c: Commit; l: Lang }) {
  const review = c.cost?.inr_crore == null
  return (
    <div className="tp-commit">
      <div className="row" style={{ gap: '.4rem' }}>
        <span className="proposal-badge">Proposal</span>
        {c.horizon_days && <span className="chip">{c.horizon_days} days</span>}
        {c.cost && <span className={`cost ${review ? 'review' : ''}`}>{c.cost.text}</span>}
      </div>
      <p className="tp-text" lang={l}>{tx(c.text, l)}</p>
      {c.label && <p className="small muted">{c.label}</p>}
      {l === 'en' && c.rationale_en && <p className="small muted">Why this horizon: {c.rationale_en}</p>}
      {c.cost?.basis && <p className="small muted">Cost basis: {c.cost.basis}</p>}
      {c.sources && c.sources.length > 0 && <SourceLinks sources={c.sources} />}
    </div>
  )
}

function plainText(seat: SeatTP, l: Lang, aud: string): string {
  const lines: string[] = []
  const s = seat.speech
  lines.push(`${tx(seat.name, l)} — ${ui('speech', l)} (${aud === 'general' ? ui('general', l) : tx(seat.audiences[aud]?.label, l)})`)
  lines.push(`Generated from data as of ${fmtDateTime(seat.data_as_of.issues)}`)
  lines.push('')
  const srcLine = (ss?: Src[]) => (ss?.length ? '   Sources: ' + ss.map(x => `${x.publisher ?? x.title} ${x.date ?? ''} ${x.url ?? ''}`.trim()).join(' | ') : '')
  if (aud === 'general') {
    if (s.opening) { lines.push(`${ui('opening', l)}: ${tx(s.opening.text, l)}`); s.opening.headlines.forEach(h => lines.push(`   - ${h.title} (${h.source}) ${h.url}`)) }
    s.points.forEach((p, i) => { lines.push(`${i + 1}. ${tx(p.text, l)}`); const x = srcLine(p.sources); if (x) lines.push(x) })
    if (s.commitment) { lines.push(`${ui('commitment', l)} [PROPOSAL]: ${tx(s.commitment.text, l)}`) }
    lines.push(`${ui('closing', l)}: ${tx(s.closing.text, l)}`)
  } else {
    const a = seat.audiences[aud]
    lines.push(tx(a.hook, l))
    a.points.forEach((p, i) => { lines.push(`${i + 1}. ${tx(p.text, l)}`); const x = srcLine(p.sources); if (x) lines.push(x) })
    if (a.commitment) lines.push(`${ui('commitment', l)} [PROPOSAL]: ${tx(a.commitment.text, l)}`)
  }
  return lines.join('\n')
}

function CopyBtn({ text }: { text: () => string }) {
  const [ok, setOk] = useState(false)
  return (
    <button className="chip btn" onClick={async () => {
      const t = text()
      try { await navigator.clipboard.writeText(t) } catch {
        const ta = document.createElement('textarea'); ta.value = t; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove()
      }
      setOk(true); setTimeout(() => setOk(false), 1500)
    }}>{ok ? '✓ Copied' : '⧉ Copy'}</button>
  )
}

export function fillTemplate(t: string, v: Record<string, number | null>): string {
  return t.replace(/\{([a-z]+)\}/g, (_, k) => {
    const x = v[k]
    if (x == null) return '—'
    if (k.endsWith('p') && k !== 'perday' && x < 1) return (x * 100).toFixed(1) + '%'
    if (k === 'r' || k === 'avg') return String(x)
    return x.toLocaleString('en-IN')
  })
}

export function BoothBullets({ seat, row, l }: { seat: SeatTP; row: BoothRow; l: Lang }) {
  const tp = seat.booth_cards.templates
  return (
    <>
      <ul className="tp-bullets" lang={l}>
        {row.c.map(code => tp[code] && <li key={code}>{fillTemplate(tx(tp[code], l), row.v)}</li>)}
      </ul>
      {tp.door && row.v.hh != null && <p className="tp-door small" lang={l}><b>{ui('door', l)}:</b> {fillTemplate(tx(tp.door, l), row.v).replace(/^[^:]*:\s*/, '')}</p>}
    </>
  )
}

const TAGS: Record<string, string> = { first_time: 'First-time heavy', youth: 'Young', women: 'Women-heavy', seniors: 'Senior-heavy', large: 'Large booth', small: 'Small booth' }

function BoothCards({ seat, l }: { seat: SeatTP; l: Lang }) {
  const [tag, setTag] = useState('all'); const [q, setQ] = useState(''); const [all, setAll] = useState(false)
  const rows = seat.booth_cards.booths.filter(b => (tag === 'all' || b.tags.includes(tag)) && (!q || String(b.p) === q.trim() || (b.st ?? '').toLowerCase().includes(q.toLowerCase())))
  const shown = all ? rows : rows.slice(0, 12)
  return (
    <section className="card tp-section">
      <div className="row between"><h2>{ui('booths', l)} <span className="muted small">({rows.length} of {seat.booth_cards.booths.length})</span></h2>
        <div className="row noprint">
          <input placeholder="Booth no. or station" value={q} onChange={e => setQ(e.target.value)} style={{ width: 180 }} />
          <select value={tag} onChange={e => setTag(e.target.value)}><option value="all">All booths</option>{Object.entries(TAGS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        </div>
      </div>
      <p className="muted small">{seat.booth_cards.rules} Seat median booth: {seat.booth_cards.median_voters.toLocaleString('en-IN')} voters.</p>
      <div className="tp-booths">
        {shown.map(b => (
          <div key={b.p} className="tp-booth">
            <div className="row between"><Link to={`/ac/${seat.ac_no}/booth/${b.p}`}><b>Booth {b.p}</b></Link><span className="muted small">{(b.v.v ?? 0).toLocaleString('en-IN')} voters</span></div>
            <div className="muted small clamp1">{b.st}</div>
            <div className="chips">{b.tags.map(t => <span key={t} className="chip">{TAGS[t]}</span>)}</div>
            <BoothBullets seat={seat} row={b} l={l} />
          </div>
        ))}
      </div>
      {rows.length > 12 && <button className="chip btn noprint" onClick={() => setAll(!all)}>{all ? 'Show fewer' : `Show all ${rows.length}`}</button>}
    </section>
  )
}

function GovList({ items, l, title, icon }: { items: GovItem[]; l: Lang; title: string; icon: ReactNode }) {
  return (
    <div className="tp-gov-col">
      <h3>{icon} {title}</h3>
      {items.length === 0 && <p className="muted small">No items in the data for this seat.</p>}
      <ul className="tp-list">
        {items.map((g, i) => (
          <li key={i} className="tp-point">
            <div className="row" style={{ gap: '.4rem' }}><Status s={g.status} l={l} /><span className="chip">{g.scope === 'seat' ? 'Seat project' : g.scope === 'city' ? 'City-wide' : 'State promise'}</span></div>
            <p className="tp-text" lang={l}>{tx(g.text, l)}</p>
            <SourceLinks sources={g.sources} />
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function TalkingPointsPanel({ ac, seatName }: { ac?: number; seatName?: string }) {
  if (ac == null) return <StateTalkingPoints />
  return <SeatTalkingPoints key={ac} ac={ac} seatName={seatName} />
}

function SeatTalkingPoints({ ac, seatName }: { ac: number; seatName?: string }) {
  const q = useAsync(() => loadTPSeat(ac), [ac])
  const seat = q.data
  const [lang, setLang] = useLang(seat?.languages ?? ['en'])
  const [aud, setAud] = useState('general')
  if (q.data === undefined && !q.error) return <div className="loading">Loading talking points…</div>
  if (!seat) return <Empty title="Talking Points">Talking points for {seatName ?? `seat ${ac}`} are not generated yet. Run <code>python3 pipeline/build_talking_points.py</code>.</Empty>
  const l = lang
  const s = seat.speech
  const a = aud === 'general' ? null : seat.audiences[aud]
  return (
    <div className="tp">
      <section className="card tp-bar">
        <div className="row between">
          <div>
            <h2 style={{ marginBottom: '.2rem' }}>Talking Points — {tx(seat.name, l)}</h2>
            <AsOf d={seat.data_as_of} />
          </div>
          <div className="row noprint">
            <LangToggle langs={seat.languages} lang={l} setLang={setLang} />
            <label className="select small">{ui('audience', l)}{' '}
              <select value={aud} onChange={e => setAud(e.target.value)}>
                <option value="general">{ui('general', l)}</option>
                {Object.entries(seat.audiences).map(([k, v]) => <option key={k} value={k}>{tx(v.label, l)}</option>)}
              </select>
            </label>
            <CopyBtn text={() => plainText(seat, l, aud)} />
            <button className="chip btn" onClick={() => window.print()}>🖨 Print</button>
          </div>
        </div>
        <p className="muted small">Built offline from the data files only — every point lists its sources; roadmap items are <span className="proposal-badge">Proposal</span> (Aspirant's campaign roadmap, not government commitments). Audience variants use age and gender only.{seat.old_city ? ' Hindi version provided for this Old City seat (language only).' : ''}</p>
      </section>

      <section className="card tp-section">
        <div className="row between"><h2>{ui('speech', l)}{a ? ` · ${tx(a.label, l)}` : ''}</h2></div>
        {!a && (
          <>
            {s.opening && (
              <div className="tp-block">
                <h3>{ui('opening', l)} {s.opening.scope === 'state' && <span className="chip">statewide</span>}</h3>
                <p className="tp-text tp-lead" lang={l}>{tx(s.opening.text, l)}</p>
                {s.opening.headlines.length > 0 && <><div className="muted small">{ui('headlines', l)}:</div><Heads items={s.opening.headlines} /></>}
              </div>
            )}
            <div className="tp-block">
              <h3>{ui('points', l)}</h3>
              <ol className="tp-list">{s.points.map((p, i) => <PointView key={i} p={p} l={l} n={i + 1} />)}</ol>
            </div>
            {s.commitment && <div className="tp-block"><h3>{ui('commitment', l)}</h3><CommitView c={s.commitment} l={l} /></div>}
            <div className="tp-block"><h3>{ui('closing', l)}</h3><p className="tp-text tp-lead" lang={l}>{tx(s.closing.text, l)}</p></div>
          </>
        )}
        {a && (
          <>
            <p className="tp-text tp-lead" lang={l}>{tx(a.hook, l)}</p>
            <ol className="tp-list">{a.points.map((p, i) => <PointView key={i} p={p} l={l} n={i + 1} />)}</ol>
            {a.commitment && <div className="tp-block"><h3>{ui('commitment', l)}</h3><CommitView c={a.commitment} l={l} /></div>}
          </>
        )}
      </section>

      <section className="card tp-section" id="governance">
        <h2>{ui('gov', l)}</h2>
        <p className="muted small">{tx(seat.governance.note, l)}</p>
        <div className="grid2 eq">
          <GovList items={seat.governance.government} l={l} title={ui('govSit', l)} icon="🏛" />
          <GovList items={seat.governance.opposition} l={l} title={ui('govOpp', l)} icon="📣" />
        </div>
        {seat.governance.acknowledge.length > 0 && (
          <>
            <h3>✅ {ui('ack', l)}</h3>
            <ul className="tp-list">{seat.governance.acknowledge.map((g, i) => <li key={i} className="tp-point"><p className="tp-text" lang={l}>{tx(g.text, l)}</p><SourceLinks sources={g.sources} /></li>)}</ul>
          </>
        )}
      </section>

      <section className="card tp-section">
        <h2>{ui('dodont', l)}</h2>
        <div className="grid2 eq">
          <ul className="tp-do">{seat.dos.map((d, i) => <li key={i} lang={l}>{tx(d, l)}</li>)}</ul>
          <ul className="tp-dont">{seat.donts.map((d, i) => <li key={i} lang={l}>{tx(d, l)}</li>)}</ul>
        </div>
      </section>

      <BoothCards seat={seat} l={l} />
    </div>
  )
}

function StateTalkingPoints() {
  const q = useAsync(loadTPState, [])
  const d = q.data
  const [lang, setLang] = useLang(d?.languages ?? ['en'])
  const l = lang
  const sc = d?.scorecard
  const total = useMemo(() => (sc ? Object.values(sc.counts as Record<string, number>).reduce((a, b) => a + b, 0) : 0), [sc])
  if (q.data === undefined && !q.error) return <div className="loading">Loading talking points…</div>
  if (!d) return <Empty title="Talking Points">Not generated yet. Run <code>python3 pipeline/build_talking_points.py</code>.</Empty>
  const COLORS: Record<string, string> = { delivered: leaf, partial: gold, in_progress: sky, stalled: coral, not_started: '#d98a7a', unverified: dim }
  const stateText = () => [`Telangana — statewide themes`, `Generated from data as of ${fmtDateTime(d.data_as_of.issues)}`, '',
    ...d.themes.flatMap((t: any, i: number) => [`${i + 1}. ${tx(t.text, l)}`, ...t.points.map((p: Point) => `   - ${tx(p.text, l)}`), ...t.headlines.map((h: Head) => `   · ${h.title} ${h.url}`)])].join('\n')
  return (
    <div className="tp">
      <section className="card tp-bar">
        <div className="row between">
          <div><h2 style={{ marginBottom: '.2rem' }}>Talking Points — Telangana</h2><AsOf d={d.data_as_of} /></div>
          <div className="row noprint">
            <LangToggle langs={d.languages} lang={l} setLang={setLang} />
            <CopyBtn text={stateText} />
            <button className="chip btn" onClick={() => window.print()}>🖨 Print</button>
          </div>
        </div>
        <p className="muted small" lang={l}>{tx(d.intro, l)}</p>
      </section>
      <section className="card tp-section">
        <h2>3 statewide themes</h2>
        <div className="tp-themes">
          {d.themes.map((t: any, i: number) => (
            <div key={t.issue} className="tp-theme">
              <div className="row"><span className="tp-num">{i + 1}</span><b lang={l}>{tx(t.label, l)}</b></div>
              <p className="tp-text" lang={l}>{tx(t.text, l)}</p>
              <Heads items={t.headlines} />
              {t.note && <p className="small muted" lang={l}>{tx(t.note, l)}</p>}
              <ul className="tp-list">{t.points.map((p: Point, j: number) => <PointView key={j} p={p} l={l} />)}</ul>
            </div>
          ))}
        </div>
      </section>
      <div className="grid2">
        <section className="card tp-section">
          <h2>Promise scorecard — {sc.party} 2023 manifesto (ruling party)</h2>
          <div className="tp-score">{Object.entries(sc.counts as Record<string, number>).map(([k, v]) => <div key={k} style={{ flex: v, background: COLORS[k] ?? dim }} title={`${k}: ${v}`} />)}</div>
          <div className="row" style={{ margin: '.5rem 0' }}>{Object.entries(sc.counts as Record<string, number>).map(([k, v]) => <span key={k} className="row" style={{ gap: '.3rem' }}><Status s={k} l={l} /><b>{v}</b></span>)}<span className="muted small">of {total} tracked</span></div>
          <table className="mini"><tbody>
            {sc.items.map((it: any) => <tr key={it.ref}><td lang={l}>{tx(it.label, l)}</td><td><Status s={it.status} l={l} /></td><td><SourceLinks sources={it.sources} label="" /></td></tr>)}
          </tbody></table>
          <p className="muted small">Delivery is tracked for the ruling party only; BRS ({sc.others_tracked.BRS}) and BJP ({sc.others_tracked.BJP}) promises are listed in Promises vs Delivery.</p>
        </section>
        <aside className="col">
          <section className="card tp-section">
            <h2>Seat talking points</h2>
            <table className="mini"><thead><tr><th>#</th><th>Seat</th><th>Top issue this week</th><th>Lang</th></tr></thead><tbody>
              {d.seats.map((s: any) => <tr key={s.ac_no}><td>{s.ac_no}</td><td><Link to={`/ac/${s.ac_no}/t/talking`} lang={l}>{tx(s.name, l)}</Link></td><td>{s.top_issue?.replace('_', ' & ')} {s.issue_scope === 'state' && <span className="muted small">(statewide)</span>} <span className="muted small">{s.top_issue_n}</span></td><td className="small">{s.languages.map((x: Lang) => LANG_LABEL[x]).join(' · ')}</td></tr>)}
            </tbody></table>
          </section>
          {d.musi?.position && <section className="card tp-section"><h2>Musi — our position</h2><p className="tp-text tp-lead" lang={l}>{tx(d.musi.position, l)}</p><p className="muted small">{d.musi.position_note}. Seats along the river: {d.musi.affected_seats.join(', ')}.</p></section>}
        </aside>
      </div>
      <section className="card tp-section">
        <h2>Big Government Ventures — one gap, one proposal per sector</h2>
        <div className="sector-grid">
          {d.ventures.map((v: any) => (
            <div key={v.id} className="sector">
              <b lang={l}>{tx(v.title, l)}</b>
              {v.gap_en && <p className="small">Gap: {v.gap_en}</p>}
              {v.gap_source && <SourceLinks sources={[v.gap_source]} />}
              {v.proposal_en && <><span className="proposal-badge">Proposal</span> <span className="chip">{v.horizon}</span> <span className="cost review">{v.cost}</span><p className="small">{v.proposal_en}</p></>}
            </div>
          ))}
        </div>
        <p className="muted small">Gap and proposal text is in English as researched; see the Ventures tab for full detail.</p>
      </section>
    </div>
  )
}
