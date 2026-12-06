# Research data schema: `promises.json` (phase 2)

File: `public/data/promises.json`. It is built from dated public sources. Rules: no caste or religion content, nothing invented, and every item has at least one source. For the companion `ventures.json` schema see the README. Phase 2 adds `last_checked` on each sector, plus extra case-study fields: `problem_details`, `current_government_approach_details`, `costs_reported` and `affected_constituencies_basis`. Each proposed solution also gets a `label`.

## Top level
| Field | Type | Notes |
|---|---|---|
| `schema_version` | int | `1` |
| `generated_at` | date | Date of the last research pass (`YYYY-MM-DD`) |
| `note`, `ethics` | string | Caveats to show in the UI |
| `status_values` | string[] | `delivered`, `partial`, `in_progress`, `stalled`, `not_started`, `unverified` |
| `categories` | string[] | `water`, `roads/connectivity`, `housing`, `jobs`, `health`, `education`, `farmers`, `power`, `welfare`, `women`, `urban`, `other` |
| `parties` | object | Party code → full name (`INC`, `BRS`, `BJP`) |
| `promises` | Promise[] | 2023 manifesto promises |
| `local_items` | LocalItem[] | Pending projects and local promises tied to our 23 seats |

## Source object (used everywhere)
```jsonc
{ "title": "…", "url": "https://…", "publisher": "The Hindu", "date": "2026-12-04" }
```
`date` is the publication date: `YYYY-MM-DD`, or `YYYY-MM` for official reports. If a page has no visible date, `date` is `null` and an `accessed` date is added. Partisan outlets are named as such in `publisher`, for example "Namasthe Telangana (BRS-aligned Telugu daily)" or "(opinion)".

## Promise
| Field | Type | Notes |
|---|---|---|
| `id` | string | Stable, e.g. `inc-mahalakshmi-2500` |
| `party` | `INC`\|`BRS`\|`BJP` | |
| `manifesto` | string | Manifesto title |
| `group` | string | e.g. `Six Guarantees › Mahalakshmi`, `Hyderabad Youth Declaration (part of manifesto)` |
| `text` | string | The promise, in neutral words |
| `category` | string | One of `categories` |
| `scope` | `state`\|`district`\|`constituency` | |
| `districts` | string[] | District names as in `districts.geojson`; empty for state-wide items |
| `ac_nos` | int[] | Our AC numbers where the promise is local |
| `sources` | Source[] | Where the promise was made or reported (≥1) |
| `delivery` | Delivery | **INC only** (the ruling party since 7 Dec 2023) |
| `roadmap` | Roadmap | Optional; only on pending items |

### Delivery
| Field | Type | Notes |
|---|---|---|
| `status` | enum | One of `status_values`. `unverified` means no dated evidence was found |
| `evidence_summary` | string | Neutral, factual, with figures and dates |
| `evidence_sources` | Source[] | Dated evidence (may be empty only when `status` is `unverified`) |
| `last_checked` | date | |
| `note` | string? | Conflicting reports or caveats |

### Roadmap (the aspirant's proposal, not a fact)
| Field | Type | Notes |
|---|---|---|
| `label` | string | Always "Proposal (Aspirant's campaign roadmap) — not a government commitment". **Show it.** |
| `horizon_days` | `100`\|`365`\|`1000` | Suggested bucket |
| `rationale` | string | One line |
| `cost.inr_crore` | number\|null | Only when a source gives a figure |
| `cost.text` | string | `₹N crore` or `Cost: internal review needed` |
| `cost.basis` | string\|null | What the figure is. It is usually the government's total project estimate, not the remaining cost |
| `cost.source` | Source\|null | |

## LocalItem
The same fields as Promise (`id`, `title` instead of `text`, `category`, `scope`, `districts`, `ac_nos`, `sources`, `delivery`, `roadmap`), plus:
- `type`: `pending_project`
- `owner`: the implementing agency (HMRL, HMDA, GHMC, SCCL, MoD …)
- `ac_basis`: how `ac_nos` was decided, e.g. "named in project" or "route via …"; approximate links are flagged

## UI guidance
- Filter promises by `party`, `category` and `delivery.status`. For a constituency page, show state-wide promises plus items whose `ac_nos` include the seat.
- Roadmap tab: group `roadmap.horizon_days` into 100, 365 and 1000-day buckets. Total `cost.inr_crore` per bucket, and count items whose cost is "internal review needed".
- Always show the source links and `last_checked`. Never show a roadmap item without its proposal label.
