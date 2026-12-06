import type { Src } from './promises'
export interface Sector {
  id: string; title: string; subtitle: string; icon: string; subtopics: string[]
  current_situation: string | null; existing_schemes: any[]; gaps: any[]; proposed_solutions: any[]
  sources: Src[]; affected_districts: string[]; affected_seats: number[]; case_studies?: string[]
}
export interface CaseStudy {
  id: string; pinned: boolean; title: string; related_sectors: string[]
  problem: string | null; current_government_approach: string | null
  our_position: string | null; our_position_source?: string
  proposed_solutions: any[]; affected_constituencies: number[]; sources: Src[]
}
export interface Ventures { status: string; note: string; updated_at?: string; generated_at?: string; sectors: Sector[]; case_studies?: CaseStudy[] }
export const FIELDS: [string, string][] = [
  ['current_situation', 'Current situation'], ['existing_schemes', 'Existing schemes'], ['gaps', 'Gaps'],
  ['proposed_solutions', 'Proposed solutions'], ['sources', 'Sources'], ['affected_districts', 'Affected districts / seats'],
]
export const isFilled = (s: Sector) => !!(s.current_situation || s.existing_schemes?.length || s.gaps?.length || s.proposed_solutions?.length || s.sources?.length)
export const plain = (md: string) => md.replace(/\*\*/g, '').replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/^\s*[-*•]\s+/gm, '').slice(0, 260) + (md.length > 260 ? '…' : '')
/** a source field can be a URL string, an object, an index into the parent's sources, or an array of those */
export function resolveSource(x: any, pool: Src[] = []): Src[] {
  if (x == null || x === '') return []
  if (Array.isArray(x)) return x.flatMap(y => resolveSource(y, pool))
  if (typeof x === 'number') return pool[x] ? [pool[x]] : []
  if (typeof x === 'string') {
    if (/^https?:/.test(x)) return [{ url: x }]
    const byId = pool.find((p: any) => p.id === x)
    return [byId ?? { title: x }]
  }
  return [x]
}
