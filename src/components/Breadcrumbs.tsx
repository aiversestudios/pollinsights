import { Link } from 'react-router-dom'
export interface Crumb { label: string; to?: string }
export default function Breadcrumbs({ items }: { items: Crumb[] }) {
  return (
    <nav className="crumbs" aria-label="breadcrumb">
      {items.map((c, i) => (
        <span key={i}>
          {i > 0 && <span className="sep">›</span>}
          {c.to ? <Link to={c.to}>{c.label}</Link> : <span className="here">{c.label}</span>}
        </span>
      ))}
    </nav>
  )
}
