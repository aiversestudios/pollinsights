#!/usr/bin/env python3
"""Build simplified Telangana boundary GeoJSON for the app.

Sources (downloaded into geo-src/ by this script if missing):
  * Assembly constituencies (post-2008 delimitation, scraped from ECI psleci):
    DataMeet maps repo  https://github.com/datameet/maps/tree/master/assembly-constituencies
    License: CC BY 2.5 India. Telangana ACs are tagged as ANDHRA PRADESH (ST_CODE 28), AC_NO 1-119.
  * Districts (33, 2016+ boundaries): datta07/INDIAN-SHAPEFILES
    https://github.com/datta07/INDIAN-SHAPEFILES/blob/master/STATES/TELANGANA/TELANGANA_DISTRICTS.geojson
    License: MIT.
"""
import json, os, re, subprocess, sys
import shapefile
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(APP, "geo-src")
OUT = os.path.join(APP, "public", "geo")
DM = "https://raw.githubusercontent.com/datameet/maps/master/assembly-constituencies/India_AC."
DT = "https://raw.githubusercontent.com/datta07/INDIAN-SHAPEFILES/master/STATES/TELANGANA/TELANGANA_DISTRICTS.geojson"
TG_OLD = {"ADILABAD", "NIZAMABAD", "KARIMNAGAR", "MEDAK", "HYDERABAD", "RANGAREDDI",
          "MAHBUBNAGAR", "NALGONDA", "WARANGAL", "KHAMMAM"}
TOL = 0.002  # degrees (~200 m)


def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def fetch():
    os.makedirs(SRC, exist_ok=True)
    for e in ("shp", "dbf", "shx", "prj"):
        p = os.path.join(SRC, "India_AC." + e)
        if not os.path.exists(p): subprocess.run(["curl", "-sfL", "-o", p, DM + e], check=True)
    p = os.path.join(SRC, "datta_TG_DISTRICTS.geojson")
    if not os.path.exists(p): subprocess.run(["curl", "-sfL", "-o", p, DT], check=True)


def rnd(geom, nd=4):
    def r(c):
        if isinstance(c[0], (int, float)): return [round(c[0], nd), round(c[1], nd)]
        return [r(x) for x in c]
    m = mapping(geom); return {"type": m["type"], "coordinates": r(m["coordinates"])}


def clean_name(n):
    n = re.sub(r"\s*\((SC|ST)\)?\s*$|\s*\((SC|ST)$", "", n.strip())
    return n.rstrip(". ").strip()


def main():
    fetch()
    data_acs = set()
    state_p = os.path.join(APP, "public", "data", "state.json")
    if os.path.exists(state_p):
        data_acs = {c["ac_no"]: c for c in json.load(open(state_p))["constituencies"]}
    dist = json.load(open(os.path.join(SRC, "datta_TG_DISTRICTS.geojson")))
    dfeat, dgeoms = [], {}
    for f in dist["features"]:
        n = f["properties"]["dtname"]
        g = shape(f["geometry"]).buffer(0)
        dgeoms[n] = g
    r = shapefile.Reader(os.path.join(SRC, "India_AC"), encoding="latin1")
    acs = {}
    skipped = []
    for sr in r.iterShapeRecords():
        rec = sr.record.as_dict()
        if rec["ST_CODE"] != 28 or not (1 <= rec["AC_NO"] <= 119): continue
        if rec["DIST_NAME"] not in TG_OLD:
            skipped.append((rec["AC_NO"], rec["AC_NAME"], rec["DIST_NAME"])); continue
        g = shape(sr.shape.__geo_interface__).buffer(0)
        a = acs.setdefault(rec["AC_NO"], {"rec": rec, "geoms": []}); a["geoms"].append(g)
    print("AC features:", len(acs), "skipped (non-Telangana district tag):", skipped)
    missing = sorted(set(range(1, 120)) - set(acs)); print("missing AC numbers:", missing)
    feats, d_acs = [], {}
    for no, a in sorted(acs.items()):
        g = unary_union(a["geoms"])
        # assign to the 2016+ district with largest overlap (ACs can straddle new district lines)
        best = max(dgeoms.items(), key=lambda kv: kv[1].intersection(g).area)
        ov = best[1].intersection(g).area / g.area if g.area else 0
        rec = a["rec"]
        dname = best[0]
        if no in data_acs: dname = data_acs[no]["district"]  # roll header is authoritative
        d_acs.setdefault(dname, []).append(no)
        res = "SC" if "(SC" in rec["AC_NAME"] else "ST" if "(ST" in rec["AC_NAME"] else "GEN"
        sg = g.simplify(TOL, preserve_topology=True)
        feats.append({"type": "Feature", "properties": {
            "ac_no": no, "name": clean_name(rec["AC_NAME"]), "reservation": res,
            "pc_name": rec["PC_NAME"], "district": dname, "district_slug": slug(dname),
            "district_overlap": round(ov, 3), "old_district": rec["DIST_NAME"].title(),
            "has_data": no in data_acs}, "geometry": rnd(sg)})
    os.makedirs(OUT, exist_ok=True)
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(OUT, "acs.geojson"), "w"), separators=(",", ":"))
    dfeats = []
    for n, g in sorted(dgeoms.items()):
        sg = g.simplify(TOL * 1.5, preserve_topology=True)
        nos = sorted(d_acs.get(n, []))
        dfeats.append({"type": "Feature", "properties": {
            "name": n, "slug": slug(n), "ac_nos": nos,
            "has_data": any(x in data_acs for x in nos)}, "geometry": rnd(sg)})
    json.dump({"type": "FeatureCollection", "features": dfeats}, open(os.path.join(OUT, "districts.geojson"), "w"), separators=(",", ":"))
    # name-match report for seats with voter data
    for no, c in sorted(data_acs.items()):
        f = next((x for x in feats if x["properties"]["ac_no"] == no), None)
        gn = f["properties"]["name"] if f else None
        ok = gn and re.sub(r"[^a-z]", "", gn.lower())[:6] == re.sub(r"[^a-z]", "", c["name"].lower())[:6]
        print(f"{no:>3} roll={c['name']:<22} geo={gn} {'OK' if ok else 'NAME DIFFERS'} district={c['district']}")
    print("districts without any AC:", [n for n in dgeoms if n not in d_acs])


if __name__ == "__main__":
    main()
