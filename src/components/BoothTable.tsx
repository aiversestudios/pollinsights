import { useMemo, useState } from 'react'
import type { Booth } from '../types'
import { fmt, pct } from '../data'

type Col = { key: string; label: string; get: (b: Booth) => number | string | null; f?: (v: any) => string; num?: boolean }
const COLS: Col[] = [
  { key: 'part_no', label: 'Booth', get: b => b.part_no, num: true },
  { key: 'station', label: 'Polling station', get: b => b.polling_station_name ?? '' },
  { key: 'voters', label: 'Voters', get: b => b.ocr.voters, f: fmt, num: true },
  { key: 'female_share', label: 'Women', get: b => b.female_share, f: v => pct(v), num: true },
  { key: 'first_time_share', label: '18–22', get: b => b.first_time_share, f: v => pct(v), num: true },
  { key: 'youth_share', label: '18–35', get: b => b.youth_share, f: v => pct(v), num: true },
  { key: 'senior_share', label: '60+', get: b => b.senior_share, f: v => pct(v), num: true },
  { key: 'households', label: 'House nos.', get: b => b.households, f: fmt, num: true },
  { key: 'diff', label: 'Printed − OCR', get: b => b.printed_minus_ocr, f: v => (v == null ? '—' : String(v)), num: true },
]

export default function BoothTable({ booths, onOpen }: { booths: Booth[]; onOpen: (part: number) => void }) {
  const [q, setQ] = useState('')
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 }>({ key: 'part_no', dir: 1 })
  const [minV, setMinV] = useState('')
  const rows = useMemo(() => {
    const ql = q.trim().toLowerCase()
    const col = COLS.find(c => c.key === sort.key)!
    return booths
      .filter(b => !ql || String(b.part_no) === ql || [b.polling_station_name, b.polling_station_address, b.town].some(s => s?.toLowerCase().includes(ql)))
      .filter(b => !minV || b.ocr.voters >= Number(minV))
      .sort((a, b) => {
        const x = col.get(a), y = col.get(b)
        if (x == null) return 1; if (y == null) return -1
        return (x < y ? -1 : x > y ? 1 : 0) * sort.dir
      })
  }, [booths, q, sort, minV])
  return (
    <>
      <div className="row filters">
        <input placeholder="Filter by booth no., station, address or town…" value={q} onChange={e => setQ(e.target.value)} />
        <input type="number" placeholder="Min voters" value={minV} onChange={e => setMinV(e.target.value)} style={{ width: 120 }} />
        <span className="muted small">{rows.length} of {booths.length} booths</span>
      </div>
      <div className="tablewrap">
        <table className="booths">
          <thead>
            <tr>{COLS.map(c => (
              <th key={c.key} className={c.num ? 'num' : ''} onClick={() => setSort(s => ({ key: c.key, dir: s.key === c.key ? (s.dir === 1 ? -1 : 1) : (c.num ? -1 : 1) }))}>
                {c.label}{sort.key === c.key ? (sort.dir === 1 ? ' ▲' : ' ▼') : ''}
              </th>
            ))}</tr>
          </thead>
          <tbody>
            {rows.map(b => (
              <tr key={b.part_no} onClick={() => onOpen(b.part_no)}>
                {COLS.map(c => { const v = c.get(b); return <td key={c.key} className={c.num ? 'num' : ''}>{c.f ? c.f(v) : v}</td> })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
