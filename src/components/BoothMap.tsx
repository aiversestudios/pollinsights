import { useEffect, useMemo, useRef, useState } from 'react'
import * as maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import type { Booth, Geo } from '../types'
import { NO_DATA, RAMP } from '../metrics'
import { fmt, getOptionalJSON, pct } from '../data'
import { bg, gold, ink, line, mapFill, muted } from '../theme'

const STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json'
const FALLBACK: maplibregl.StyleSpecification = {
  version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': bg } }],
}

export interface BoothPoint { part_no: number; lon: number; lat: number; precision: 'building' | 'locality' | 'area' | 'seat'; matched: string; osm: string }
export interface BoothPoints { ac_no: number; count: number; precision: Record<string, number>; source: string; points: BoothPoint[] }
export const loadBoothPoints = (ac: number) => getOptionalJSON<BoothPoints>(`data/booth_points/${ac}.json`)

type MetricKey = 'youth_share' | 'first_time_share' | 'female_share' | 'senior_share' | 'voters' | 'avg_household_size'
const BOOTH_METRICS: { key: MetricKey; label: string; share: boolean }[] = [
  { key: 'youth_share', label: 'Youth 18–35 share', share: true },
  { key: 'first_time_share', label: 'First-time 18–22 share', share: true },
  { key: 'female_share', label: 'Women share', share: true },
  { key: 'senior_share', label: 'Seniors 60+ share', share: true },
  { key: 'voters', label: 'Voters (printed)', share: false },
  { key: 'avg_household_size', label: 'Avg voters per house no.', share: false },
]
const PREC_LABEL: Record<string, string> = {
  building: 'station building found', locality: 'colony / village found', area: 'wider area only', seat: 'not found — placed near seat centre',
}

function value(b: Booth, k: MetricKey): number | undefined {
  if (k === 'voters') return b.printed?.total || b.ocr?.voters
  const v = (b as any)[k]
  return typeof v === 'number' ? v : undefined
}

function bbox(geo: Geo): [number, number, number, number] {
  let a = 180, b = 90, c = -180, d = -90
  const walk = (x: any) => {
    if (typeof x[0] === 'number') { a = Math.min(a, x[0]); b = Math.min(b, x[1]); c = Math.max(c, x[0]); d = Math.max(d, x[1]) }
    else x.forEach(walk)
  }
  geo.features.forEach(f => walk((f.geometry as any).coordinates))
  return [a, b, c, d]
}

/** Seat outline + one dot per booth, coloured by a booth aggregate. Click a dot to open the booth card. */
export default function BoothMap({ geo, booths, points, onSelect, height = 520 }: { geo: Geo; booths: Booth[]; points: BoothPoints; onSelect: (part: number) => void; height?: number }) {
  const el = useRef<HTMLDivElement>(null)
  const map = useRef<maplibregl.Map | null>(null)
  const [metric, setMetric] = useState<MetricKey>('youth_share')
  const [hideSeat, setHideSeat] = useState(true)
  const cb = useRef(onSelect); cb.current = onSelect
  const m = BOOTH_METRICS.find(x => x.key === metric)!
  const byPart = useMemo(() => new Map(booths.map(b => [b.part_no, b])), [booths])
  const { data, min, max } = useMemo(() => {
    const vals = points.points.map(p => { const b = byPart.get(p.part_no); return b ? value(b, metric) : undefined }).filter((v): v is number => v != null)
    const sorted = [...vals].sort((a, b) => a - b)
    // 5th–95th percentile so one outlier booth does not flatten the colours
    const lo = sorted.length ? sorted[Math.floor(sorted.length * 0.05)] : 0
    const hi = sorted.length ? sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))] : 1
    const feats = points.points.filter(p => !(hideSeat && p.precision === 'seat')).map(p => {
      const b = byPart.get(p.part_no)
      const v = b ? value(b, metric) : undefined
      const t = v == null ? -1 : hi === lo ? 0.5 : Math.max(0, Math.min(0.999, (v - lo) / (hi - lo)))
      return {
        type: 'Feature' as const, geometry: { type: 'Point' as const, coordinates: [p.lon, p.lat] },
        properties: { part: p.part_no, t, v: v ?? null, prec: p.precision, station: b?.polling_station_name ?? '', voters: b?.printed?.total ?? null },
      }
    })
    return { data: { type: 'FeatureCollection' as const, features: feats }, min: lo, max: hi }
  }, [points, byPart, metric, hideSeat])

  useEffect(() => {
    if (!el.current) return
    const mp = new maplibregl.Map({ container: el.current, style: STYLE, bounds: bbox(geo), fitBoundsOptions: { padding: 30 }, attributionControl: { compact: true }, preserveDrawingBuffer: true } as any)
    map.current = mp
    let fellBack = false
    mp.on('error', e => { if (!fellBack && !mp.isStyleLoaded() && String((e as any).error?.message || '').match(/style|fetch|Failed/i)) { fellBack = true; mp.setStyle(FALLBACK) } })
    mp.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, className: 'tip' })
    const setup = () => {
      if (mp.getSource('seat')) return
      mp.addSource('seat', { type: 'geojson', data: geo as any })
      mp.addLayer({ id: 'seat-fill', type: 'fill', source: 'seat', paint: { 'fill-color': mapFill, 'fill-opacity': 0.25 } })
      mp.addLayer({ id: 'seat-line', type: 'line', source: 'seat', paint: { 'line-color': gold, 'line-width': 2 } })
      mp.addSource('booths', { type: 'geojson', data: data as any })
      const steps: any[] = ['step', ['get', 't'], NO_DATA, 0, RAMP[0]]
      RAMP.slice(1).forEach((c, i) => steps.push((i + 1) / RAMP.length, c))
      mp.addLayer({
        id: 'dots', type: 'circle', source: 'booths', paint: {
          'circle-color': steps as any,
          'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 3, 13, 5, 16, 9],
          'circle-stroke-color': ['match', ['get', 'prec'], 'building', ink, 'locality', muted, line],
          'circle-stroke-width': ['match', ['get', 'prec'], 'building', 1.2, 0.6],
          'circle-opacity': ['match', ['get', 'prec'], 'area', 0.7, 'seat', 0.45, 0.95],
        },
      })
    }
    mp.on('style.load', setup)
    mp.on('load', setup)
    mp.on('mousemove', 'dots', e => {
      const f = e.features?.[0]; if (!f) return
      mp.getCanvas().style.cursor = 'pointer'
      const p = f.properties as any
      const mm = BOOTH_METRICS.find(x => x.key === (mp as any)._metric) ?? BOOTH_METRICS[0]
      const v = p.v === null || p.v === 'null' ? '—' : mm.share ? pct(Number(p.v)) : fmt(Number(p.v))
      popup.setLngLat(e.lngLat).setHTML(`<b>Booth ${p.part}</b><br/>${p.station}<br/>${mm.label}: ${v}<br/><span class="muted">Position: ${PREC_LABEL[p.prec]}</span>`).addTo(mp)
    })
    mp.on('mouseleave', 'dots', () => { mp.getCanvas().style.cursor = ''; popup.remove() })
    mp.on('click', 'dots', e => { const f = e.features?.[0]; if (f) { popup.remove(); cb.current(Number((f.properties as any).part)) } })
    return () => { popup.remove(); mp.remove(); map.current = null }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [geo])

  useEffect(() => {
    const mp = map.current
    if (!mp) return
    ;(mp as any)._metric = metric
    const src = mp.getSource('booths') as maplibregl.GeoJSONSource | undefined
    src?.setData(data as any)
  })

  const P = points.precision
  const fmtV = (n: number) => (m.share ? pct(n) : fmt(Math.round(n * 100) / 100))
  return (
    <>
      <div className="row between wrap" style={{ gap: '.5rem', marginBottom: '.5rem' }}>
        <div className="chips" style={{ margin: 0 }}>
          {BOOTH_METRICS.map(x => <button key={x.key} className={`chip btn ${metric === x.key ? 'on' : ''}`} onClick={() => setMetric(x.key)}>{x.label}</button>)}
        </div>
        <label className="small muted"><input type="checkbox" checked={hideSeat} onChange={e => setHideSeat(e.target.checked)} /> hide booths without a location ({fmt(P.seat)})</label>
      </div>
      <div ref={el} className="map" style={{ height }} />
      <div className="legend">
        <span>{fmtV(min)}</span><span className="ramp">{RAMP.map(c => <i key={c} style={{ background: c }} />)}</span><span>{fmtV(max)}</span>
        <span className="muted small">colour range = 5th–95th percentile of booths</span>
      </div>
      <p className="muted small">
        Position precision: <b>{fmt(P.building)}</b> station building · <b>{fmt(P.locality)}</b> colony/village · <b>{fmt(P.area)}</b> wider area · <b>{fmt(P.seat)}</b> not found (of {fmt(points.count)} booths).
        White ring = building-level. Booths sharing a place are spread on a small spiral so each can be clicked. Positions are approximate. {points.source}
      </p>
    </>
  )
}
