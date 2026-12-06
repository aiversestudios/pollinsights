// Tolerant reader for public/data/promises.json (written by the research track; schema in docs/research-schema.md).
// Anything missing is shown as missing — nothing is filled in here.
export interface Src { title?: string; url?: string; date?: string | null; publisher?: string; accessed?: string }
export interface Promise_ {
  id: string; party: string; text: string; detail?: string; category: string; scope: string; seats: number[]; districts: string[]
  status: string; statusNote?: string; sources: Src[]; deliverySources: Src[]; election?: string; manifesto?: string
  horizon?: string; targetDays?: number; cost?: string; costCrore?: number; costSource?: Src[]; lastChecked?: string
  group?: string; owner?: string; acBasis?: string; deliveryNote?: string; kind: 'manifesto' | 'local'
  roadmapLabel?: string; rationale?: string; costBasis?: string; hasRoadmap: boolean
}
export interface PromisesFile { meta: Record<string, any>; promises: Promise_[]; parties: string[]; categories: string[]; statuses: string[]; raw: any }

export const STATUS_ORDER = ['delivered', 'partially_delivered', 'in_progress', 'stalled', 'not_started', 'unverified', 'not_tracked', 'unknown']
export const STATUS_LABEL: Record<string, string> = {
  delivered: 'Delivered', partially_delivered: 'Partly delivered', partial: 'Partly delivered', in_progress: 'In progress',
  stalled: 'Stalled', not_started: 'Not started', unknown: 'Not yet assessed', unverified: 'Unverified', not_tracked: 'Not tracked (opposition)', dropped: 'Dropped', withdrawn: 'Withdrawn',
}
const STATUS_ALIASES: Record<string, string> = {
  'partially delivered': 'partially_delivered', partial: 'partially_delivered', partially: 'partially_delivered', 'partly delivered': 'partially_delivered',
  'in progress': 'in_progress', ongoing: 'in_progress', 'in-progress': 'in_progress', 'not started': 'not_started', 'not-started': 'not_started',
  pending: 'not_started', done: 'delivered', completed: 'delivered', fulfilled: 'delivered', 'not assessed': 'unknown',
}
export function normStatus(s: any): string {
  if (!s) return 'unknown'
  const t = String(s).trim().toLowerCase()
  return STATUS_ALIASES[t] ?? t.replace(/[\s-]+/g, '_')
}
const arr = (v: any): any[] => (Array.isArray(v) ? v : v == null || v === '' ? [] : [v])
const srcs = (v: any): Src[] => arr(v).map(x => (typeof x === 'string' ? (/^https?:/.test(x) ? { url: x } : { title: x }) : x)).filter(Boolean)
const num = (v: any): number | undefined => (typeof v === 'number' && isFinite(v) ? v : undefined)

export function normalizePromises(raw: any): PromisesFile | null {
  if (!raw) return null
  const list: any[] = Array.isArray(raw) ? raw : [...(raw.promises ?? raw.items ?? []).map((x: any) => ({ ...x, __kind: 'manifesto' })), ...(raw.local_items ?? []).map((x: any) => ({ ...x, __kind: 'local' }))]
  const promises: Promise_[] = list.map((p, i) => {
    const rm = p.roadmap ?? p.if_given_power ?? p.plan ?? {}
    const seats = arr(p.ac_nos ?? p.constituencies ?? p.affected_seats ?? p.seats ?? p.ac_no).map(Number).filter(n => !isNaN(n))
    const costObj = rm.cost && typeof rm.cost === 'object' ? rm.cost : null
    const costText = costObj ? costObj.text : rm.cost ?? p.cost ?? p.cost_estimate ?? p.estimated_cost
    const costCr = num(costObj?.inr_crore ?? rm.cost_crore ?? rm.cost_inr_crore ?? p.cost_crore ?? p.cost_inr_crore ?? p.estimated_cost_crore)
    const del = p.delivery ?? {}
    const local = p.__kind === 'local'
    const status = p.delivery ? normStatus(del.status) : p.status || p.delivery_status ? normStatus(p.status ?? p.delivery_status) : (!local && p.party && p.party !== 'INC' ? 'not_tracked' : 'unknown')
    return {
      id: String(p.id ?? i), party: local ? 'Local project' : String(p.party ?? p.party_name ?? 'Unknown'), text: String(p.text ?? p.title ?? p.promise ?? p.summary ?? ''),
      detail: p.detail ?? p.description ?? p.details, category: String(p.category ?? p.sector ?? 'other').toLowerCase(),
      scope: String(p.scope ?? (seats.length ? 'constituency' : 'state')).toLowerCase(), seats, districts: arr(p.districts ?? p.affected_districts).map(String),
      status, statusNote: del.evidence_summary ?? p.status_note ?? p.evidence ?? p.delivery_note ?? del.note,
      sources: srcs(p.sources ?? p.promise_sources ?? p.source), deliverySources: srcs(del.evidence_sources ?? del.sources ?? p.delivery_sources ?? p.evidence_sources),
      election: p.election ?? p.year, manifesto: p.manifesto ?? p.document,
      horizon: rm.horizon ?? p.horizon, targetDays: num(rm.horizon_days ?? rm.target_days ?? rm.target_day ?? p.target_days),
      cost: costText != null ? String(costText) : undefined, costCrore: costCr, costSource: srcs(costObj?.source ?? rm.cost_source ?? rm.cost_sources ?? p.cost_source),
      lastChecked: del.last_checked ?? p.last_checked ?? p.as_of ?? p.updated,
      group: p.group, owner: p.owner, acBasis: p.ac_basis, deliveryNote: p.delivery ? del.note : undefined, kind: (local ? 'local' : 'manifesto') as 'local' | 'manifesto',
      roadmapLabel: rm.label, rationale: rm.rationale, costBasis: costObj?.basis ?? undefined, hasRoadmap: !!p.roadmap,
    }
  }).filter(p => p.text)
  const uniq = (xs: string[]) => [...new Set(xs)].sort()
  const meta = Array.isArray(raw) ? {} : Object.fromEntries(Object.entries(raw).filter(([k]) => !['promises', 'items', 'local_items'].includes(k)))
  return { meta, promises, raw, parties: uniq(promises.map(p => p.party)), categories: uniq(promises.map(p => p.category)),
    statuses: STATUS_ORDER.filter(s => promises.some(p => p.status === s)).concat(uniq(promises.map(p => p.status)).filter(s => !STATUS_ORDER.includes(s))) }
}

export const isPending = (s: string) => !['delivered', 'dropped', 'withdrawn'].includes(s)
export const isUnpriced = (cost?: string, crore?: number) => crore == null && (!cost || /internal review|unknown|not available|n\/a|tbd/i.test(cost))
export const horizonLane = (h?: string, days?: number): '100d' | '365d' | '1000d' | 'unscheduled' => {
  if (days != null) return days <= 100 ? '100d' : days <= 365 ? '365d' : '1000d'
  const t = (h ?? '').toLowerCase().replace(/\s|-|days?/g, '')
  if (t.startsWith('100')) return '100d'
  if (t.startsWith('365') || t === '1y' || t === '1year') return '365d'
  if (t.startsWith('1000')) return '1000d'
  return 'unscheduled'
}

/** labels a source as opinion / partisan from its publisher string, as the research data marks them */
export function sourceFlags(s: Src): string[] {
  const t = `${s.publisher ?? ''} ${s.title ?? ''}`.toLowerCase()
  const f: string[] = []
  if (/\bopinion\b|analysis|editorial|column/.test(s.publisher?.toLowerCase() ?? '')) f.push('opinion')
  if (/aligned|party organ|mouthpiece|partisan/.test(t)) f.push('partisan')
  return f
}
