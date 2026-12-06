import { NavLink } from 'react-router-dom'
export default function ScopeTabs({ base }: { base: string }) {
  const b = base === '/' ? '' : base
  const isState = base === '/'
  const cls = ({ isActive }: { isActive: boolean }) => (isActive ? 'on' : '')
  return (
    <div className="tabs" role="tablist">
      <NavLink end to={base} className={cls}>Map &amp; Voters</NavLink>
      {isState && <NavLink to="/issues" className={cls}>Issues &amp; Trends</NavLink>}
      {isState && <NavLink to="/promises" className={cls}>Promises vs Delivery</NavLink>}
      {isState && <NavLink to="/roadmap" className={cls}>Roadmap (If Given Power)</NavLink>}
      <NavLink to={`${b}/jobs`} className={cls}>Jobs (Booth to State)</NavLink>
      <NavLink to={`${b}/ventures`} className={cls}>Big Government Ventures</NavLink>
      {isState && <span className="tabs-note muted small">Talking Points: phase 3</span>}
    </div>
  )
}
