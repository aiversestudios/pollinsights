export interface Metric { key: string; label: string; kind: 'count' | 'share' | 'num' }
export const METRICS: Metric[] = [
  { key: 'voters', label: 'Total voters', kind: 'count' },
  { key: 'female_share', label: 'Women share', kind: 'share' },
  { key: 'first_time_share', label: 'First-time (18–22) share', kind: 'share' },
  { key: 'youth_share', label: 'Youth (18–35) share', kind: 'share' },
  { key: 'senior_share', label: 'Seniors (60+) share', kind: 'share' },
  { key: 'booth_count', label: 'Booths', kind: 'count' },
]
export const RAMP = ['#16343c', '#1a5560', '#24717a', '#3d7c72', '#c9841a', '#f0b429', '#f2c14e']
export const NO_DATA = '#0c1c20'
