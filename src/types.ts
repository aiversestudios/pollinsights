import type * as GeoJSON from "geojson"
export interface Counts {
  voters: number; male: number; female: number; third: number; gender_unknown: number
  age: Record<string, number>; needs_review: number
  working_age_18_59: number; youth_18_35: number; women_18_59: number
}
export interface Shares { female_share: number; first_time_share: number; youth_share: number; senior_share: number }
export interface Printed { total: number | null; male: number | null; female: number | null; third: number | null }
export interface Booth extends Shares {
  part_no: number; polling_station_name: string | null; polling_station_address: string | null
  polling_station_type: string | null; town: string | null; post_office: string | null
  police_station: string | null; pincode: string | null
  printed: Printed; ocr: Counts; households: number; avg_household_size: number | null
  voters_blank_house_no: number; printed_minus_ocr: number | null
}
export interface ConstSummary extends Shares {
  ac_no: number; name: string; reservation: string; parliamentary_constituency: string; district: string
  booth_count: number; voters: number; voters_source: string
  printed: { total: number; male: number; female: number; third: number; booths_with_printed: number }
  ocr: Counts; households: number; avg_household_size: number | null
}
export interface Constituency extends ConstSummary { booths: Booth[] }
export interface DistrictSummary extends Shares {
  name: string; slug: string; constituency_count: number; booth_count: number; voters: number
  ocr: Counts; households: number; ac_nos: number[]
}
export interface StateData extends Shares {
  state: string; generated_at: string; source: string
  coverage: { constituencies_with_data: number; constituencies_total: number; districts_with_data: number; districts_total: number }
  voters: number; booth_count: number; ocr: Counts; households: number
  districts: DistrictSummary[]; constituencies: ConstSummary[]; age_bands: string[]
}
export type Geo = GeoJSON.FeatureCollection<GeoJSON.Geometry, Record<string, any>>
