import { useEffect, useRef } from 'react'
import * as maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'

// Bundlers rewrite import.meta.url, so point MapLibre at the emitted worker file explicitly.
maplibregl.setWorkerUrl(new URL(workerUrl, window.location.href).href)
import type { Geo } from '../types'
import { NO_DATA, RAMP } from '../metrics'
import { bg, gold, ink, mapLine } from '../theme'

const STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-nolabels-gl-style/style.json'
const FALLBACK: maplibregl.StyleSpecification = {
  version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': bg } }],
}

interface Props {
  geo: Geo
  values: Record<string, number | undefined>   // feature id -> metric value (undefined = no data)
  idProp: string
  labelProp: string
  onSelect?: (id: string) => void
  tooltip?: (props: Record<string, any>) => string
  highlight?: string
  height?: number | string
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

export default function MapView({ geo, values, idProp, labelProp, onSelect, tooltip, highlight, height = 520 }: Props) {
  const el = useRef<HTMLDivElement>(null)
  const map = useRef<maplibregl.Map | null>(null)
  const cb = useRef({ onSelect, tooltip }); cb.current = { onSelect, tooltip }

  const vals = Object.values(values).filter((v): v is number => v != null)
  const min = vals.length ? Math.min(...vals) : 0
  const max = vals.length ? Math.max(...vals) : 1
  const data: Geo = {
    ...geo,
    features: geo.features.map(f => {
      const id = String(f.properties[idProp]); const v = values[id]
      const t = v == null ? -1 : max === min ? 0.5 : (v - min) / (max - min)
      return { ...f, properties: { ...f.properties, _id: id, _t: t, _hl: id === highlight ? 1 : 0 } }
    }),
  }

  useEffect(() => {
    if (!el.current) return
    const m = new maplibregl.Map({ container: el.current, style: STYLE, bounds: bbox(geo), fitBoundsOptions: { padding: 30 }, attributionControl: { compact: true }, preserveDrawingBuffer: true } as any)
    map.current = m
    let fellBack = false
    m.on('error', e => {
      if (!fellBack && !m.isStyleLoaded() && String((e as any).error?.message || '').match(/style|fetch|Failed/i)) { fellBack = true; m.setStyle(FALLBACK) }
    })
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, className: 'tip' })
    const setup = () => {
      if (m.getSource('areas')) return
      m.addSource('areas', { type: 'geojson', data: data as any })
      const steps: any[] = ['step', ['get', '_t'], NO_DATA, 0, RAMP[0]]
      RAMP.slice(1).forEach((c, i) => steps.push((i + 1) / RAMP.length, c))
      m.addLayer({ id: 'fill', type: 'fill', source: 'areas', paint: { 'fill-color': steps as any, 'fill-opacity': ['case', ['<', ['get', '_t'], 0], 0.55, 0.85] } })
      m.addLayer({ id: 'line', type: 'line', source: 'areas', paint: { 'line-color': ['case', ['==', ['get', '_hl'], 1], gold, mapLine], 'line-width': ['case', ['==', ['get', '_hl'], 1], 2.5, 0.7] } })
      m.addLayer({ id: 'hover', type: 'line', source: 'areas', paint: { 'line-color': '#ffffff', 'line-width': 2 }, filter: ['==', ['get', '_id'], ''] })
      m.addLayer({ id: 'label', type: 'symbol', source: 'areas', layout: { 'text-field': ['get', labelProp], 'text-size': 10, 'text-font': ['Montserrat Regular'] }, paint: { 'text-color': ink, 'text-halo-color': bg, 'text-halo-width': 1 } })
    }
    m.on('style.load', setup)
    m.on('load', setup)
    m.on('mousemove', 'fill', e => {
      const f = e.features?.[0]; if (!f) return
      m.getCanvas().style.cursor = 'pointer'
      m.setFilter('hover', ['==', ['get', '_id'], f.properties._id])
      if (cb.current.tooltip) popup.setLngLat(e.lngLat).setHTML(cb.current.tooltip(f.properties)).addTo(m)
    })
    m.on('mouseleave', 'fill', () => { m.getCanvas().style.cursor = ''; m.setFilter('hover', ['==', ['get', '_id'], '']); popup.remove() })
    m.on('click', 'fill', e => { const f = e.features?.[0]; if (f) { popup.remove(); cb.current.onSelect?.(f.properties._id) } })
    return () => { popup.remove(); m.remove(); map.current = null }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [geo])

  useEffect(() => {
    const src = map.current?.getSource('areas') as maplibregl.GeoJSONSource | undefined
    src?.setData(data as any)
  })

  return <div ref={el} className="map" style={{ height }} />
}
