import type { ReactNode } from 'react'
// Minimal, safe markdown: paragraphs, "- " bullets, **bold**, [text](url). No HTML is injected.
function inline(s: string, key = 0): ReactNode[] {
  const out: ReactNode[] = []
  const re = /\*\*([^*]+)\*\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g
  let last = 0, m: RegExpExecArray | null, i = key
  while ((m = re.exec(s))) {
    if (m.index > last) out.push(s.slice(last, m.index))
    if (m[1]) out.push(<b key={i++}>{m[1]}</b>)
    else out.push(<a key={i++} href={m[3]} target="_blank" rel="noreferrer">{m[2]}</a>)
    last = re.lastIndex
  }
  if (last < s.length) out.push(s.slice(last))
  return out
}
export default function Md({ text, className }: { text: string; className?: string }) {
  const blocks = String(text).split(/\n\s*\n/)
  return (
    <div className={className ?? 'md'}>
      {blocks.map((b, i) => {
        const lines = b.split('\n').filter(l => l.trim())
        if (lines.length && lines.every(l => /^\s*[-*•]\s+/.test(l))) return <ul key={i}>{lines.map((l, j) => <li key={j}>{inline(l.replace(/^\s*[-*•]\s+/, ''))}</li>)}</ul>
        return <p key={i}>{inline(lines.join(' '))}</p>
      })}
    </div>
  )
}
