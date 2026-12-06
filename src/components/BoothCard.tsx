import type { Booth } from '../types'
import { fmt, pct } from '../data'
import Stat from './Stat'
import { AgeChart } from './Charts'
import BoothWorkerCard from './BoothWorkerCard'

export default function BoothCard({ ac, b, onClose }: { ac: number; b: Booth; onClose: () => void }) {
  const o = b.ocr
  return (
    <div className="drawer-bg" onClick={onClose}>
      <aside className="drawer" onClick={e => e.stopPropagation()}>
        <button className="close" onClick={onClose} aria-label="Close">×</button>
        <h2>Booth {b.part_no}</h2>
        <p className="station">{b.polling_station_name}</p>
        <p className="muted">{b.polling_station_address}</p>
        <p className="muted small">{[b.town, b.post_office && `PO ${b.post_office}`, b.police_station && `PS ${b.police_station}`, b.pincode].filter(Boolean).join(' · ')}{b.polling_station_type ? ` · ${b.polling_station_type}` : ''}</p>
        <div className="stats">
          <Stat label="Voters (OCR)" value={fmt(o.voters)} sub={`Printed on cover: ${fmt(b.printed.total)}`} />
          <Stat label="Men / Women / Third" value={`${fmt(o.male)} / ${fmt(o.female)} / ${fmt(o.third)}`} sub={`Women ${pct(b.female_share)}`} />
          <Stat label="First-time 18–22" value={fmt(o.age['18-22'])} sub={pct(b.first_time_share)} />
          <Stat label="Youth 18–35" value={fmt(o.youth_18_35)} sub={pct(b.youth_share)} />
          <Stat label="Seniors 60+" value={fmt(o.age['60+'])} sub={pct(b.senior_share)} />
          <Stat label="Working age 18–59" value={fmt(o.working_age_18_59)} sub={`Women 18–59: ${fmt(o.women_18_59)}`} />
          <Stat label="House numbers" value={fmt(b.households)} sub={`Avg ${b.avg_household_size ?? '—'} voters each`} />
          <Stat label="Printed − OCR" value={b.printed_minus_ocr == null ? '—' : String(b.printed_minus_ocr)} sub={`${fmt(o.needs_review)} entries flagged for OCR review`} />
        </div>
        <h3>Age profile</h3>
        <AgeChart c={o} />
        <p className="muted small">Printed cover split: men {fmt(b.printed.male)}, women {fmt(b.printed.female)}, third {fmt(b.printed.third)}.</p>
        <BoothWorkerCard ac={ac} part={b.part_no} />
      </aside>
    </div>
  )
}
