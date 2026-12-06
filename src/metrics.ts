export interface Metric { key: string; label: string; kind: 'count' | 'share' | 'num' }
export const METRICS: Metric[] = [
  { key: 'voters', label: 'Total voters', kind: 'count' },
  { key: 'female_share', label: 'Women share', kind: 'share' },
  { key: 'first_time_share', label: 'First-time (18–22) share', kind: 'share' },
  { key: 'youth_share', label: 'Youth (18–35) share', kind: 'share' },
  { key: 'senior_share', label: 'Seniors (60+) share', kind: 'share' },
  { key: 'booth_count', label: 'Booths', kind: 'count' },
]
export const RAMP = ['#1d3b5c', '#24577f', '#2b75a0', '#3a95b8', '#5bb5c8', '#8fd3d0', '#c9eedb']
export const NO_DATA = '#2a2d34'
