export interface Headline { title: string; url: string; source: string; date: string; lang: string; cats: string[]; seats: number[]; match?: string }
export interface CatStat { id: string; label: string; n: number; n_gn: number; prev_n_gn: number | null; change: number | null; change_pct: number | null }
export interface TrendPoint { week: string; n: number; n_gn: number; [cat: string]: number | string }
export interface IssueScope {
  n: number; n_gn: number; prev_n_gn: number | null; change: number | null; change_pct: number | null
  categories: CatStat[]; trend: TrendPoint[]; headlines: Headline[]
}
export interface IssuesLatest {
  generated_at: string; timezone: string
  current_week: { week: string; start: string; end: string; window: [string, string]; complete: boolean; backfilled: boolean }
  previous_week: string | null
  weeks: { week: string; start: string; end: string; complete: boolean; backfilled: boolean }[]
  categories: { id: string; label: string }[]
  method: { sources: string[]; feeds: { name: string; url: string; new_items: number }[]; tagging: string; counting: string; stored: string; caveat: string }
  state: IssueScope; seats: Record<string, IssueScope>
  musi: { n: number; headlines: Headline[]; trend: { week: string; n_gn: number; n: number }[] }
}
export interface JobMetrics {
  youth_18_35: number; working_age_18_59: number; women_18_59: number; men_18_59: number
  est_labour_force_18_59: number; est_jobseekers_18_59: number; est_jobseekers_men_18_59: number
  est_jobseekers_women_18_59: number; est_jobseekers_youth_18_35: number; est_women_outside_labour_force_18_59: number
}
export interface Udyam { registrations: number; reported_employment: number; women_owned: number; micro: number; small: number; medium: number; manufacturing: number; services: number; trading: number }
export interface SupplySummary { counts: Record<string, number>; total: number; estate_acres: number; estate_plots: number; estates_with_plot_data: number; itis_govt: number; itis_atc: number; itis_private: number; employer_manpower: number; ids: string[] }
export interface SupplyEntry { id: string; kind: string; name: string; locality: string; district: string; ac_nos: number[]; ac_basis: string; status: string; facts: Record<string, string | number>; note: string | null; sources: string[] }
export interface JobSeat extends JobMetrics {
  supply_local?: SupplySummary
  ac_no: number; name: string; district: string; sector_rates: string; booth_count: number; voters: number
  supply: null | { pincodes: ({ pincode: string } & Partial<Udyam>)[]; booths_with_pincode: number; note: string }
}
export interface JobDistrict extends JobMetrics { name: string; slug: string | null; ac_nos: number[]; sector_rates: string; seats_in_our_data: number; supply: null | { udyam: Udyam; note: string }; supply_local?: SupplySummary }
export interface Source { id?: string; title: string; publisher?: string; url: string; date?: string; used_for?: string }
export interface JobsData {
  status: string; generated_at: string; headline_note: string
  method: { formula: Record<string, string>; assumptions: string[]; roll_source: string }
  sources: Source[]
  plfs: { title: string; period: string; status_basis: string; geography: string; url: string; tables: Record<string, string>; rates: Record<string, Record<string, number[]>>; comparison_all_india_ur_15_plus: number }
  supply_gaps: { item: string; status: string; note: string }[]
  supply_catalog?: { kinds: Record<string, string>; sources: Record<string, Source>; entries: SupplyEntry[]; note: string }
  udyam_caveats: string[]
  state: JobMetrics & { name: string; coverage: string; supply: null | { udyam: Udyam; districts: number; note: string }; supply_local?: SupplySummary }
  districts: JobDistrict[]; seats: JobSeat[]
}
export interface JobBooth extends JobMetrics { part_no: number; station: string | null; pincode: string | null; voters: number }
export interface JobBooths { ac_no: number; name: string; status: string; sector_rates: string; booths: JobBooth[] }
