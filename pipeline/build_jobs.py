#!/usr/bin/env python3
"""Jobs model (booth -> seat -> district -> state). Every output number is either a count from our roll aggregates,
a published official rate (with table reference), a count from an official dataset, or an ESTIMATE derived from those
(labelled as such, with the formula).

Demand side (ESTIMATE): likely job-seekers = roll count x PLFS labour-force participation rate x PLFS unemployment rate.
  PLFS publishes Telangana rates at STATE level only (by rural/urban, sex and age group) — no district rates — so every
  booth in a seat gets the same rates; the variation between booths comes from their age/sex profile.
Supply side (official counts): Udyam MSME registrations by district and PIN code (Telangana Industries Dept. FY files),
  aggregated by pipeline/udyam_aggregate.py. Industrial estates, IT SEZs / IT towers, ITIs and large employers near our seats: curated in pipeline/jobs_supply.py (official lists, cited).

Inputs : public/data/state.json, public/data/constituencies/*.json, /workspace/telangana-jobs-src/udyam_agg.json (optional)
Outputs: public/data/jobs.json, public/data/jobs/<ac_no>.json (booth estimates)
"""
import datetime as dt, glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from privacy import dump  # noqa: E402

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(APP, "public", "data")
UDYAM = os.environ.get("UDYAM_AGG", "/workspace/telangana-jobs-src/udyam_agg.json")

PLFS = {
    "id": "plfs-2025",
    "title": "Annual Report, Periodic Labour Force Survey (PLFS), January–December 2025",
    "publisher": "National Statistics Office, Ministry of Statistics and Programme Implementation (MoSPI)",
    "published": "March 2026 (revised file 29 May 2026)",
    "period": "Calendar year 2025 (January–December)",
    "url": "https://mospi.gov.in/uploads/publications_reports/publications_reports1780040415321_0624fb13-fb47-40bc-b470-7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf",
    "status_basis": "Usual status (ps+ss)",
    "geography": "Telangana, state level (PLFS does not publish district-level rates)",
    "tables": {
        "lfpr_15_29": "Appendix-A Table (16.0), age group 15-29 years (p. A-65)",
        "lfpr_15_59": "Appendix-A Table (16.0), age group 15-59 years (p. A-66)",
        "lfpr_15_plus": "Appendix-A Table (16.0), age group 15 years and above (p. A-67)",
        "ur_15_29": "Appendix-A Table (18.0), age group 15-29 years (p. A-75)",
        "ur_15_59": "Appendix-A Table (18.0), age group 15-59 years (p. A-76)",
        "ur_15_plus": "Appendix-A Table (18.0), age group 15 years and above (p. A-77)",
    },
    # per cent, Telangana row: {sector: {male, female, person}}
    "rates": {
        "lfpr_15_29": {"rural": [61.3, 33.9, 47.9], "urban": [61.1, 27.3, 43.6], "total": [61.2, 30.8, 45.9]},
        "lfpr_15_59": {"rural": [84.0, 63.2, 73.3], "urban": [83.1, 35.7, 59.0], "total": [83.6, 51.5, 67.1]},
        "lfpr_15_plus": {"rural": [77.7, 56.0, 66.5], "urban": [76.3, 32.5, 54.1], "total": [77.1, 46.4, 61.4]},
        "ur_15_29": {"rural": [16.7, 17.2, 16.9], "urban": [17.8, 23.6, 19.7], "total": [17.2, 19.9, 18.1]},
        "ur_15_59": {"rural": [4.9, 3.5, 4.3], "urban": [6.3, 8.9, 7.1], "total": [5.5, 5.1, 5.3]},
        "ur_15_plus": {"rural": [4.4, 3.3, 3.9], "urban": [6.0, 8.7, 6.8], "total": [5.1, 4.8, 5.0]},
    },
    "comparison_all_india_ur_15_plus": 3.1,
}
# which PLFS sector each of our districts uses (assumption, stated in output)
SECTOR = {"Hyderabad": "urban", "Medchal Malkajgiri": "urban", "Mancherial": "total"}
SECTOR_NOTE = ("Hyderabad and Medchal Malkajgiri seats use PLFS urban rates (both districts are predominantly urban). "
               "Mancherial seats use rural+urban combined rates because they mix towns and villages.")


def r(key, sector, sex):
    i = {"male": 0, "female": 1, "person": 2}[sex]
    return PLFS["rates"][key][sector][i] / 100.0


def estimate(counts, sector):
    youth = counts["youth_18_35"]; wa = counts["working_age_18_59"]; women = counts["women_18_59"]
    men = max(0, wa - women)
    lf_m = men * r("lfpr_15_59", sector, "male"); lf_f = women * r("lfpr_15_59", sector, "female")
    js_m = lf_m * r("ur_15_59", sector, "male"); js_f = lf_f * r("ur_15_59", sector, "female")
    js_y = youth * r("lfpr_15_29", sector, "person") * r("ur_15_29", sector, "person")
    js_yf_share = None
    return {
        "youth_18_35": youth, "working_age_18_59": wa, "women_18_59": women, "men_18_59": men,
        "est_labour_force_18_59": round(lf_m + lf_f),
        "est_jobseekers_18_59": round(js_m + js_f),
        "est_jobseekers_men_18_59": round(js_m), "est_jobseekers_women_18_59": round(js_f),
        "est_jobseekers_youth_18_35": round(js_y),
        "est_women_outside_labour_force_18_59": round(women - lf_f),
    }


def add(a, b):
    for k, v in b.items():
        if isinstance(v, (int, float)):
            a[k] = a.get(k, 0) + v
    return a


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobs_supply  # noqa: E402


def supply_summary(entries):
    """counts only; every number is a sum of figures published in the cited sources"""
    k = {kind: sum(1 for e in entries if e["kind"] == kind) for kind in jobs_supply.KINDS}
    est = [e for e in entries if e["kind"] == "industrial_estate"]
    itis = [e for e in entries if e["kind"] == "iti"]
    return {"counts": k, "total": len(entries),
            "estate_acres": round(sum(e["facts"].get("acres", 0) for e in est), 2),
            "estate_plots": sum(e["facts"].get("plots", 0) for e in est),
            "estates_with_plot_data": sum(1 for e in est if "plots" in e["facts"]),
            "itis_govt": sum(1 for e in itis if e["facts"]["type"].startswith("Govt")),
            "itis_atc": sum(1 for e in itis if "ATC" in e["facts"]["type"]),
            "itis_private": sum(1 for e in itis if e["facts"]["type"] == "Private"),
            "employer_manpower": sum(e["facts"].get("manpower", 0) for e in entries if e["kind"] == "large_employer"),
            "ids": [e["id"] for e in entries]}


def main():
    state = json.load(open(os.path.join(DATA, "state.json")))
    udy = None
    if os.path.exists(UDYAM):
        udy = json.load(open(UDYAM))
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(timespec="minutes")
    seats, dists = [], {}
    tot = {}
    for cs in state["constituencies"]:
        ac = cs["ac_no"]
        c = json.load(open(os.path.join(DATA, "constituencies", f"{ac}.json")))
        sector = SECTOR.get(c["district"], "total")
        booths = []
        for b in c["booths"]:
            e = estimate(b["ocr"], sector)
            booths.append({"part_no": b["part_no"], "station": b["polling_station_name"], "pincode": b["pincode"] or None,
                           "voters": b["printed"]["total"] or b["ocr"]["voters"], **e})
        se = estimate(c["ocr"], sector)
        pins = sorted({b["pincode"] for b in c["booths"] if b["pincode"]})
        supply = None
        if udy:
            supply = {"pincodes": [{"pincode": p, **udy["pincode"].get(p, {"registrations": 0})} for p in pins],
                      "booths_with_pincode": sum(1 for b in c["booths"] if b["pincode"]),
                      "note": "PIN codes printed on booth roll covers (OCR; many covers lack one). PIN areas cross seat boundaries, "
                              "so these are not summed into a seat total."}
        seat = {"ac_no": ac, "name": c["name"], "district": c["district"], "sector_rates": sector,
                "booth_count": len(booths), "voters": c["voters"], **se, "supply": supply,
                "supply_local": supply_summary([e for e in jobs_supply.ENTRIES if ac in e["ac_nos"]])}
        seats.append(seat)
        dump({"ac_no": ac, "name": c["name"], "status": "estimate", "sector_rates": sector, "generated_at": now,
              "booths": booths}, os.path.join(DATA, "jobs", f"{ac}.json"))
        d = dists.setdefault(c["district"], {"name": c["district"], "ac_nos": [], "sector_rates": sector, "metrics": {}})
        d["ac_nos"].append(ac)
        add(d["metrics"], {k: v for k, v in se.items()})
        add(tot, se)
    dlist = []
    for d in dists.values():
        sd = next((x for x in state["districts"] if x["name"] == d["name"]), None)
        out = {"name": d["name"], "slug": sd["slug"] if sd else None, "ac_nos": d["ac_nos"], "sector_rates": d["sector_rates"],
               "seats_in_our_data": len(d["ac_nos"]), **d["metrics"], "supply": None,
               "supply_local": supply_summary([e for e in jobs_supply.ENTRIES if e["district"].replace("-", " ") == d["name"].replace("-", " ")])}
        if udy:
            key = d["name"].upper()
            u = udy["district"].get(key)
            if u:
                out["supply"] = {"udyam": u, "note": "Whole district (all seats, not only ours)."}
        dlist.append(out)
    supply_state = None
    if udy:
        all_d = {}
        for v in udy["district"].values():
            add(all_d, v)
        supply_state = {"udyam": all_d, "districts": len(udy["district"]), "note": "All Telangana districts."}
    jobs = {
        "status": "estimate", "generated_at": now,
        "headline_note": "Job-seeker figures are ESTIMATES: roll counts × state-level PLFS rates. They are not a survey of these booths.",
        "method": {
            "formula": {
                "est_labour_force_18_59": "men 18–59 × LFPR(male, 15–59) + women 18–59 × LFPR(female, 15–59)",
                "est_jobseekers_18_59": "men 18–59 × LFPR(male,15–59) × UR(male,15–59) + women 18–59 × LFPR(female,15–59) × UR(female,15–59)",
                "est_jobseekers_youth_18_35": "voters 18–35 × LFPR(person, 15–29) × UR(person, 15–29)",
                "est_women_outside_labour_force_18_59": "women 18–59 × (1 − LFPR(female, 15–59))",
            },
            "assumptions": [
                "PLFS publishes Telangana rates only at state level (by rural/urban, sex, age). The same rates are applied to every booth of a seat; differences between booths come only from their age and sex mix.",
                SECTOR_NOTE,
                "PLFS youth rates are for ages 15–29; they are applied to the roll's 18–35 band. Unemployment is usually lower at 30–35, so the youth estimate probably overstates.",
                "Men 18–59 = working-age 18–59 minus women 18–59 (includes the few third-gender / unreadable entries).",
                "Counts come from the SIR 2026 draft electoral rolls (registered voters), not census population; unregistered residents and migrants registered elsewhere are not counted.",
                "Youth (18–35) and 18–59 estimates overlap; do not add them together.",
            ],
            "roll_source": state["source"],
        },
        "sources": [
            {"id": "plfs-2025", "title": PLFS["title"], "publisher": PLFS["publisher"], "url": PLFS["url"], "date": PLFS["published"],
             "used_for": "Labour force participation and unemployment rates (Telangana)"},
            *[{"id": k, **v, "used_for": "Jobs supply: " + ("ITIs" if k.startswith("iti") else "SEZs" if k.startswith("sez") else
                                                                 "IT towers" if k in ("tt_it_towers", "hm_kandlakoya") else "industrial estates / large employers")}
              for k, v in jobs_supply.SOURCES.items()],
            *([{"id": "udyam-tg", "title": udy["source"]["title"], "publisher": "Telangana Industries Department / Ministry of MSME (Udyam)",
                "url": udy["source"]["url"], "date": "FY files " + ", ".join(udy["source"]["files"]) + f" (downloaded {now[:10]})",
                "used_for": "Registered MSMEs, self-reported employment at registration, women-owned MSMEs, by district and PIN code"}] if udy else []),
        ],
        "plfs": PLFS,
        "supply_catalog": {"kinds": jobs_supply.KINDS, "sources": jobs_supply.SOURCES, "entries": jobs_supply.ENTRIES,
                           "note": "Places of work and training near our seats from official lists (TSIIC district profiles, SEZ India, "
                                   "Dept of Employment & Training) and dated news for announced IT towers. Facts are as published, with the "
                                   "source date; plot/acre figures are from 2019 district profiles and may have changed. A place can serve "
                                   "several seats (ac_nos)."},
        "supply_gaps": [
            {"item": "Industrial estates in Hyderabad district", "status": "partial", "note": "Sanathnagar, Azamabad and Chandulal Baradari are listed (full occupancy) but the profile gives no plot or acre figures."},
            {"item": "Skill centres beyond ITIs", "status": "not yet sourced", "note": "TASK, NAC, Young India Skills University and polytechnic seats by seat — to add."},
            {"item": "Current (2026) TSIIC occupancy", "status": "not yet sourced", "note": "Plot and acre figures are from the Feb 2019 district profile; newer TGIIC data not found."},
            {"item": "Large projects with construction jobs", "status": "not yet sourced", "note": "To link from Big Government Ventures once sourced."},
        ],
        "udyam_caveats": [
            "Udyam is a free self-registration; counts include micro units registered via the Udyam Assist platform and may include units no longer operating.",
            "Employment is the number declared by the enterprise at registration (self-reported, not verified).",
            "Women-owned = owner gender recorded as female in the registration.",
        ] if udy else [],
        "state": {"name": "Telangana", "coverage": f"{len(seats)} of 119 seats (our roll data)", **tot, "supply": supply_state,
                  "supply_local": supply_summary(jobs_supply.ENTRIES)},
        "districts": dlist,
        "seats": seats,
    }
    dump(jobs, os.path.join(DATA, "jobs.json"))
    print("jobs.json:", len(seats), "seats;", "state est job-seekers 18-59:", tot["est_jobseekers_18_59"], "youth:", tot["est_jobseekers_youth_18_35"],
          "udyam" if udy else "(no udyam)")


if __name__ == "__main__":
    main()
