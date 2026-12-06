# Telangana Poll Insights — phase 1

Dark-theme React + Vite (TypeScript) app with a drill-down map of Telangana:

**State** (33 districts, coloured by a selectable metric) → **District** (assembly-constituency polygons) →
**Constituency dashboard** (stat cards, age & gender charts, sortable/filterable booth table) → **Booth card**.
Breadcrumbs at every level. Seats without roll data are greyed out and say *“voter data not yet added”*.

Phase-2 placeholders (clearly labelled, **no data, nothing invented**):
- Constituency tabs: *Promises vs Delivery*, *Issues & Trends*, *Talking Points*, *Roadmap (If Given Power)*
  (100 / 365 / 1000-day buckets, cost per item or “Cost: internal review needed”), *Jobs (Booth to State)*.
- State- and district-level tab: *Big Government Ventures* — a sector grid driven by `public/data/ventures.json`.

Ethics: the app holds **no caste or religion data** and does not infer either. Metrics are age, gender,
household and geography only.

## Privacy rule (hard)
The published bundle (`public/data`, `dist/`) contains **only aggregates**. Booth (Part) is the finest grain.
No voter names, relative names, EPIC numbers, house numbers, serial numbers, page numbers or raw OCR text
are ever written. The only per-booth text is the public polling-station detail printed on each roll cover
(station name/address/type, town, post office, police station, pincode). `pipeline/build_aggregates.py`
refuses to write a file containing a forbidden key or an EPIC-like value (`AAA1234567`).
The private knowledge graphs (`/workspace/voter-lists/kg`) must never be committed.

## Data
| Path | Content |
|---|---|
| `public/data/state.json` | State totals, coverage, per-district and per-constituency summaries |
| `public/data/districts/<slug>.json` | District totals + its constituencies |
| `public/data/constituencies/<ac_no>.json` | Constituency totals + every booth |
| `public/data/ventures.json` | Big Government Ventures sector schema (placeholder) |
| `public/geo/districts.geojson`, `public/geo/acs.geojson` | Simplified boundaries |

Per constituency and per booth: voters, men/women/third gender, age bands 18–22, 23–35, 36–60, 60+ (61 and over)
and unknown, shares (women, first-time 18–22, youth 18–35, seniors 60+), **workforce counts for the jobs model**
(`working_age_18_59`, `youth_18_35`, `women_18_59`), household count, average household size, printed cover
totals vs OCR totals, entries flagged for OCR review. Constituency `voters` uses the printed cover totals when
every booth has one (true for all 23 seats today); `ocr` holds the counts from reading each entry.

*Households* = distinct house numbers on the roll with at least one voter. Rolls use placeholder numbers
(e.g. `0`, `00`) and inconsistent formats, so treat this as an approximation.

Voter source: SIR 2026 draft electoral rolls (scanned PDFs, OCR'd with tesseract), 23 seats in Hyderabad (15),
Medchal Malkajgiri (5) and Mancherial (3): 7,299 of 7,301 booths (Bellampally booths 135 and 153 missing —
their downloads were broken).

### `ventures.json` schema
```jsonc
{
  "status": "placeholder", "phase": 2, "note": "…",
  "card_fields": ["current_situation","existing_schemes","gaps","proposed_solutions","sources","affected_districts","affected_seats"],
  "sectors": [{
    "id": "water", "title": "Water", "subtitle": "Problems, policies, solutions", "icon": "💧",
    "subtopics": ["Drinking water", "..."],
    "current_situation": null,        // string (markdown) once researched
    "existing_schemes": [],           // [{ "name", "department", "launched", "budget", "source" }]
    "gaps": [],                       // [{ "text", "source" }]
    "proposed_solutions": [],         // [{ "text", "horizon": "100d|365d|1000d", "cost": "… | Cost: internal review needed" }]
    "sources": [],                    // [{ "title", "url", "date" }]
    "affected_districts": [],         // district names as in districts.geojson
    "affected_seats": []              // AC numbers
  }]
}
```
Featured case studies (pinned above the sector grid; linked from sectors via `"case_studies": ["<id>"]`):
```jsonc
"case_studies": [{
  "id": "musi-river", "pinned": true, "title": "Musi River — Renovation without Demolition",
  "related_sectors": ["water", "urban"],
  "problem": null,                      // placeholder until sourced
  "current_government_approach": null,  // placeholder until sourced
  "our_position": "Renovation does not need destruction — clean the river, rehabilitate in place, develop tourism, a modern Golden Telangana.",
  "proposed_solutions": [],             // [{ "text", "horizon", "cost", "source" }]
  "affected_constituencies": [],        // AC numbers
  "sources": []                         // [{ "title", "url", "date" }]
}]
```
`our_position` is Hari's stated campaign stance; every other field stays empty until backed by a source.

Sectors: Water, Connectivity (roads, metro, rail, internet), Insurance, Farmers (plans by region / soil type),
Electricity, Coal (Singareni / Mancherial belt), Education, Health, Housing, Urban infrastructure, Others.
Add or reorder sectors in the JSON; the UI renders whatever is there.

## Boundary sources & licences
- **Assembly constituencies** (post-2008 delimitation, 119 Telangana seats; tagged as Andhra Pradesh, AC 1–119):
  DataMeet maps — https://github.com/datameet/maps/tree/master/assembly-constituencies
  (`India_AC.shp`, scraped from ECI's polling-station locations site). Licence: **CC BY 2.5 India**.
  DataMeet notes the layer has “some shift” and some name errors; it is a visual aid, not a legal boundary.
- **Districts** (33, post-2016/2019 reorganisation): datta07/INDIAN-SHAPEFILES —
  https://github.com/datta07/INDIAN-SHAPEFILES/blob/master/STATES/TELANGANA/TELANGANA_DISTRICTS.geojson
  Licence: **MIT**. Uses older names *Warangal Rural/Urban* (now Warangal/Hanumakonda).
- Seats are placed in districts by the roll header for our 23 seats, and by largest polygon overlap for the rest
  (approximate; e.g. Bhadrachalam lands in Mulugu because of the AC layer's shift).
- Basemap: CARTO Dark Matter (no labels), © CARTO © OpenStreetMap contributors. No API key. If it fails to load,
  the map falls back to a plain dark background.
Both layers are simplified with shapely (~200–300 m tolerance) and rounded to 4 decimals.

## Rebuild
```bash
python3 -m venv .venv && .venv/bin/pip install shapely pyshp   # ijson optional
npm install
npm run data      # aggregates from /workspace/voter-lists/kg, then boundaries (downloads into geo-src/)
npm run build     # -> dist/
npm run preview   # or serve dist/ with any static server
```
`vite.config.ts` uses `base: './'` and the app uses hash routing (`#/d/hyderabad`, `#/ac/61/booth/12`), so `dist/`
works at a root GitHub Pages site (e.g. `pollinsights.github.io`) or under any sub-path without rewrites.
