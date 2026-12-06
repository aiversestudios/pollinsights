# Telangana Poll Insights — phase 3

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

## Phase 2 (engineering)
Tabs now live (state level: top tab bar; seat level: `#/ac/<n>/t/<tab>`):

| Tab | Route(s) | Data |
|---|---|---|
| Issues & Trends | `#/issues`, `#/ac/<n>/t/issues` | `public/data/issues/latest.json` + weekly snapshots `issues/<yyyy>-W<ww>.json` |
| Promises vs Delivery | `#/promises`, `#/ac/<n>/t/promises` | `public/data/promises.json` (research track; schema `docs/research-schema.md`) |
| Roadmap (If Given Power) | `#/roadmap`, `#/ac/<n>/t/roadmap` | `roadmap` blocks in promises.json + `proposed_solutions` in ventures.json |
| Jobs (Booth to State) | `#/jobs`, `#/d/<slug>/jobs`, `#/ac/<n>/t/jobs` | `public/data/jobs.json`, `public/data/jobs/<ac>.json` |
| Big Government Ventures | `#/ventures`, `#/d/<slug>/ventures` | `public/data/ventures.json` |

Talking Points is live since phase 3 (see below). Every panel handles a missing or partial file (shows an explicit
"not available yet" message, never invented numbers).

### Weekly news pipeline — `pipeline/news_weekly.py` (stdlib only)
- Google News RSS search, English (`hl=en-IN`) and Telugu (`hl=te-IN`): 2 queries per seat (23 seats), 27 state-level
  issue queries, 2 Musi queries; plus publisher RSS: The Hindu (Telangana, Hyderabad), Telangana Today, Deccan Chronicle
  (Telangana-relevant items only), Times of India Hyderabad. Siasat and New Indian Express feeds refused/404.
- Keyword tagging (English + Telugu) into 14 categories: water, roads & traffic, housing, jobs, health, education, power,
  drainage & floods, garbage & sanitation, law & order, farmers, welfare, Musi, other. Seat tags from seat/locality names
  in the headline, or from the seat's own Google News search (`match: "search"`).
- Stores only headline, link, source, date, language and tags. De-duplicated by normalised headline.
- ISO weeks (Mon–Sun, IST). Each run rewrites the current week (week to date) and the previous week; `--backfill N`
  rebuilds older weeks using dated `after:/before:` searches. Week-over-week change uses `n_gn` (Google News items),
  which is comparable across weeks.
- Run: `python3 pipeline/news_weekly.py [--backfill N]` (~5–10 min per week; Google rate-limits with HTTP 503, the script backs off).

### Jobs model — `pipeline/build_jobs.py` (+ `pipeline/udyam_aggregate.py`)
- Demand (ESTIMATE): roll counts × PLFS Annual Report 2025 (Jan–Dec 2025, MoSPI) Telangana rates, usual status
  (ps+ss): LFPR and UR for 15–29 and 15–59 by sex and rural/urban (Appendix-A Tables 16.0 and 18.0). PLFS has no
  district rates, so every booth uses state rates; Hyderabad & Medchal Malkajgiri use urban rates, Mancherial rural+urban.
- Supply: Udyam MSME registrations by district and PIN (Telangana Industries Dept FY files 2020-21 … 2026-27).
  The raw files contain owner names/phones; `udyam_aggregate.py` reads them from `/workspace/telangana-jobs-src/udyam`
  (outside the repo) and keeps counts only. Industrial parks / SEZs / ITIs are listed as unsourced gaps.
- Run: `.venv/bin/pip install openpyxl && python3 pipeline/udyam_aggregate.py && python3 pipeline/build_jobs.py`.

### Privacy
`pipeline/privacy.py` is shared by all writers and also scans the whole `public/data` tree
(`python3 pipeline/privacy.py public/data`, run in CI before deploy).

### Weekly refresh — `.github/workflows/weekly-refresh.yml`
Cron `30 0 * * 0` (Sunday 06:00 IST) + manual `workflow_dispatch` (optional backfill input): run the news pipeline,
privacy check, commit `public/data/issues` back to the repo, `npm ci && npm run build`, deploy `dist/` to GitHub Pages
(repo Settings → Pages → Source: GitHub Actions).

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
`our_position` is the aspirant's stated campaign stance; every other field stays empty until backed by a source.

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

## Phase 3 — Talking Points engine
Routes: `#/talking` (state) and `#/ac/<n>/t/talking` (seat); every booth drawer (`#/ac/<n>/booth/<part>`) has a worker card.

`pipeline/build_talking_points.py` (stdlib only, deterministic) reads only `public/data` and writes
`public/data/talking_points/state.json` and `public/data/talking_points/<ac_no>.json`. It runs in the weekly workflow right
after `news_weekly.py`. Telugu/Hindi labels live in `pipeline/tp_i18n.py`.

Per seat:
- **Speech outline**: opening on the seat's most-reported issue this week (headline links; falls back to the statewide issue when the
  seat has no tagged headlines), 3 sourced points (pending local project, ruling-party promise gap, Musi where the seat is on the river,
  jobs estimate), one **Proposal** commitment from the roadmap (horizon + cost or "internal review needed"), Golden Telangana closing.
- **Languages**: English and Telugu for every seat; Hindi (Dakhni-friendly) for the Old City seats Charminar, Chandrayangutta,
  Yakutpura, Bahadurpura, Karwan, Malakpet, Goshamahal and Nampally (language only).
- **Audiences** (demographics only): youth & first-time voters, women, seniors; farmers for the Mancherial seats.
- **Governance**: "sitting MLA / government" (finish or announce) and "opposition" (delivery gaps), plus delivered items to acknowledge.
- **Do / Don't**: unverified items, opinion and partisan sources, overlapping costs, estimate labels, thin news signal.
- **Booth worker cards**: 4 bullets chosen by booth shares vs seat averages + a door-to-door tip; templates per seat, booth totals only.

Guards: a number check fails the build if any generated sentence contains a number that is not in the data files (or a template
constant such as age bands and 100/365/1000-day horizons); Telugu/Hindi item labels fall back to English if their numbers no longer
match the English source; the shared privacy guard runs on every file. Run: `python3 pipeline/build_talking_points.py`.
