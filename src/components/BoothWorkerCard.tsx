import { Link } from 'react-router-dom'
import { useAsync } from '../useAsync'
import { BoothBullets, LangToggle, loadTPSeat, useLang } from '../panels/TalkingPointsPanel'
import { fmtDateTime } from '../data'

/** Talking-point worker card for one booth (aggregates only), from public/data/talking_points/<ac>.json */
export default function BoothWorkerCard({ ac, part }: { ac: number; part: number }) {
  const q = useAsync(() => loadTPSeat(ac), [ac])
  const seat = q.data
  const [l, setL] = useLang(seat?.languages ?? ['en'])
  if (q.data === undefined && !q.error) return null
  const row = seat?.booth_cards.booths.find(b => b.p === part)
  return (
    <section className="tp-wc">
      <div className="row between">
        <h3 style={{ margin: 0 }}>Worker talking-point card</h3>
        {seat && <LangToggle langs={seat.languages} lang={l} setLang={setL} />}
      </div>
      {!seat || !row ? <p className="muted small">Not generated yet.</p> : (
        <>
          <div className="chips">{row.tags.map(t => <span key={t} className="chip">{t.replace('_', '-')}</span>)}</div>
          <BoothBullets seat={seat} row={row} l={l} />
          <p className="muted small">Chosen by this booth’s shares vs the seat average. Generated from data as of {fmtDateTime(seat.data_as_of.issues)}. <Link to={`/ac/${ac}/t/talking`}>Full seat talking points →</Link></p>
        </>
      )}
    </section>
  )
}
