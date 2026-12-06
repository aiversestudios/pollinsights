import { NO_DATA, RAMP } from '../metrics'
export default function Legend({ min, max, format }: { min: number; max: number; format: (n: number) => string }) {
  return (
    <div className="legend">
      <span>{format(min)}</span>
      <span className="ramp">{RAMP.map(c => <i key={c} style={{ background: c }} />)}</span>
      <span>{format(max)}</span>
      <span className="nodata"><i style={{ background: NO_DATA }} /> voter data not yet added</span>
    </div>
  )
}
