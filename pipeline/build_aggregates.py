#!/usr/bin/env python3
"""Build PUBLIC aggregate JSON for the app from the private voter knowledge graphs.

PRIVACY RULE: output contains only counts/shares at booth (Part) level or coarser.
No voter names, relative names, EPIC numbers, house numbers, serials, pages or raw_text
are ever written. The only per-booth text fields are public polling-station details
printed on the roll cover (station name, address, type, town, post office, police station, pincode).

Input : /workspace/voter-lists/kg/<District>/<ac_no>-<Name>.json   (one node/edge per line)
Output: <app>/public/data/{state.json, districts/<slug>.json, constituencies/<ac_no>.json}
Usage : python pipeline/build_aggregates.py [--kg DIR] [--out DIR] [--workers N]
"""
import argparse, glob, json, os, re, sys, time
from collections import defaultdict
from multiprocessing import Pool

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANDS = [("18-22", 18, 22), ("23-35", 23, 35), ("36-60", 36, 60), ("60+", 61, 120)]
PART_PUBLIC = ["polling_station_name", "polling_station_address", "polling_station_type",
               "town", "post_office", "police_station", "pincode"]
FORBIDDEN_KEYS = {"name_voter", "epic", "relation_name", "house_no", "raw_text", "serial_no", "page"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def empty_counts():
    return {"voters": 0, "male": 0, "female": 0, "third": 0, "gender_unknown": 0,
            "age": {b[0]: 0 for b in BANDS} | {"unknown": 0}, "needs_review": 0,
            # workforce counts for the future jobs model
            "working_age_18_59": 0, "youth_18_35": 0, "women_18_59": 0}


def add_voter(c, age, gender, review):
    c["voters"] += 1
    g = (gender or "").lower()
    if g.startswith("m"): c["male"] += 1
    elif g.startswith("f"): c["female"] += 1
    elif g.startswith("t"): c["third"] += 1
    else: c["gender_unknown"] += 1
    band = "unknown"
    if isinstance(age, int):
        for b, lo, hi in BANDS:
            if lo <= age <= hi: band = b; break
    c["age"][band] += 1
    if review: c["needs_review"] += 1
    if isinstance(age, int):
        if 18 <= age <= 59:
            c["working_age_18_59"] += 1
            if g.startswith("f"): c["women_18_59"] += 1
        if 18 <= age <= 35: c["youth_18_35"] += 1


def merge(dst, src):
    for k in ("voters", "male", "female", "third", "gender_unknown", "needs_review",
              "working_age_18_59", "youth_18_35", "women_18_59"):
        dst[k] += src[k]
    for k, v in src["age"].items():
        dst["age"][k] += v


def shares(c):
    v = c["voters"] or 1
    return {"female_share": round(c["female"] / v, 4),
            "first_time_share": round(c["age"]["18-22"] / v, 4),
            "youth_share": round((c["age"]["18-22"] + c["age"]["23-35"]) / v, 4),
            "senior_share": round(c["age"]["60+"] / v, 4)}


def process(path):
    t0 = time.time()
    district = os.path.basename(os.path.dirname(path))
    const, parts, sf2part = None, {}, {}
    pcounts = defaultdict(empty_counts)
    voter_part = {}           # voter id -> part_no (only kept in memory, never written)
    houses = defaultdict(set)  # part_no -> set(house ids with >=1 voter)
    house_voters = defaultdict(int)
    blank_house = defaultdict(int)
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip().rstrip(",")
            if not line.startswith("{\""):
                continue
            if line.startswith('{"nodes"'):
                continue
            o = json.loads(line)
            t = o.get("type")
            if "id" in o:
                if t == "Voter":
                    pn = sf2part.get(o.get("source_file"))
                    if pn is None:
                        continue  # resolved later through REGISTERED_IN
                    voter_part[o["id"]] = pn
                    add_voter(pcounts[pn], o.get("age"), o.get("gender"), o.get("needs_review"))
                    if not (o.get("house_no") or "").strip():
                        blank_house[pn] += 1
                elif t == "Part":
                    pn = o["part_no"]
                    parts[pn] = {k: o.get(k) for k in PART_PUBLIC} | {
                        "printed_total": o.get("printed_total"), "printed_male": o.get("printed_male"),
                        "printed_female": o.get("printed_female"), "printed_third": o.get("printed_third"),
                        "ocr_voter_count": o.get("ocr_voter_count")}
                    sf2part[o.get("source_file")] = pn
                elif t == "Constituency":
                    const = {k: o.get(k) for k in ("ac_no", "name", "reservation", "parliamentary_constituency")}
            elif t == "LIVES_AT" and o["source"].startswith("voter:"):
                pn = voter_part.get(o["source"])
                if pn is None:
                    try: pn = int(o["target"].split(":")[2])
                    except Exception: continue
                houses[pn].add(o["target"])
                house_voters[pn] += 1
    booths, tot = [], empty_counts()
    hh_total = hv_total = 0
    printed = {"total": 0, "male": 0, "female": 0, "third": 0, "booths_with_printed": 0}
    for pn in sorted(parts):
        p, c = parts[pn], pcounts[pn]
        merge(tot, c)
        hh = len(houses[pn]); hh_total += hh; hv_total += house_voters[pn]
        if isinstance(p["printed_total"], int):
            printed["booths_with_printed"] += 1
            for k in ("total", "male", "female", "third"):
                printed[k] += p.get("printed_" + k) or 0
        booths.append({"part_no": pn, **{k: p[k] for k in PART_PUBLIC},
                       "printed": {k: p.get("printed_" + k) for k in ("total", "male", "female", "third")},
                       "ocr": c, **shares(c),
                       "households": hh,
                       "avg_household_size": round(house_voters[pn] / hh, 2) if hh else None,
                       "voters_blank_house_no": blank_house[pn],
                       "printed_minus_ocr": (p["printed_total"] - c["voters"]) if isinstance(p["printed_total"], int) else None})
    out = {**const, "district": district, "booth_count": len(parts),
           "voters": printed["total"] if printed["booths_with_printed"] == len(parts) else tot["voters"],
           "voters_source": "printed cover totals" if printed["booths_with_printed"] == len(parts) else "OCR count",
           "printed": printed, "ocr": tot, **shares(tot),
           "households": hh_total, "avg_household_size": round(hv_total / hh_total, 2) if hh_total else None,
           "booths": booths}
    return out, round(time.time() - t0, 1), path


def check_privacy(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS: raise SystemExit(f"PRIVACY VIOLATION key {k} at {path}")
            check_privacy(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj): check_privacy(v, f"{path}[{i}]")
    elif isinstance(obj, str) and re.fullmatch(r"[A-Z]{3}\d{7}", obj):
        raise SystemExit(f"PRIVACY VIOLATION EPIC-like value at {path}")


def dump(obj, path):
    check_privacy(obj)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def summarize(c):
    keys = ("ac_no", "name", "reservation", "parliamentary_constituency", "district", "booth_count",
            "voters", "voters_source", "printed", "ocr", "female_share", "first_time_share",
            "youth_share", "senior_share", "households", "avg_household_size")
    return {k: c[k] for k in keys}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kg", default="/workspace/voter-lists/kg")
    ap.add_argument("--out", default=os.path.join(APP, "public", "data"))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.kg, "*", "*-*.json")), key=os.path.getsize, reverse=True)
    results = []
    with Pool(a.workers) as pool:
        for out, secs, p in pool.imap_unordered(process, files):
            print(f"{out['ac_no']:>3} {out['name']:<22} booths={out['booth_count']} voters={out['voters']} ocr={out['ocr']['voters']} ({secs}s)", flush=True)
            dump(out, os.path.join(a.out, "constituencies", f"{out['ac_no']}.json"))
            results.append(out)
    results.sort(key=lambda c: c["ac_no"])
    dists = defaultdict(list)
    for c in results: dists[c["district"]].append(c)
    dist_summ = []
    for d, cs in sorted(dists.items()):
        tot = empty_counts()
        for c in cs: merge(tot, c["ocr"])
        hh = sum(c["households"] for c in cs)
        ds = {"name": d, "slug": slug(d), "constituency_count": len(cs),
              "booth_count": sum(c["booth_count"] for c in cs), "voters": sum(c["voters"] for c in cs),
              "ocr": tot, **shares(tot), "households": hh,
              "constituencies": [summarize(c) for c in cs]}
        dump(ds, os.path.join(a.out, "districts", f"{slug(d)}.json"))
        dist_summ.append({k: v for k, v in ds.items() if k != "constituencies"} | {"ac_nos": [c["ac_no"] for c in cs]})
    tot = empty_counts()
    for c in results: merge(tot, c["ocr"])
    state = {"state": "Telangana", "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
             "source": "SIR 2026 draft electoral rolls (OCR), aggregated per booth",
             "coverage": {"constituencies_with_data": len(results), "constituencies_total": 119,
                          "districts_with_data": len(dists), "districts_total": 33},
             "voters": sum(c["voters"] for c in results), "booth_count": sum(c["booth_count"] for c in results),
             "ocr": tot, **shares(tot), "households": sum(c["households"] for c in results),
             "districts": dist_summ, "constituencies": [summarize(c) for c in results],
             "age_bands": [b[0] for b in BANDS]}
    dump(state, os.path.join(a.out, "state.json"))
    print("done", state["voters"], state["booth_count"])


if __name__ == "__main__":
    main()
