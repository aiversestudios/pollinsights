#!/usr/bin/env python3
"""Approximate map positions for polling stations (booths) of our 23 seats.

Source text: the PUBLIC polling-station name/address/town/police-station printed on each roll cover (already in
public/data/constituencies/<ac>.json). No voter data is read or written.

Geocoding (all OpenStreetMap data, (c) OpenStreetMap contributors, ODbL):
  1. Overpass API: one request per seat downloads named places (village/hamlet/suburb/neighbourhood/locality)
     and named schools/colleges/halls/offices inside the seat's bounding box; cached in geo-src/osm_places/.
     Station names are matched to these offline with a transliteration-tolerant key
     (palle/pally/palli, pet/peta, guda/gudem, doubled letters, vowels ...).
  2. Nominatim search (https://nominatim.org) for names still unmatched: one request per ~1.1 s, identifying
     User-Agent, bounded to the seat's bounding box, every answer cached in geo-src/geocode_cache.json.
A point is accepted only if it lies inside the seat boundary (DataMeet AC polygon, ~600 m buffer).

Precision of each booth point (best first):
  building  - the polling-station building itself (school / hall / office) was found in OSM
  locality  - the colony / village / basti named in the station name or address was found
  area      - only the wider area (town / police-station / post-office area) was found
  seat      - nothing matched; placed near the seat's interior point
Booths that share a point are spread on a small spiral (about 40-120 m) so each dot is clickable. Positions are
approximate and for an overview map only.

Usage: .venv/bin/python pipeline/geocode_booths.py [--stage osm|nominatim|assemble|all] [--max N]
"""
import argparse, difflib, json, math, os, re, sys, time, urllib.parse, urllib.request
from shapely.geometry import shape, Point

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(APP, "geo-src", "geocode_cache.json")   # geo-src is kept (not a build dir)
OUT = os.path.join(APP, "public", "data", "booth_points")
OSM_DIR = os.path.join(APP, "geo-src", "osm_places")
OVERPASS = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"  # public Overpass mirror (overpass-api.de was unreachable)
PLACE_TYPES = {"village", "hamlet", "town", "suburb", "neighbourhood", "locality", "quarter", "isolated_dwelling", "city_block"}
UA = "PollInsightsBoothGeocoder/1.0 (aggregate civic overview map; low volume, cached)"
SEATS = [2, 3, 4, 43, 44, 45, 46, 47] + list(range(57, 72))
DIST = {2: "Mancherial", 3: "Mancherial", 4: "Mancherial", 43: "Medchal-Malkajgiri", 44: "Medchal-Malkajgiri",
        45: "Medchal-Malkajgiri", 46: "Medchal-Malkajgiri", 47: "Medchal-Malkajgiri"}

BUILDING_WORDS = r"""mandal parishad|zilla parishad|z\.?p\.?h\.?s|zphs|m\.?p\.?p\.?s|mpps|mpups|mpus|ups|ghs|gps|gbhs|ggps|
govt\.?|government|primary|upper|high|higher|secondary|school|schools|junior|degree|college|community|hall|building|
office|municipal|municipality|anganwadi|anganwadi centre|centre|center|ward|room|rooms|no|number|portion|wing|side|
north|south|east|west|new|old|ground|first|floor|block|library|panchayat|gram|grampanchayat|kalyana|mandapam|
bhavan|bhavanam|ghmc|ghmg|ii|iii|i|iv|v|vi|left|right|middle|main|private|pvt|ltd|model|english|medium|telugu|urdu|
hindi|vidyalaya|vidya|niketan|kendra|samithi|sangham|association|club|youth|mahila|parishath|aided|un-aided|
st\.?|sri|smt|dr\.?|and|the|of|at|in|near|opp|opposite|beside|behind|room\s*no|r\.?no|part|area""".replace("\n", "")
BW = re.compile(r"\b(?:" + BUILDING_WORDS + r")\b\.?", re.I)
HOUSE_NO = re.compile(r"\bh\.?\s*no\b\.?:?|\bhno\b:?|\b\d+[-/]\d+[\w/-]*\b|\b\d+\b|\(.*?\)", re.I)
GENERIC = {"hyderabad", "telangana", "india", "ghmc", "mancherial district", "medchal", "colony", "nagar"}


def clean_place(s):
    s = HOUSE_NO.sub(" ", s or "")
    s = BW.sub(" ", s)
    s = re.sub(r"[^A-Za-z .'-]", " ", s)
    s = re.sub(r"\b[A-Za-z]\b\.?", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" .-'")
    return s if len(s) >= 4 and s.lower() not in GENERIC else ""


def booth_queries(b):
    name = re.sub(r"^\s*\d+\s*-\s*", "", b.get("polling_station_name") or "")
    addr = b.get("polling_station_address") or ""
    loc = []
    for part in [name] + addr.split(","):
        p = clean_place(part)
        if p and p.lower() not in [x.lower() for x in loc]:
            loc.append(p)
    area = []
    for f in ("town", "police_station", "post_office"):
        p = clean_place(re.sub(r"\b(h\.?o|s\.?o|b\.?o|ps|p\.s)\b\.?", " ", b.get(f) or "", flags=re.I))
        if p and p.lower() not in [x.lower() for x in loc + area]:
            area.append(p)
    building = ""
    a = re.sub(r"\broom\b.*$", "", addr, flags=re.I).strip(" ,")
    a = HOUSE_NO.sub(" ", a)
    a = re.sub(r"\s+", " ", a).strip(" ,")
    if re.search(r"school|college|hall|office|bhavan|centre|center|library|mandapam|vidyalaya", a, re.I) and len(a) > 8:
        building = a
    return building, loc[:3], area[:3]


def load_cache():
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(c):
    tmp = CACHE + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(c, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(tmp, CACHE)


class Geo:
    def __init__(self):
        with open(os.path.join(APP, "public", "geo", "acs.geojson"), encoding="utf-8") as f:
            g = json.load(f)
        self.poly = {f["properties"]["ac_no"]: shape(f["geometry"]) for f in g["features"] if f["properties"]["ac_no"] in SEATS}
        self.cache = load_cache()
        self.last = 0.0
        self.new = 0

    def search(self, ac, q):
        key = f"{ac}|{q.lower()}"
        if key in self.cache:
            return self.cache[key]
        minx, miny, maxx, maxy = self.poly[ac].buffer(0.01).bounds
        params = {"q": q + (", Hyderabad" if ac >= 57 else (", " + DIST.get(ac, "")) if ac in DIST else ""),
                  "format": "jsonv2", "limit": 5, "countrycodes": "in", "bounded": 1,
                  "viewbox": f"{minx},{maxy},{maxx},{miny}", "addressdetails": 0}
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params)
        res = None
        for i in range(4):
            wait = 1.1 - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    res = json.loads(r.read())
                break
            except Exception as e:  # noqa: BLE001
                print(f"  ! {q}: {e}", file=sys.stderr, flush=True)
                time.sleep(10 * (i + 1))
        if res is None:
            return None  # not cached -> retried next run
        slim = [{"lat": float(r["lat"]), "lon": float(r["lon"]), "cat": r.get("category") or r.get("class"),
                 "type": r.get("type"), "name": r.get("name") or "", "display": (r.get("display_name") or "")[:140]} for r in res]
        self.cache[key] = slim
        self.new += 1
        if self.new % 25 == 0:
            save_cache(self.cache)
        return slim

    def accept(self, ac, results, building=False):
        if not results:
            return None
        zone = self.poly[ac].buffer(0.006)
        for r in results:
            if not zone.contains(Point(r["lon"], r["lat"])):
                continue
            if building and r["cat"] not in ("amenity", "building", "office", "leisure", "tourism", "landuse", "historic"):
                continue
            return r
        return None


# ---------------------------------------------------------------- offline gazetteer from Overpass
SUFFIX = [(r"(pall[iey]|palle|palem|palli|pally|pli|ply)$", "pl"), (r"(peta|pet|pate|pete)$", "pt"),
          (r"(gudem|gudam|guda|gudaa)$", "gd"), (r"(nagar|nager|ngr)$", "ngr"), (r"(colony|colany)$", "cln"),
          (r"(puram|pur|pura|poor|pore)$", "pr"), (r"(bagh|bag)$", "bg"), (r"(abad|bad)$", "bd"),
          (r"(gunj|ganj)$", "gj"), (r"(thanda|tanda)$", "td"), (r"(wada|vada)$", "vd"), (r"(basti|busti)$", "bs")]


def key(name):
    s = re.sub(r"[^a-z ]", "", (name or "").lower())
    s = re.sub(r"\b(village|colony area|area|road|x roads|main road|the)\b", " ", s)
    s = s.replace(" ", "")
    if not s:
        return ""
    for rx, rep in SUFFIX:
        s2 = re.sub(rx, rep, s)
        if s2 != s:
            s = s2
            break
    s = s.replace("th", "t").replace("kh", "k").replace("sh", "s").replace("dh", "d").replace("bh", "b").replace("w", "v").replace("z", "j")
    s = re.sub(r"(.)\1+", r"\1", s)
    head, tail = s[0], re.sub(r"[aeiouy]", "", s[1:])
    return head + tail


def fetch_osm(ac, bounds):
    os.makedirs(OSM_DIR, exist_ok=True)
    path = os.path.join(OSM_DIR, f"{ac}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    x0, y0, x1, y1 = bounds
    bb = f"{y0},{x0},{y1},{x1}"
    q = (f'[out:json][timeout:150];(nwr["place"]({bb});'
         f'nwr["amenity"~"school|college|university|community_centre|townhall|library|kindergarten|public_building|'
         f'social_facility|marketplace"]["name"]({bb});nwr["office"="government"]["name"]({bb});'
         f'nwr["building"~"school|public|civic|government|college"]["name"]({bb}););out center tags;')
    for i in range(4):
        try:
            req = urllib.request.Request(OVERPASS, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=200) as r:
                d = json.loads(r.read())
            break
        except Exception as e:  # noqa: BLE001
            print(f"  ! overpass {ac}: {e}", file=sys.stderr, flush=True)
            time.sleep(20 * (i + 1))
    else:
        return []
    out = []
    for e in d.get("elements", []):
        t = e.get("tags", {})
        lat = e.get("lat") or (e.get("center") or {}).get("lat")
        lon = e.get("lon") or (e.get("center") or {}).get("lon")
        if lat is None:
            continue
        kind = "place" if t.get("place") in PLACE_TYPES else ("building" if "place" not in t else None)
        if not kind:
            continue
        names = {t.get(k) for k in ("name", "name:en", "alt_name", "old_name", "official_name") if t.get(k)}
        names = {n for n in names if re.search(r"[A-Za-z]", n)}
        if names:
            out.append({"kind": kind, "type": t.get("place") or t.get("amenity") or t.get("office") or t.get("building"),
                        "names": sorted(names), "lat": round(lat, 6), "lon": round(lon, 6)})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    time.sleep(5)
    return out


class Gazetteer:
    def __init__(self, ac, entries, zone):
        self.places, self.buildings = {}, []
        for e in entries:
            if not zone.contains(Point(e["lon"], e["lat"])):
                continue
            if e["kind"] == "place":
                for n in e["names"]:
                    k = key(n)
                    if len(k) >= 3:
                        self.places.setdefault(k, e)
            else:
                toks = distinct_tokens(" ".join(e["names"]))
                if toks:
                    self.buildings.append((toks, e))
        self.pkeys = list(self.places)

    def place(self, name):
        k = key(name)
        if len(k) < 3:
            return None
        if k in self.places:
            return self.places[k]
        m = difflib.get_close_matches(k, self.pkeys, n=1, cutoff=0.86 if len(k) >= 6 else 0.95)
        return self.places[m[0]] if m else None

    def building(self, text, near=None):
        toks = distinct_tokens(text)
        if not toks:
            return None
        best, bscore = None, 0.0
        for bt, e in self.buildings:
            common = toks & bt
            if not common:
                continue
            score = len(common) / max(len(toks), len(bt))
            if near is not None:
                d = math.hypot(e["lon"] - near[0], e["lat"] - near[1])
                if d > 0.02:      # > ~2 km from the matched locality: different place with a similar name
                    continue
                score += 0.2
            if score > bscore:
                best, bscore = e, score
        return best if bscore >= 0.6 else None


def distinct_tokens(text):
    t = BW.sub(" ", HOUSE_NO.sub(" ", text or ""))
    return {key(w) for w in re.findall(r"[A-Za-z]{4,}", t) if w.lower() not in GENERIC and w.lower() not in
            {"techno", "concept", "international", "public", "convent", "grammar", "memorial", "academy", "institute",
             "national", "global", "little", "flower", "flowers", "children", "kids", "talent", "brilliant", "modern"}}


def booths(ac):
    with open(os.path.join(APP, "public", "data", "constituencies", f"{ac}.json"), encoding="utf-8") as f:
        return json.load(f)["booths"]


def gazetteers(g):
    out = {}
    for ac in SEATS:
        zone = g.poly[ac].buffer(0.006)
        out[ac] = Gazetteer(ac, fetch_osm(ac, g.poly[ac].buffer(0.01).bounds), zone)
    return out


def resolve(g, gz, ac, b, online):
    """best (point, precision, matched_text) for one booth; online=True allows new Nominatim requests"""
    building, loc, area = booth_queries(b)
    look = g.search if online else (lambda a, q: g.cache.get(f"{a}|{q.lower()}"))
    locpt = None
    for q in loc:
        e = gz.place(q)
        if e:
            locpt = ({"lon": e["lon"], "lat": e["lat"], "display": e["names"][0] + " (OSM " + e["type"] + ")"}, q)
            break
    if not locpt:
        for q in loc:
            r = g.accept(ac, look(ac, q))
            if r:
                locpt = (r, q)
                break
    # building: the station's own building (school / hall) by its distinctive name
    for text in [building, re.sub(r"^\s*\d+\s*-\s*", "", b.get("polling_station_name") or "")]:
        if not text:
            continue
        e = gz.building(text, near=(locpt[0]["lon"], locpt[0]["lat"]) if locpt else None)
        if e:
            return {"lon": e["lon"], "lat": e["lat"], "display": e["names"][0] + " (OSM " + str(e["type"]) + ")"}, "building", text
    if locpt:
        return locpt[0], "locality", locpt[1]
    for q in area:
        e = gz.place(q)
        if e:
            return {"lon": e["lon"], "lat": e["lat"], "display": e["names"][0] + " (OSM " + e["type"] + ")"}, "area", q
        r = g.accept(ac, look(ac, q))
        if r:
            return r, "area", q
    return None, "seat", ""


def run_queries(g, gz, max_new):
    """Nominatim only for booths the offline gazetteer could not place"""
    for ac in SEATS:
        for b in booths(ac):
            if max_new and g.new >= max_new:
                save_cache(g.cache)
                return
            resolve(g, gz[ac], ac, b, online=True)
        save_cache(g.cache)
        print(f"seat {ac}: cache {len(g.cache)} (new {g.new})", flush=True)


def spiral(lon, lat, k):
    if k == 0:
        return lon, lat
    r = 0.00035 * math.sqrt(k)        # ~40 m per ring step
    a = k * 2.39996                   # golden angle
    return lon + r * math.cos(a) / math.cos(math.radians(lat)), lat + r * math.sin(a)


def assemble(g, gz):
    os.makedirs(OUT, exist_ok=True)
    summary = {"building": 0, "locality": 0, "area": 0, "seat": 0}
    per_seat = {}
    for ac in SEATS:
        rp = g.poly[ac].representative_point()
        pts, used = [], {}
        cnt = {"building": 0, "locality": 0, "area": 0, "seat": 0}
        for b in booths(ac):
            hit, prec, via = resolve(g, gz[ac], ac, b, online=False)
            lon, lat = (hit["lon"], hit["lat"]) if hit else (rp.x, rp.y)
            k0 = (round(lon, 5), round(lat, 5))
            k = used.get(k0, 0)
            used[k0] = k + 1
            lon2, lat2 = spiral(lon, lat, k)
            pts.append({"part_no": b["part_no"], "lon": round(lon2, 5), "lat": round(lat2, 5), "precision": prec,
                        "matched": via, "osm": (hit or {}).get("display", "")[:90]})
            cnt[prec] += 1
        for k, v in cnt.items():
            summary[k] += v
        per_seat[str(ac)] = cnt
        doc = {"ac_no": ac, "count": len(pts), "precision": cnt,
               "source": "Polling-station name/address from the roll cover, matched to OpenStreetMap places and buildings (Overpass) "
                         "with Nominatim as fallback (data (c) OpenStreetMap contributors, ODbL). Approximate positions.",
               "points": pts}
        with open(os.path.join(OUT, f"{ac}.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    idx = {"seats": per_seat, "total": summary, "booths": sum(summary.values()),
           "generated_at": time.strftime("%Y-%m-%dT%H:%M%z"),
           "method": __doc__.split("Usage:")[0].strip()}
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary), sum(summary.values()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all", choices=["osm", "nominatim", "assemble", "all", "count"])
    ap.add_argument("--max", type=int, default=0, help="stop after N new requests")
    a = ap.parse_args()
    g = Geo()
    if a.stage == "count":
        L, B = set(), set()
        for ac in SEATS:
            for b in booths(ac):
                bq, loc, area = booth_queries(b)
                L.update((ac, q.lower()) for q in loc + area)
                if bq:
                    B.add((ac, bq.lower()))
        print("unique locality/area queries", len(L), "building queries", len(B), "cached", len(g.cache))
        return
    gz = gazetteers(g)
    if a.stage == "osm":
        print({ac: (len(z.places), len(z.buildings)) for ac, z in gz.items()})
        return
    if a.stage in ("nominatim", "all"):
        run_queries(g, gz, a.max)
    save_cache(g.cache)
    if a.stage in ("assemble", "all", "nominatim"):
        assemble(g, gz)


if __name__ == "__main__":
    main()
