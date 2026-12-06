#!/usr/bin/env python3
"""Phase 3 — Talking Points engine (offline, deterministic, rule/template based, stdlib only).

Reads only the published data files and writes:
  public/data/talking_points/state.json
  public/data/talking_points/<ac_no>.json   (one per seat with roll data; booth worker cards inside)

Rules:
- Every fact and number comes from public/data (issues, promises, ventures, jobs, state, constituencies).
  A number check rejects any generated sentence containing a number that is not present in the data
  (or one of a few template constants such as age bands and roadmap horizons).
- Roadmap / proposed-solution items are the aspirant's proposals and are always marked proposal=true.
- Audience variants use demographics only (age, gender, farm seats). No caste / religion / community.
- Aggregates only: booth cards use booth-level totals; the shared privacy guard runs on every file.
Run after pipeline/news_weekly.py:  python3 pipeline/build_talking_points.py
"""
import json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from privacy import dump  # noqa: E402
import tp_i18n as I  # noqa: E402

ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "public", "data")
OUT = os.path.join(DATA, "talking_points")

OLD_CITY = {"CHARMINAR", "CHANDRAYANGUTTA", "YAKUTPURA", "BAHADURPURA", "KARWAN", "MALAKPET", "GOSHAMAHAL", "NAMPALLY"}
FARM_DISTRICTS = {"Mancherial"}
TEMPLATE_CONSTANTS = {18, 22, 35, 59, 60, 100, 365, 1000, 2023, 2025, 10}


def load(p, default=None):
    fp = os.path.join(DATA, p)
    if not os.path.exists(fp):
        return default
    with open(fp, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- number guard
NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _norm(tok):
    try:
        return round(float(tok.replace(",", "")), 2)
    except ValueError:
        return None


ALLOWED = set(TEMPLATE_CONSTANTS)


def _harvest(o):
    if isinstance(o, bool) or o is None:
        return
    if isinstance(o, (int, float)):
        ALLOWED.add(round(float(o), 2))
        return
    if isinstance(o, str):
        for t in NUM_RE.findall(o):
            v = _norm(t)
            if v is not None:
                ALLOWED.add(v)
        for t in re.findall(r"\d+", o):  # date parts like 2026-12-06 -> 6
            ALLOWED.add(float(int(t)))
        return
    if isinstance(o, dict):
        for v in o.values():
            _harvest(v)
    elif isinstance(o, list):
        for v in o:
            _harvest(v)


def allow(x):
    v = _norm(str(x))
    if v is not None:
        ALLOWED.add(v)
    return x


def check_numbers(obj, path="$"):
    """Every number in every generated text must exist in the data (or be a registered derived value)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("sources", "headlines", "url", "values", "v", "rules"):
                continue
            check_numbers(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            check_numbers(v, f"{path}[{i}]")
    elif isinstance(obj, str) and not obj.startswith("http"):
        for t in NUM_RE.findall(re.sub(r"\{[a-z_]+\}", "", obj)):
            v = _norm(t)
            if v is not None and v not in ALLOWED:
                raise SystemExit(f"NUMBER CHECK FAILED: '{t}' at {path} is not in the data: {obj[:160]}")


# ---------------------------------------------------------------- formatting
def ind(n):
    """Indian digit grouping: 185000 -> 1,85,000; keeps decimals."""
    if n is None:
        return "—"
    neg = n < 0
    n = abs(n)
    if isinstance(n, float) and not n.is_integer():
        whole, frac = f"{n:.2f}".split(".")
        frac = "." + frac.rstrip("0")
    else:
        whole, frac = str(int(round(n))), ""
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    allow(n)
    return ("-" if neg else "") + whole + frac


def pct(x):
    s = f"{x * 100:.1f}"
    allow(s)
    return s + "%"


def fdate(iso, lang="en"):
    if not iso:
        return {"en": "undated", "te": "తేదీ లేదు", "hi": "तारीख़ नहीं"}[lang]
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", iso)
    if not m:
        return iso
    y, mo, d = int(m.group(1)), int(m.group(2)), m.group(3)
    mon = I.MONTH[lang][mo - 1]
    return f"{int(d)} {mon} {y}" if d else f"{mon} {y}"


def tsuf(word, suffix):
    """Attach a Telugu case suffix; a ZWNJ keeps a final virama visible (జూబ్లీహిల్స్‌లో, not a conjunct)."""
    return word + ("\u200c" if word.endswith("\u0c4d") else "") + suffix


def L(en, te, hi):
    return {"en": en, "te": te, "hi": hi}


def seat_name(ac, name_en):
    te, hi = I.SEAT.get(ac, (None, None))
    return L(name_en, te or name_en, hi or name_en)


def tc(s):
    return re.sub(r"\b\w", lambda m: m.group(0).upper(), s.lower()).replace("Cantt", "Cantonment")


def status_l(st):
    e, t, h = I.STATUS.get(st, (st, st, st))
    return L(e, t, h)


def cat_l(c):
    e, t, h = I.CAT.get(c, (c, c, c))
    return L(e, t, h)


def src(s):
    if not s:
        return None
    o = {k: s.get(k) for k in ("title", "url", "publisher", "date") if s.get(k) is not None}
    if s.get("accessed"):
        o["accessed"] = s["accessed"]
    return o


def srcs(lst, n=3):
    out = []
    seen = set()
    for s in lst or []:
        if not s or s.get("url") in seen:
            continue
        seen.add(s.get("url"))
        out.append(src(s))
        if len(out) >= n:
            break
    return out


def first_sentence(t):
    if not t:
        return ""
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    return (m.group(1) if m else t).strip()


def is_opinion(s):
    p = (s.get("publisher") or "").lower()
    return bool(re.search(r"\bopinion\b|analysis|editorial|column", p))


def is_partisan(s):
    t = f"{s.get('publisher') or ''} {s.get('title') or ''}".lower()
    return bool(re.search(r"aligned|party organ|mouthpiece|partisan", t))


# ---------------------------------------------------------------- data
state = load("state.json")
issues = load("issues/latest.json", {}) or {}
prom = load("promises.json", {}) or {}
vent = load("ventures.json", {}) or {}
jobs = load("jobs.json", {}) or {}
for d in (state, issues, prom, vent, jobs):
    _harvest(d)

ITEMS = {}
for p in prom.get("promises", []):
    ITEMS[p["id"]] = dict(p, kind="promise")
for p in prom.get("local_items", []):
    ITEMS[p["id"]] = dict(p, kind="local", text=p.get("title"))


def item_label(iid):
    """(en, te, hi) short label; Telugu/Hindi only if every number in it appears in the English source."""
    it = ITEMS[iid]
    src_text = (it.get("text") or "") + " " + (it.get("title") or "") + " " + json.dumps(it.get("delivery", {}), ensure_ascii=False)
    src_nums = {_norm(t) for t in NUM_RE.findall(src_text)}
    if iid in I.ITEM:
        en, te, hi = I.ITEM[iid]
        ok = all(_norm(t) in src_nums for lab in (en, te, hi) for t in NUM_RE.findall(lab))
        if ok:
            return L(en, te, hi)
        print(f"warn: translation for {iid} no longer matches its source numbers; using English", file=sys.stderr)
    t = it.get("text") or it.get("title")
    return L(t, t, t)


def status_of(iid):
    return (ITEMS[iid].get("delivery") or {}).get("status")


def checked_of(iid):
    return (ITEMS[iid].get("delivery") or {}).get("last_checked") or prom.get("generated_at")


def ev_sources(iid, n=3):
    it = ITEMS[iid]
    return srcs((it.get("delivery") or {}).get("evidence_sources") or it.get("sources"), n)


MUSI = next((c for c in vent.get("case_studies", []) if c.get("id") == "musi-river"), None)
MUSI_SEATS = {}
if MUSI:
    basis = {s["ac_no"]: s for s in (MUSI.get("affected_constituencies_basis") or {}).get("seats", [])}
    for a in MUSI.get("affected_constituencies", []):
        MUSI_SEATS[a] = basis.get(a, {"ac_no": a})

JOB_SEATS = {s["ac_no"]: s for s in jobs.get("seats", [])}
PLFS_SRC = next((s for s in jobs.get("sources", []) if s.get("id") == "plfs-2025"), None)
PLFS_SRC = src({"title": PLFS_SRC["title"], "url": PLFS_SRC["url"], "publisher": PLFS_SRC["publisher"], "date": None, "accessed": None}) if PLFS_SRC else None
if PLFS_SRC is not None:
    PLFS_SRC["date"] = "2026-05"  # revised file date as given in jobs.json ("revised file 29 May 2026")

CAT2PROM = {"water": ["water"], "roads": ["roads/connectivity"], "housing": ["housing"], "jobs": ["jobs"], "health": ["health"],
            "education": ["education"], "power": ["power"], "drainage": ["urban", "water"], "garbage": ["urban"],
            "farmers": ["farmers"], "welfare": ["welfare", "women"], "musi": ["urban"]}
GAP_RANK = {"not_started": 0, "stalled": 1, "partial": 2, "in_progress": 3}
CAT_ORDER = [c["id"] for c in issues.get("categories", [])]


# ---------------------------------------------------------------- issues
def top_issue(block, state_block=None):
    cats = [c for c in (block or {}).get("categories", []) if c["id"] != "other" and c.get("n", 0) > 0]
    cats.sort(key=lambda c: (-c["n"], -(c.get("change") or 0), CAT_ORDER.index(c["id"]) if c["id"] in CAT_ORDER else 99))
    if cats:
        return cats[0], False
    if state_block:
        c, _ = top_issue(state_block)
        return c, True
    return None, True


def headlines_for(block, cat, n=3):
    out = []
    for h in (block or {}).get("headlines", []):
        if cat in (h.get("cats") or []):
            out.append({k: h.get(k) for k in ("title", "url", "source", "date", "lang")})
            if len(out) >= n:
                break
    return out


def change_l(c):
    ch = c.get("change")
    if ch is None or c.get("prev_n_gn") is None:
        return L("no comparable count for last week", "గత వారం పోలిక లేదు", "पिछले हफ़्ते से तुलना नहीं")
    if ch > 0:
        return L(f"up {ind(ch)} on last week", f"గత వారంతో పోలిస్తే {ind(ch)} ఎక్కువ", f"पिछले हफ़्ते से {ind(ch)} ज़्यादा")
    if ch < 0:
        return L(f"down {ind(-ch)} on last week", f"గత వారంతో పోలిస్తే {ind(-ch)} తక్కువ", f"पिछले हफ़्ते से {ind(-ch)} कम")
    return L("the same as last week", "గత వారం అంతే", "पिछले हफ़्ते जितनी")


# ---------------------------------------------------------------- point builders
def promise_point(iid, mode="gap"):
    lab, st = item_label(iid), status_of(iid)
    stl, d = status_l(st), checked_of(iid)
    ev = first_sentence((ITEMS[iid].get("delivery") or {}).get("evidence_summary"))
    if mode == "credit":
        text = L(f"Credit where it is due: {lab['en']} is {stl['en']} (as of {fdate(d)}). {ev}",
                 f"ఇచ్చిన మాట నిలబెట్టినచోట ఒప్పుకుందాం: {lab['te']} – {stl['te']} ({fdate(d, 'te')} నాటికి).",
                 f"जो काम हुआ उसे मानें: {lab['hi']} – {stl['hi']} ({fdate(d, 'hi')} तक)।")
    else:
        text = L(f"In 2023 the ruling party's manifesto promised {lab['en']}. As of {fdate(d)}, it is {stl['en']}. {ev}",
                 f"2023లో అధికార పార్టీ మేనిఫెస్టోలో ఇచ్చిన హామీ: {lab['te']}. {fdate(d, 'te')} నాటికి ఇది {stl['te']}.",
                 f"2023 में सत्ताधारी पार्टी के घोषणापत्र में वादा था: {lab['hi']}। {fdate(d, 'hi')} तक यह {stl['hi']}।")
    pt = {"kind": "promise", "ref": iid, "status": st, "text": text, "sources": ev_sources(iid) + srcs(ITEMS[iid].get("sources"), 1)}
    pt["sources"] = srcs(pt["sources"], 4)
    if st == "unverified":
        pt["caution"] = L("Unverified — confirm locally before quoting.", "ధృవీకరణ కాలేదు – వాడే ముందు స్థానికంగా నిర్ధారించుకోండి.", "पुष्टि नहीं हुई – बोलने से पहले स्थानीय स्तर पर जाँच लें।")
    return pt


def local_point(iid, citywide=False):
    it = ITEMS[iid]
    lab, st = item_label(iid), status_of(iid)
    stl, d = status_l(st), checked_of(iid)
    ev = first_sentence((it.get("delivery") or {}).get("evidence_summary"))
    if st == "unverified":
        text = L(f"Reported local demand: {lab['en']}. Sources report this; delivery has not been verified. {ev}",
                 f"మన ప్రాంత డిమాండ్‌గా వార్తల్లో వచ్చింది: {lab['te']}. అమలు జరిగిందో లేదో ఇంకా ధృవీకరణ కాలేదు.",
                 f"हमारे इलाक़े की माँग के तौर पर ख़बरों में आया: {lab['hi']}। यह पूरा हुआ या नहीं, इसकी पुष्टि नहीं हुई।")
    elif citywide:
        text = L(f"For our city: {lab['en']} is {stl['en']} (as of {fdate(d)}). {ev}",
                 f"మన నగరం కోసం: {lab['te']} – {fdate(d, 'te')} నాటికి {stl['te']}.",
                 f"हमारे शहर के लिए: {lab['hi']} – {fdate(d, 'hi')} तक {stl['hi']}।")
    else:
        text = L(f"Right here in our area: {lab['en']} is {stl['en']} (as of {fdate(d)}). {ev}",
                 f"మన ప్రాంతంలోనే: {lab['te']} – {fdate(d, 'te')} నాటికి {stl['te']}.",
                 f"यहीं हमारे इलाक़े में: {lab['hi']} – {fdate(d, 'hi')} तक {stl['hi']}।")
    pt = {"kind": "local_project", "ref": iid, "status": st, "text": text, "sources": ev_sources(iid, 3), "owner": it.get("owner")}
    if st == "unverified" or "not verified" in (it.get("ac_basis") or "").lower():
        pt["caution"] = L("Seat link or delivery is not fully verified — confirm locally before quoting.",
                          "నియోజకవర్గ సంబంధం లేదా అమలు పూర్తిగా ధృవీకరణ కాలేదు – వాడే ముందు నిర్ధారించుకోండి.",
                          "सीट से संबंध या अमल की पूरी पुष्टि नहीं – बोलने से पहले जाँच लें।")
    if any(is_partisan(s) for s in pt["sources"] if s):
        pt["caution"] = L("Partisan source — needs a neutral source before you quote it.",
                          "పార్టీ అనుకూల మూలం – వాడే ముందు తటస్థ మూలం కావాలి.",
                          "पक्षपाती स्रोत – बोलने से पहले निष्पक्ष स्रोत चाहिए।")
    return pt


def jobs_point(ac, nm):
    js = JOB_SEATS.get(ac)
    if not js:
        return None
    n = js["est_jobseekers_youth_18_35"]
    lab = item_label("inc-2-lakh-jobs")
    stl = status_l(status_of("inc-2-lakh-jobs"))
    text = L(f"Our booth data estimates about {ind(n)} young people (18–35) in {nm['en']} are looking for work. "
             f"(Estimate: voter-roll counts × official PLFS 2025 state rates, not a survey.) The promise of {lab['en']} is {stl['en']}.",
             f"మన బూత్ గణాంకాల ప్రకారం {tsuf(nm['te'], 'లో')} సుమారు {ind(n)} మంది యువత (18–35 ఏళ్లు) ఉద్యోగం కోసం ఎదురుచూస్తున్నారని అంచనా. "
             f"(ఇది ఓటరు జాబితా × అధికారిక PLFS 2025 రేట్ల అంచనా మాత్రమే, సర్వే కాదు.) {lab['te']} హామీ – {stl['te']}.",
             f"हमारे बूथ आँकड़ों के मुताबिक़ {nm['hi']} में लगभग {ind(n)} नौजवान (18–35 साल) काम की तलाश में हैं। "
             f"(यह वोटर लिस्ट × सरकारी PLFS 2025 दरों का अंदाज़ा है, सर्वे नहीं।) {lab['hi']} का वादा – {stl['hi']}।")
    return {"kind": "jobs_estimate", "ref": "jobs", "estimate": True, "text": text,
            "sources": srcs([PLFS_SRC] + ev_sources("inc-2-lakh-jobs", 2), 3)}


def musi_facts():
    ph1 = next((c for c in MUSI.get("costs_reported", []) if c.get("label", "").startswith("Phase-1")), None)
    dem = next((d for d in MUSI.get("current_government_approach_details", []) if re.search(r"Demolitions began on", d.get("text", ""))), None)
    dem_date = None
    if dem:
        m = re.search(r"began on (\d{1,2}) (\w{3})\w* (\d{4})", dem["text"])
        if m:
            mo = I.MONTH["en"].index(m.group(2)[:3]) + 1
            dem_date = f"{m.group(3)}-{mo:02d}-{int(m.group(1)):02d}"
    return ph1, dem, dem_date


def musi_point(ac, nm):
    info = MUSI_SEATS[ac]
    ph1, dem, dem_date = musi_facts()
    adj = info.get("confidence") == "adjacent" or not info.get("river_km_in_ac")
    km = info.get("river_km_in_ac")
    where_en = f"runs right next to {nm['en']}" if adj else f"flows through {nm['en']} (about {km} km on our map)"
    where_te = f"మన {nm['te']} పక్కనుంచే ప్రవహిస్తోంది" if adj else f"మన {nm['te']} గుండా ప్రవహిస్తోంది (మ్యాప్ ప్రకారం సుమారు {km} కి.మీ.)"
    where_hi = f"हमारे {nm['hi']} के बिल्कुल पास से बहती है" if adj else f"हमारे {nm['hi']} से होकर बहती है (नक़्शे पर लगभग {km} किमी)"
    cost = ind(ph1["inr_crore"]) if ph1 else None
    en = f"The Musi {where_en}."
    te = f"మూసీ నది {where_te}."
    hi = f"मूसी नदी {where_hi}।"
    if ph1:
        en += f" The government's Riverfront Phase-1 has a sanction of ₹{cost} crore, excluding land acquisition"
        te += f" ప్రభుత్వ రివర్‌ఫ్రంట్ ఫేజ్-1కు భూసేకరణ కాకుండా ₹{cost} కోట్ల మంజూరు వచ్చింది"
        hi += f" सरकार के रिवरफ़्रंट फ़ेज़-1 को ज़मीन अधिग्रहण छोड़कर ₹{cost} करोड़ की मंज़ूरी मिली है"
    if dem_date:
        en += f", and demolitions of riverbed houses began on {fdate(dem_date)}."
        te += f"; {fdate(dem_date, 'te')} నుంచి నది గర్భంలోని ఇళ్ల కూల్చివేతలు మొదలయ్యాయి."
        hi += f"; {fdate(dem_date, 'hi')} से नदी तल के घर गिराने का काम शुरू हुआ।"
    pos = I.MUSI_POSITION
    if MUSI.get("our_position", "").startswith(pos[0]):
        en += f" Our position: {MUSI['our_position']}"
        te += f" మన వైఖరి: {pos[1]}"
        hi += f" हमारा मौक़िफ़: {pos[2]}"
    s = [ph1["source"] if ph1 else None, dem["source"] if dem else None] + [MUSI.get("affected_constituencies_basis", {}).get("source")]
    pt = {"kind": "musi", "ref": "musi-river", "text": L(en, te, hi), "sources": srcs([x for x in s if x], 3),
          "position_note": MUSI.get("our_position_source")}
    if info.get("confidence") in ("geometry-check", "adjacent"):
        pt["caution"] = L(f"Map link is approximate ({info.get('confidence')}): {info.get('note', '')}".strip(),
                          "మ్యాప్ సంబంధం సుమారుగా మాత్రమే – క్షేత్రస్థాయిలో నిర్ధారించుకోండి.",
                          "नक़्शे का संबंध अंदाज़न है – ज़मीन पर जाँच लें।")
    return pt


def musi_solution(ac):
    info = MUSI_SEATS.get(ac, {})
    note = (info.get("note") or "").lower()
    if re.search(r"demoli|court", note):
        want = "Rehabilitate people where they live"
    elif re.search(r"puranapul|bapughat|charminar|heritage|langar", note):
        want = "Heritage and tourism"
    else:
        want = "Sewage first"
    for s in MUSI.get("proposed_solutions", []):
        if s["text"].startswith(want):
            tr = next((t for t in I.MUSI_SOL if s["text"].startswith(t[0])), None)
            return s, tr
    s = MUSI["proposed_solutions"][0]
    return s, next((t for t in I.MUSI_SOL if s["text"].startswith(t[0])), None)


def horizon_days(h):
    if isinstance(h, int):
        return h
    m = re.match(r"(\d+)", str(h or ""))
    return int(m.group(1)) if m else None


def cost_l(cost):
    """cost: roadmap cost dict {inr_crore,text,basis,source} or venture string."""
    if isinstance(cost, dict) and cost.get("inr_crore") is not None:
        c = ind(cost["inr_crore"])
        b = cost.get("basis")
        return L(f"₹{c} crore" + (f" ({b})" if b else ""),
                 f"₹{c} కోట్లు (ప్రభుత్వ అంచనా; మిగిలిన ఖర్చు కాదు)",
                 f"₹{c} करोड़ (सरकारी अनुमान; बाक़ी लागत नहीं)")
    return L("Cost: internal review needed", "ఖర్చు: అంతర్గత సమీక్ష అవసరం", "लागत: आंतरिक समीक्षा ज़रूरी")


VERB = {  # status -> (en, te, hi) action for a local project
    "not_started": ("get {x} sanctioned and started", "{x} మంజూరు చేయించి పనులు మొదలుపెడతాం", "{x} को मंज़ूरी दिलाकर काम शुरू करेंगे"),
    "stalled": ("restart and finish {x}", "{x} మళ్లీ ప్రారంభించి పూర్తి చేస్తాం", "{x} को दोबारा शुरू करके पूरा करेंगे"),
    "in_progress": ("finish {x}", "{x} పూర్తి చేస్తాం", "{x} पूरा करेंगे"),
    "partial": ("deliver {x} in full", "{x} పూర్తిగా అమలు చేస్తాం", "{x} पूरी तरह लागू करेंगे"),
    "unverified": ("verify on the ground and act on {x}", "{x}పై క్షేత్రస్థాయిలో పరిశీలించి చర్యలు తీసుకుంటాం", "{x} की ज़मीनी जाँच करके क़दम उठाएँगे"),
}
PROMISE_VERB = ("implement {x}", "{x} అమలు చేస్తాం", "{x} लागू करेंगे")


def commitment_from_item(iid):
    it = ITEMS[iid]
    rm = it.get("roadmap")
    if not rm:
        return None
    h = horizon_days(rm.get("horizon_days"))
    allow(h)
    lab = item_label(iid)
    v = VERB.get(status_of(iid)) if it["kind"] == "local" else None
    v = v or (PROMISE_VERB if it["kind"] == "promise" and status_of(iid) == "not_started" else VERB.get(status_of(iid), PROMISE_VERB))
    cl = cost_l(rm.get("cost"))
    text = L(f"Our commitment (proposal): within {h} days, we will {v[0].format(x=lab['en'])}. {cl['en']}.",
             f"మా హామీ (ప్రతిపాదన): {h} రోజుల్లో {v[1].format(x=lab['te'])}. {cl['te']}.",
             f"हमारा वादा (प्रस्ताव): {h} दिनों में {v[2].format(x=lab['hi'])}। {cl['hi']}।")
    c = rm.get("cost") or {}
    return {"kind": "roadmap", "ref": iid, "proposal": True, "label": rm.get("label"), "horizon_days": h,
            "cost": {"inr_crore": c.get("inr_crore"), "text": c.get("text") or "Cost: internal review needed", "basis": c.get("basis")},
            "rationale_en": rm.get("rationale"), "text": text, "sources": srcs([c.get("source")] if c.get("source") else ev_sources(iid, 2), 2)}


def commitment_musi(ac):
    s, tr = musi_solution(ac)
    h = horizon_days(s.get("horizon"))
    allow(h)
    te = tr[1] if tr else s["text"]
    hi = tr[2] if tr else s["text"]
    text = L(f"Our commitment (proposal), within {h} days — {s['text']}", f"మా హామీ (ప్రతిపాదన), {h} రోజుల్లో – {te}",
             f"हमारा वादा (प्रस्ताव), {h} दिनों में – {hi}")
    cl = cost_l(None)
    return {"kind": "musi_proposal", "ref": "musi-river", "proposal": True, "label": s.get("label"), "horizon_days": h,
            "cost": {"inr_crore": None, "text": s.get("cost") or cl["en"], "basis": None},
            "text": {k: v + f" {cl[k]}." for k, v in text.items()}, "sources": srcs([s.get("source")] if s.get("source") else [], 1)}


# ---------------------------------------------------------------- per-seat selections
def seat_local_items(ac, district):
    out = []
    for iid, it in ITEMS.items():
        if it["kind"] != "local":
            continue
        if ac in (it.get("ac_nos") or []):
            out.append((iid, False))
        elif not it.get("ac_nos") and district in (it.get("districts") or []):
            out.append((iid, True))
    return out


LOCAL_RANK = {"stalled": 0, "not_started": 1, "in_progress": 2, "unverified": 3, "partial": 2}


def pick_gaps(issue_id, c, st):
    cats = CAT2PROM.get(issue_id, [])
    cands = [i for i, it in ITEMS.items() if it["kind"] == "promise" and it.get("party") == "INC" and status_of(i) in GAP_RANK]
    match = sorted([i for i in cands if ITEMS[i]["category"] in cats], key=lambda i: GAP_RANK[status_of(i)])
    # demographic default order (age/gender/farm only)
    if c["district"] in FARM_DISTRICTS:
        default = ["inc-rythu-bharosa-15000", "inc-crop-insurance", "inc-mahalakshmi-2500"]
    elif c["senior_share"] > st["senior_share"]:
        default = ["inc-cheyutha-4000", "inc-mahalakshmi-2500", "inc-unemployment-allowance"]
    elif c["youth_share"] > st["youth_share"]:
        default = ["inc-unemployment-allowance", "inc-mahalakshmi-2500", "inc-cheyutha-4000"]
    else:
        default = ["inc-mahalakshmi-2500", "inc-cheyutha-4000", "inc-unemployment-allowance"]
    out = []
    for i in match + [d for d in default if d in ITEMS]:
        if i not in out:
            out.append(i)
    return out


def build_seat(cs, cfull):
    ac = cs["ac_no"]
    old_city = cs["name"] in OLD_CITY
    nm = seat_name(ac, tc(cs["name"]))
    sblock = (issues.get("seats") or {}).get(str(ac))
    issue, fallback = top_issue(sblock, issues.get("state"))
    langs = ["en", "te"] + (["hi"] if old_city else [])

    # opening
    opening = None
    if issue:
        il = cat_l(issue["id"])
        ch = change_l(issue)
        n = ind(issue["n"])
        if not fallback:
            txt = L(f"Friends of {nm['en']}! This week, {il['en']} was the most reported local issue in our seat: {n} news reports, {ch['en']}.",
                    f"{nm['te']} సోదర సోదరీమణులారా! ఈ వారం మన నియోజకవర్గం నుంచి ఎక్కువగా వార్తల్లో నిలిచిన సమస్య {il['te']}: మొత్తం {n} వార్తలు, {ch['te']}.",
                    f"{nm['hi']} के भाइयो और बहनो! इस हफ़्ते हमारे इलाक़े से सबसे ज़्यादा ख़बरें {il['hi']} पर आईं: कुल {n} ख़बरें, {ch['hi']}।")
            heads = headlines_for(sblock, issue["id"])
        else:
            txt = L(f"Friends of {nm['en']}! Across Telangana this week, {il['en']} led the news: {n} reports, {ch['en']}.",
                    f"{nm['te']} సోదర సోదరీమణులారా! ఈ వారం రాష్ట్రవ్యాప్తంగా ఎక్కువగా వార్తల్లో నిలిచిన సమస్య {il['te']}: {n} వార్తలు, {ch['te']}.",
                    f"{nm['hi']} के भाइयो और बहनो! इस हफ़्ते पूरे तेलंगाना में सबसे ज़्यादा ख़बरें {il['hi']} पर आईं: {n} ख़बरें, {ch['hi']}।")
            heads = headlines_for(issues.get("state"), issue["id"])
        opening = {"issue": issue["id"], "issue_label": il, "n": issue["n"], "change": issue.get("change"), "scope": "state" if fallback else "seat",
                   "text": txt, "headlines": heads}

    # points
    locals_ = sorted(seat_local_items(ac, cs["district"]), key=lambda x: (x[1], LOCAL_RANK.get(status_of(x[0]), 9)))
    musi_here = MUSI and ac in MUSI_SEATS
    pending_locals = [x for x in locals_ if status_of(x[0]) != "delivered" and not (musi_here and x[0] == "loc-musi-phase1")]
    gaps = pick_gaps(issue["id"] if issue else None, cs, state)
    pts = []
    local_used = None
    if pending_locals:
        local_used = pending_locals[0]
        pts.append(local_point(*local_used))
    pts.append(promise_point(gaps[0]))
    if musi_here:
        pts.append(musi_point(ac, nm))
    jp = jobs_point(ac, nm)
    if jp:
        pts.append(jp)
    gi = 1
    while len(pts) < 3 and gi < len(gaps):
        pts.append(promise_point(gaps[gi]))
        gi += 1
    pts = pts[:3]

    # commitment
    commit = None
    if local_used and ITEMS[local_used[0]].get("roadmap"):
        commit = commitment_from_item(local_used[0])
    if not commit and musi_here:
        commit = commitment_musi(ac)
    if not commit:
        for g in gaps:
            commit = commitment_from_item(g)
            if commit:
                break

    closing_en = f"Together, let us build a modern Golden Telangana — starting right here in {nm['en']}, one booth, one street, one promise at a time."
    closing_te = f"అందరం కలిసి ఆధునిక బంగారు తెలంగాణను నిర్మిద్దాం – ఇక్కడే, మన {nm['te']} నుంచే, ఒక్కో బూత్, ఒక్కో వీధి, ఒక్కో హామీతో."
    closing_hi = f"आइए मिलकर आधुनिक सुनहरा तेलंगाना बनाएँ – यहीं, हमारे {nm['hi']} से, हर बूथ, हर गली, हर वादे के साथ।"
    if musi_here:
        closing_en += " A clean Musi without demolition is part of that vision."
        closing_te += " ఇళ్లు కూల్చకుండా శుభ్రమైన మూసీ ఆ కలలో భాగం."
        closing_hi += " बिना घर गिराए साफ़ मूसी उसी सपने का हिस्सा है।"
    speech = {"opening": opening, "points": pts, "commitment": commit, "closing": {"text": L(closing_en, closing_te, closing_hi)}}

    # audiences
    o = cs["ocr"]
    aud = {}
    yp = jobs_point(ac, nm)
    aud["youth"] = {
        "label": L("Youth & first-time voters", "యువత, తొలిసారి ఓటర్లు", "नौजवान और पहली बार के वोटर"),
        "hook": L(f"{nm['en']} has {ind(o['youth_18_35'])} voters aged 18–35 ({pct(cs['youth_share'])}) and {ind(o['age']['18-22'])} first-time voters aged 18–22 ({pct(cs['first_time_share'])}).",
                  f"{tsuf(nm['te'], 'లో')} 18–35 ఏళ్ల ఓటర్లు {ind(o['youth_18_35'])} మంది ({pct(cs['youth_share'])}), 18–22 ఏళ్ల తొలిసారి ఓటర్లు {ind(o['age']['18-22'])} మంది ({pct(cs['first_time_share'])}).",
                  f"{nm['hi']} में 18–35 साल के {ind(o['youth_18_35'])} वोटर ({pct(cs['youth_share'])}) और 18–22 साल के {ind(o['age']['18-22'])} पहली बार के वोटर ({pct(cs['first_time_share'])}) हैं।"),
        "points": [x for x in [yp, promise_point("inc-unemployment-allowance"), promise_point("inc-vidya-bharosa")] if x],
        "commitment": commitment_from_item("inc-unemployment-allowance"),
    }
    js = JOB_SEATS.get(ac, {})
    wpts = [promise_point("inc-mahalakshmi-2500"), promise_point("inc-mahalakshmi-bus", "credit"), promise_point("inc-mahalakshmi-lpg500")]
    if js.get("est_women_outside_labour_force_18_59") is not None:
        n = ind(js["est_women_outside_labour_force_18_59"])
        wpts.append({"kind": "jobs_estimate", "ref": "jobs", "estimate": True,
                     "text": L(f"An estimated {n} women aged 18–59 in {nm['en']} are outside the labour force (estimate from roll counts × PLFS 2025 rates) — self-help-group work and skills can open doors for them.",
                               f"{tsuf(nm['te'], 'లో')} 18–59 ఏళ్ల మహిళల్లో సుమారు {n} మంది ఉపాధి రంగానికి దూరంగా ఉన్నారని అంచనా (ఓటరు జాబితా × PLFS 2025 రేట్లు) – స్వయం సహాయక సంఘాల పని, నైపుణ్య శిక్షణతో వారికి అవకాశాలు తెరవొచ్చు.",
                               f"{nm['hi']} में 18–59 साल की लगभग {n} महिलाएँ रोज़गार से बाहर हैं (वोटर लिस्ट × PLFS 2025 दरों का अंदाज़ा) – सेल्फ़-हेल्प ग्रुप के काम और हुनर की ट्रेनिंग से उनके लिए रास्ते खुल सकते हैं।"),
                     "sources": srcs([PLFS_SRC], 1)})
    lo = next((c for c in (sblock or {}).get("categories", []) if c["id"] == "law_order"), None)
    if lo and lo.get("n"):
        wpts.append({"kind": "issue", "ref": "law_order",
                     "text": L(f"Safety: {ind(lo['n'])} law-and-order news reports from {nm['en']} this week.",
                               f"భద్రత: ఈ వారం {nm['te']} నుంచి శాంతిభద్రతలపై {ind(lo['n'])} వార్తలు వచ్చాయి.",
                               f"हिफ़ाज़त: इस हफ़्ते {nm['hi']} से क़ानून-व्यवस्था पर {ind(lo['n'])} ख़बरें आईं।"),
                     "headlines": headlines_for(sblock, "law_order", 2), "sources": []})
    aud["women"] = {
        "label": L("Women", "మహిళలు", "महिलाएँ"),
        "hook": L(f"{nm['en']} has {ind(o['female'])} women voters ({pct(cs['female_share'])}); {ind(o['women_18_59'])} of them are aged 18–59.",
                  f"{tsuf(nm['te'], 'లో')} మహిళా ఓటర్లు {ind(o['female'])} మంది ({pct(cs['female_share'])}); వారిలో 18–59 ఏళ్లవారు {ind(o['women_18_59'])} మంది.",
                  f"{nm['hi']} में {ind(o['female'])} महिला वोटर ({pct(cs['female_share'])}) हैं; इनमें 18–59 साल की {ind(o['women_18_59'])} हैं।"),
        "points": wpts, "commitment": commitment_from_item("inc-mahalakshmi-2500"),
    }
    spts = [promise_point("inc-cheyutha-4000"), promise_point("inc-aarogyasri-10l", "credit")]
    for iid, cw in locals_:
        if ITEMS[iid]["category"] == "health" and not cw:
            spts.append(local_point(iid))
    aud["seniors"] = {
        "label": L("Seniors (60+)", "వృద్ధులు (60+)", "बुज़ुर्ग (60+)"),
        "hook": L(f"{nm['en']} has {ind(o['age']['60+'])} voters aged 60 and over ({pct(cs['senior_share'])}).",
                  f"{tsuf(nm['te'], 'లో')} 60 ఏళ్లు పైబడిన ఓటర్లు {ind(o['age']['60+'])} మంది ({pct(cs['senior_share'])}).",
                  f"{nm['hi']} में 60 साल से ऊपर के {ind(o['age']['60+'])} वोटर ({pct(cs['senior_share'])}) हैं।"),
        "points": spts, "commitment": commitment_from_item("inc-cheyutha-4000"),
    }
    if cs["district"] in FARM_DISTRICTS:
        fpts = [promise_point("inc-rythu-bharosa-15000"), promise_point("inc-crop-insurance"), promise_point("inc-paddy-bonus-500"),
                promise_point("inc-crop-loan-waiver", "credit")]
        for iid, cw in locals_:
            if ITEMS[iid]["category"] in ("farmers", "water") and not cw:
                fpts.append(local_point(iid))
        aud["farmers"] = {
            "label": L("Farmers", "రైతులు", "किसान"),
            "hook": L(f"For farm families in {nm['en']}:", f"{nm['te']} రైతు కుటుంబాల కోసం:", f"{nm['hi']} के किसान परिवारों के लिए:"),
            "points": fpts, "commitment": commitment_from_item("inc-crop-insurance"),
        }

    # governance
    gov, opp, ack = [], [], []
    ACTION = {
        "in_progress": L("publish a dated completion schedule and monthly site progress", "పూర్తయ్యే తేదీ, నెలవారీ పనుల పురోగతిని ప్రకటించాలి", "पूरा होने की तारीख़ और हर महीने की प्रगति सार्वजनिक करें"),
        "stalled": L("announce a revised, funded timeline and clear the blocker the sources report", "నిధులతో కూడిన కొత్త గడువు ప్రకటించి, అడ్డంకిని తొలగించాలి", "बजट के साथ नई समय-सीमा घोषित करें और रुकावट दूर करें"),
        "not_started": L("announce the sanction and a start date", "మంజూరు, పనులు మొదలయ్యే తేదీ ప్రకటించాలి", "मंज़ूरी और काम शुरू होने की तारीख़ घोषित करें"),
        "partial": L("close the gap to the promised level, or explain the shortfall publicly", "హామీ ఇచ్చిన స్థాయికి చేర్చాలి, లేదా లోటును బహిరంగంగా వివరించాలి", "वादे के स्तर तक पहुँचाएँ, या कमी की वजह खुलकर बताएँ"),
        "unverified": L("verify the status locally and publish it", "స్థితిని స్థానికంగా ధృవీకరించి ప్రకటించాలి", "स्थिति की स्थानीय जाँच करके सार्वजनिक करें"),
    }

    def gov_item(iid, citywide=False):
        st, lab, d = status_of(iid), item_label(iid), checked_of(iid)
        stl, a = status_l(st), ACTION.get(st)
        ev = first_sentence((ITEMS[iid].get("delivery") or {}).get("evidence_summary"))
        return {"ref": iid, "status": st, "scope": "city" if citywide else ("seat" if ITEMS[iid]["kind"] == "local" else "state"),
                "text": L(f"{lab['en'][0].upper() + lab['en'][1:]} — {stl['en']} (as of {fdate(d)}). Next step: {a['en']}. {ev}",
                          f"{lab['te']} – {stl['te']} ({fdate(d, 'te')} నాటికి). తదుపరి చర్య: {a['te']}.",
                          f"{lab['hi']} – {stl['hi']} ({fdate(d, 'hi')} तक)। अगला क़दम: {a['hi']}।"),
                "sources": ev_sources(iid, 3)}

    def opp_item(iid, citywide=False):
        st, lab, d = status_of(iid), item_label(iid), checked_of(iid)
        stl = status_l(st)
        ss = ev_sources(iid, 3)
        pubs = ", ".join(sorted({(s.get("publisher") or "").split(" (")[0] for s in ss if s and s.get("publisher")}))
        return {"ref": iid, "status": st, "scope": "city" if citywide else ("seat" if ITEMS[iid]["kind"] == "local" else "state"),
                "text": L(f"{'Ask for the completion timeline' if st == 'in_progress' else 'Highlight'}: {lab['en']} — {stl['en']} as of {fdate(d)}, according to {pubs or 'the cited sources'}.",
                          f"{'పూర్తయ్యే గడువు అడగండి' if st == 'in_progress' else 'ప్రస్తావించండి'}: {lab['te']} – {fdate(d, 'te')} నాటికి {stl['te']} ({pubs or 'మూలాల'} ప్రకారం).",
                          f"{'पूरा होने की समय-सीमा पूछें' if st == 'in_progress' else 'ज़िक्र करें'}: {lab['hi']} – {fdate(d, 'hi')} तक {stl['hi']} ({pubs or 'स्रोतों'} के मुताबिक़)।"),
                "sources": ss}

    for iid, cw in locals_:
        st = status_of(iid)
        if st == "delivered":
            ack.append(iid)
            continue
        gov.append(gov_item(iid, cw))
        if st in ("stalled", "not_started", "in_progress"):
            opp.append(opp_item(iid, cw))
    inc = [i for i, it in ITEMS.items() if it["kind"] == "promise" and it.get("party") == "INC" and (not it.get("ac_nos") or ac in it.get("ac_nos"))]
    if cs["district"] not in FARM_DISTRICTS:
        inc = [i for i in inc if not ITEMS[i].get("ac_nos")]
    for i in sorted(inc, key=lambda i: GAP_RANK.get(status_of(i), 9)):
        st = status_of(i)
        if st == "delivered":
            ack.append(i)
        elif st in ("partial", "in_progress"):
            gov.append(gov_item(i))
            opp.append(opp_item(i))
        elif st == "not_started":
            opp.append(opp_item(i))
            gov.append(gov_item(i))
        elif st == "unverified":
            gov.append(gov_item(i))
    governance = {
        "note": L("Neutral and factual: criticise delivery, not people. Attribute every claim to its source.",
                  "తటస్థంగా, వాస్తవాలతో: వ్యక్తులను కాదు, అమలును ప్రశ్నించండి. ప్రతి విషయానికీ మూలాన్ని చెప్పండి.",
                  "निष्पक्ष और तथ्य पर आधारित: लोगों पर नहीं, काम पर सवाल करें। हर बात का स्रोत बताएँ।"),
        "government": gov[:8], "opposition": opp[:8],
        "acknowledge": [{"ref": i, "status": "delivered", "text": promise_point(i, "credit")["text"] if ITEMS[i]["kind"] == "promise" else local_point(i)["text"],
                         "sources": ev_sources(i, 2)} for i in ack[:6]],
    }

    # do / don't
    used_sources = [s for p in pts for s in p.get("sources", []) if s]
    if commit:
        used_sources += [s for s in commit.get("sources", []) if s]
    for g in gov + opp:
        used_sources += [s for s in g["sources"] if s]
    dos, donts = [], []
    dos.append(L("Name the source and date whenever you quote a figure — every point below lists its links.",
                 "ఏ అంకె చెప్పినా మూలం, తేదీ చెప్పండి – ప్రతి అంశం కింద లింకులు ఉన్నాయి.",
                 "कोई भी आँकड़ा बोलें तो स्रोत और तारीख़ बताएँ – हर बिंदु के नीचे लिंक हैं।"))
    dos.append(L("Call roadmap items 'our proposal' — they are the aspirant's campaign roadmap, not government commitments.",
                 "రోడ్‌మ్యాప్ అంశాలను 'మా ప్రతిపాదన' అనే చెప్పండి – అవి ప్రభుత్వ హామీలు కావు.",
                 "रोडमैप की बातों को 'हमारा प्रस्ताव' कहें – ये सरकारी वादे नहीं हैं।"))
    if ack:
        labs = [item_label(i) for i in ack[:4]]
        dos.append(L("Acknowledge what was delivered (" + "; ".join(l["en"] for l in labs) + ") — denying it costs credibility.",
                     "అమలైనవాటిని ఒప్పుకోండి (" + "; ".join(l["te"] for l in labs) + ") – కాదంటే నమ్మకం పోతుంది.",
                     "जो लागू हुआ उसे मानें (" + "; ".join(l["hi"] for l in labs) + ") – इनकार करने से भरोसा घटता है।"))
    unv = sorted({i for i, _ in locals_ if status_of(i) == "unverified"} | {g["ref"] for g in gov if g["status"] == "unverified"})
    if unv:
        labs = [item_label(i) for i in unv]
        donts.append(L("Don't present these as fact — status unverified: " + "; ".join(l["en"] for l in labs) + ".",
                       "ఇవి వాస్తవాలుగా చెప్పకండి – ధృవీకరణ కాలేదు: " + "; ".join(l["te"] for l in labs) + ".",
                       "इन्हें पक्की बात की तरह न कहें – पुष्टि नहीं हुई: " + "; ".join(l["hi"] for l in labs) + "।"))
    op = sorted({s.get("publisher") for s in used_sources if is_opinion(s)})
    if op:
        donts.append(L("Don't quote opinion or analysis pieces as news — attribute them as opinion: " + "; ".join(op) + ".",
                       "అభిప్రాయ/విశ్లేషణ వ్యాసాలను వార్తలుగా చెప్పకండి – అభిప్రాయంగానే ప్రస్తావించండి: " + "; ".join(op) + ".",
                       "राय या विश्लेषण वाले लेखों को ख़बर की तरह न कहें – उन्हें राय बताकर ही कहें: " + "; ".join(op) + "।"))
    pa = sorted({s.get("publisher") for s in used_sources if is_partisan(s)})
    if pa:
        donts.append(L("Partisan outlet cited — find a neutral source before using: " + "; ".join(pa) + ".",
                       "పార్టీ అనుకూల పత్రిక – వాడే ముందు తటస్థ మూలం చూడండి: " + "; ".join(pa) + ".",
                       "पक्षपाती अख़बार – बोलने से पहले निष्पक्ष स्रोत देखें: " + "; ".join(pa) + "।"))
    donts.append(L("Don't add project costs together: they are usually the government's total estimates (not the remaining cost), and some overlap (e.g. a Metro phase total includes its corridors).",
                   "ప్రాజెక్టుల ఖర్చులను కలిపి చెప్పకండి: అవి సాధారణంగా ప్రభుత్వ మొత్తం అంచనాలు (మిగిలిన ఖర్చు కాదు), కొన్ని ఒకదానిలో ఒకటి కలిసి ఉంటాయి.",
                   "प्रोजेक्ट की लागतें जोड़कर न बताएँ: ये आम तौर पर सरकार के कुल अनुमान हैं (बाक़ी लागत नहीं), और कुछ एक-दूसरे में शामिल हैं।"))
    donts.append(L("Job-seeker numbers are estimates (roll counts × state PLFS rates), not a survey — always say 'estimated'; youth and 18–59 figures overlap, never add them.",
                   "నిరుద్యోగుల సంఖ్యలు అంచనాలు మాత్రమే (ఓటరు జాబితా × రాష్ట్ర PLFS రేట్లు), సర్వే కాదు – 'అంచనా' అనే చెప్పండి; యువత, 18–59 సంఖ్యలను కలపకండి.",
                   "बेरोज़गारों की गिनती अंदाज़ा है (वोटर लिस्ट × राज्य PLFS दरें), सर्वे नहीं – हमेशा 'अंदाज़न' कहें; नौजवान और 18–59 के आँकड़े न जोड़ें।"))
    donts.append(L("News counts measure media coverage, not public opinion; issue tags are keyword-based and some headlines are mis-tagged.",
                   "వార్తల సంఖ్య మీడియా కవరేజీ మాత్రమే, ప్రజాభిప్రాయం కాదు; అంశాల వర్గీకరణ కీవర్డ్‌ల ఆధారంగా జరిగింది, కొన్ని పొరపాటు కావచ్చు.",
                   "ख़बरों की गिनती मीडिया कवरेज है, जनता की राय नहीं; मसलों की छँटाई कीवर्ड से हुई है, कुछ ग़लत हो सकती हैं।"))
    if sblock and sblock.get("n", 0) < 10:
        nn = ind(sblock.get("n", 0))
        donts.append(L(f"Only {nn} news items for this seat this week — a thin signal; check with local workers before leading with it.",
                       f"ఈ వారం ఈ నియోజకవర్గం నుంచి {nn} వార్తలే – బలహీన సంకేతం; స్థానిక కార్యకర్తలతో నిర్ధారించుకోండి.",
                       f"इस हफ़्ते इस सीट से सिर्फ़ {nn} ख़बरें – कमज़ोर संकेत; स्थानीय कार्यकर्ताओं से पुष्टि करें।"))
    if fallback:
        donts.append(L("No seat-specific issue headlines this week — the opening uses the statewide top issue.",
                       "ఈ వారం ఈ నియోజకవర్గానికి ప్రత్యేక వార్తలు లేవు – ప్రారంభంలో రాష్ట్రస్థాయి అంశం వాడాం.",
                       "इस हफ़्ते इस सीट की अलग ख़बरें नहीं – शुरुआत में राज्य का मुख्य मसला लिया गया है।"))
    donts.append(L("House-number counts are approximate (many roll entries use placeholders such as '0').",
                   "ఇంటి నంబర్ల లెక్కలు సుమారుగా మాత్రమే (జాబితాలో చాలాచోట్ల '0' లాంటి నంబర్లు ఉన్నాయి).",
                   "मकान नंबरों की गिनती अंदाज़न है (लिस्ट में कई जगह '0' जैसे नंबर हैं)।"))
    donts.append(L("No caste, religion or community appeals, and no personal attacks — question delivery, not people.",
                   "కులం, మతం, వర్గం పేరుతో విజ్ఞప్తులు వద్దు; వ్యక్తిగత దాడులు వద్దు – అమలును ప్రశ్నించండి, వ్యక్తులను కాదు.",
                   "जाति, धर्म या समुदाय के नाम पर अपील नहीं, निजी हमले नहीं – काम पर सवाल करें, लोगों पर नहीं।"))
    if musi_here and MUSI_SEATS[ac].get("confidence") in ("geometry-check", "adjacent"):
        donts.append(L(f"Musi link for this seat is approximate ({MUSI_SEATS[ac]['confidence']}) — verify on the ground before a Musi-led speech.",
                       "ఈ నియోజకవర్గానికి మూసీ సంబంధం సుమారుగానే – మూసీపై ప్రసంగానికి ముందు క్షేత్రస్థాయిలో నిర్ధారించుకోండి.",
                       "इस सीट का मूसी से संबंध अंदाज़न है – मूसी पर भाषण से पहले ज़मीन पर जाँच लें।"))

    # booth worker cards
    booths_out = build_booths(ac, cs, cfull, nm, issue, fallback)

    out = {
        "ac_no": ac, "name": nm, "district": cs["district"], "old_city": old_city, "languages": langs,
        "generated_at": issues.get("generated_at") or prom.get("generated_at"),
        "data_as_of": DATA_AS_OF,
        "demographics": {k: cs[k] for k in ("voters", "booth_count", "female_share", "first_time_share", "youth_share", "senior_share", "households")},
        "speech": speech, "audiences": aud, "governance": governance, "dos": dos, "donts": donts, "booth_cards": booths_out,
    }
    if not old_city:
        strip_lang(out, "hi")
    return out


def strip_lang(o, lang):
    if isinstance(o, dict):
        if set(o.keys()) >= {"en", "te", "hi"}:
            o.pop(lang, None)
        for v in o.values():
            strip_lang(v, lang)
    elif isinstance(o, list):
        for v in o:
            strip_lang(v, lang)


# ---------------------------------------------------------------- booth cards
def build_booths(ac, cs, cfull, nm, issue, fallback):
    booths = cfull["booths"]
    jb = {b["part_no"]: b for b in ((load(f"jobs/{ac}.json", {}) or {}).get("booths") or [])}
    sizes = sorted(b["ocr"]["voters"] for b in booths if b["ocr"]["voters"])
    median = sizes[len(sizes) // 2] if sizes else 0
    sft, syp, swp, ssp = cs["first_time_share"], cs["youth_share"], cs["female_share"], cs["senior_share"]
    st_m25 = status_l(status_of("inc-mahalakshmi-2500"))
    st_bus = status_l(status_of("inc-mahalakshmi-bus"))
    st_pen = status_l(status_of("inc-cheyutha-4000"))
    st_ar = status_l(status_of("inc-aarogyasri-10l"))
    st_ua = status_l(status_of("inc-unemployment-allowance"))
    lm, lb, lp, la, lu = (item_label(i) for i in ("inc-mahalakshmi-2500", "inc-mahalakshmi-bus", "inc-cheyutha-4000", "inc-aarogyasri-10l", "inc-unemployment-allowance"))
    il = cat_l(issue["id"]) if issue else None
    tpl = {
        "first_time": L(f"First-time voters (18–22): {{ft}} ({{ftp}} vs seat {pct(sft)}). Talk jobs, skills and education; about {{yjs}} young job-seekers here (estimate).",
                        f"తొలిసారి ఓటర్లు (18–22): {{ft}} మంది ({{ftp}}; నియోజకవర్గ సగటు {pct(sft)}). ఉద్యోగాలు, నైపుణ్యాలు, చదువు గురించి మాట్లాడండి; ఇక్కడ సుమారు {{yjs}} మంది యువత ఉద్యోగం కోసం చూస్తున్నారని అంచనా.",
                        f"पहली बार के वोटर (18–22): {{ft}} ({{ftp}}; सीट औसत {pct(sft)})। रोज़गार, हुनर और पढ़ाई की बात करें; यहाँ लगभग {{yjs}} नौजवान काम ढूँढ रहे हैं (अंदाज़ा)।"),
        "youth": L(f"Young booth: {{y}} voters aged 18–35 ({{yp}} vs seat {pct(syp)}). Lead with jobs: {lu['en']} is {st_ua['en']}; about {{yjs}} young job-seekers here (estimate).",
                   f"యువ బూత్: 18–35 ఏళ్ల ఓటర్లు {{y}} ({{yp}}; సగటు {pct(syp)}). ఉద్యోగాలతో మొదలుపెట్టండి: {lu['te']} – {st_ua['te']}; సుమారు {{yjs}} మంది ఉద్యోగార్థులు (అంచనా).",
                   f"नौजवान बूथ: 18–35 साल के {{y}} वोटर ({{yp}}; औसत {pct(syp)})। रोज़गार से शुरू करें: {lu['hi']} – {st_ua['hi']}; लगभग {{yjs}} नौजवान काम की तलाश में (अंदाज़ा)।"),
        "women": L(f"Women: {{w}} ({{wp}} vs seat {pct(swp)}). {lm['en'][0].upper() + lm['en'][1:]}: {st_m25['en']}; {lb['en']}: {st_bus['en']} — acknowledge it.",
                   f"మహిళలు: {{w}} మంది ({{wp}}; సగటు {pct(swp)}). {lm['te']}: {st_m25['te']}; {lb['te']}: {st_bus['te']} – దాన్ని ఒప్పుకోండి.",
                   f"महिलाएँ: {{w}} ({{wp}}; औसत {pct(swp)})। {lm['hi']}: {st_m25['hi']}; {lb['hi']}: {st_bus['hi']} – इसे मानें।"),
        "seniors": L(f"Seniors 60+: {{s}} ({{sp}} vs seat {pct(ssp)}). {lp['en'][0].upper() + lp['en'][1:]}: {st_pen['en']}; {la['en']}: {st_ar['en']}.",
                     f"వృద్ధులు 60+: {{s}} మంది ({{sp}}; సగటు {pct(ssp)}). {lp['te']}: {st_pen['te']}; {la['te']}: {st_ar['te']}.",
                     f"बुज़ुर्ग 60+: {{s}} ({{sp}}; औसत {pct(ssp)})। {lp['hi']}: {st_pen['hi']}; {la['hi']}: {st_ar['hi']}।"),
        "large": L(f"Large booth: {{v}} voters ({{r}}× the seat's median booth of {ind(median)}). Plan extra volunteers on polling day.",
                   f"పెద్ద బూత్: {{v}} మంది ఓటర్లు (నియోజకవర్గ మధ్యస్థ బూత్ {ind(median)}కి {{r}} రెట్లు). పోలింగ్ రోజున ఎక్కువ మంది కార్యకర్తలు కావాలి.",
                   f"बड़ा बूथ: {{v}} वोटर (सीट के औसत बूथ {ind(median)} का {{r}} गुना)। मतदान के दिन ज़्यादा कार्यकर्ता रखें।"),
        "small": L(f"Small booth: {{v}} voters (seat median {ind(median)}). One focused worker can know every household.",
                   f"చిన్న బూత్: {{v}} మంది ఓటర్లు (మధ్యస్థం {ind(median)}). ఒక్క కార్యకర్త ప్రతి ఇంటినీ తెలుసుకోవచ్చు.",
                   f"छोटा बूथ: {{v}} वोटर (औसत {ind(median)})। एक कार्यकर्ता हर घर को जान सकता है।"),
        "jobs": L("Working-age voters (18–59): {wa}; about {yjs} young job-seekers here (estimate). Ask what work people need.",
                  "పని చేసే వయసు ఓటర్లు (18–59): {wa}; సుమారు {yjs} మంది యువ ఉద్యోగార్థులు (అంచనా). ఎలాంటి పని కావాలో అడగండి.",
                  "कामकाजी उम्र के वोटर (18–59): {wa}; लगभग {yjs} नौजवान काम की तलाश में (अंदाज़ा)। पूछें कि लोगों को कैसा काम चाहिए।"),
    }
    if il:
        if fallback:
            tpl["issue"] = L(f"Statewide issue this week: {il['en']} ({ind(issue['n'])} reports). Ask residents how it affects this street.",
                             f"ఈ వారం రాష్ట్రస్థాయి అంశం: {il['te']} ({ind(issue['n'])} వార్తలు). ఈ వీధిపై దాని ప్రభావం అడగండి.",
                             f"इस हफ़्ते राज्य का मसला: {il['hi']} ({ind(issue['n'])} ख़बरें)। पूछें कि इस गली पर क्या असर है।")
        else:
            tpl["issue"] = L(f"Seat issue this week: {il['en']} ({ind(issue['n'])} news reports). Open with it and listen first.",
                             f"ఈ వారం నియోజకవర్గ అంశం: {il['te']} ({ind(issue['n'])} వార్తలు). దీనితో మొదలుపెట్టి ముందు వినండి.",
                             f"इस हफ़्ते सीट का मसला: {il['hi']} ({ind(issue['n'])} ख़बरें)। इसी से शुरू करें और पहले सुनें।")
    tpl["door"] = L("Door-to-door: about {hh} house numbers on the roll (approximate), ~{avg} voters each. {perday} houses a day covers the booth in 10 days.",
                    "ఇంటింటి ప్రచారం: జాబితాలో సుమారు {hh} ఇంటి నంబర్లు (సుమారుగా), ఒక్కో ఇంటికి ~{avg} మంది ఓటర్లు. రోజుకు {perday} ఇళ్లు తిరిగితే 10 రోజుల్లో బూత్ పూర్తవుతుంది.",
                    "घर-घर संपर्क: लिस्ट में लगभग {hh} मकान नंबर (अंदाज़न), हर घर में ~{avg} वोटर। रोज़ {perday} घर जाएँ तो 10 दिनों में बूथ पूरा।")
    rows = []
    for b in booths:
        o = b["ocr"]
        v = o["voters"] or 0
        cands = []
        ftp, yp, wp, sp = b.get("first_time_share") or 0, b.get("youth_share") or 0, b.get("female_share") or 0, b.get("senior_share") or 0
        if sft and ftp >= sft * 1.25 and o["age"]["18-22"] >= 15:
            cands.append(("first_time", ftp / sft))
        elif syp and yp >= syp * 1.15:
            cands.append(("youth", yp / syp))
        if wp >= swp + 0.02:
            cands.append(("women", 1 + (wp - swp) * 10))
        if ssp and sp >= ssp * 1.25:
            cands.append(("seniors", sp / ssp))
        cands.sort(key=lambda x: -x[1])
        codes = [c for c, _ in cands[:3]]
        r = round(v / median, 1) if median else None
        if median and v >= median * 1.3:
            codes.append("large")
        elif median and v and v <= median * 0.6:
            codes.append("small")
        tags = list(codes)
        if "issue" in tpl:
            codes.append("issue")
        for extra in ("jobs", "women", "seniors"):  # fill to 4 bullets with seat-relevant baselines
            if len(codes) >= 4:
                break
            if extra not in codes:
                codes.append(extra)
        codes = codes[:4]
        j = jb.get(b["part_no"], {})
        hh = b.get("households")
        rows.append({
            "p": b["part_no"], "st": b.get("polling_station_name"),
            "tags": tags,
            "c": codes,
            "v": {"v": v, "ft": o["age"]["18-22"], "ftp": ftp, "y": o["youth_18_35"], "yp": yp, "w": o["female"], "wp": wp,
                  "s": o["age"]["60+"], "sp": sp, "wa": o["working_age_18_59"], "yjs": j.get("est_jobseekers_youth_18_35"),
                  "r": r, "hh": hh, "avg": b.get("avg_household_size"), "perday": math.ceil(hh / 10) if hh else None},
        })
    return {"templates": tpl, "median_voters": median,
            "seat_avg": {"first_time_share": sft, "youth_share": syp, "female_share": swp, "senior_share": ssp},
            "rules": "Bullets are chosen by comparing booth shares with seat averages: first-time ≥1.25× seat share (and ≥15 voters), youth ≥1.15×, women ≥ seat share +2 points, seniors ≥1.25×; large ≥1.3× median booth, small ≤0.6×. Aggregates only.",
            "booths": rows}


# ---------------------------------------------------------------- state
def build_state(seat_index):
    sb = issues.get("state") or {}
    cats = sorted([c for c in sb.get("categories", []) if c["id"] != "other" and c.get("n")], key=lambda c: (-c["n"], -(c.get("change") or 0)))[:3]
    SECT = {"water": "water", "roads": "connectivity", "housing": "housing", "health": "health", "education": "education",
            "power": "electricity", "farmers": "farmers", "drainage": "urban", "garbage": "urban", "jobs": "others"}
    sectors = {s["id"]: s for s in vent.get("sectors", [])}
    themes = []
    for c in cats:
        il, ch = cat_l(c["id"]), change_l(c)
        n = ind(c["n"])
        gaps = [i for i, it in ITEMS.items() if it["kind"] == "promise" and it.get("party") == "INC" and status_of(i) in GAP_RANK
                and it["category"] in CAT2PROM.get(c["id"], [])]
        gaps.sort(key=lambda i: GAP_RANK[status_of(i)])
        th = {"issue": c["id"], "label": il, "n": c["n"], "change": c.get("change"),
              "text": L(f"{il['en'][0].upper() + il['en'][1:]}: {n} news reports statewide this week, {ch['en']}.",
                        f"{il['te']}: ఈ వారం రాష్ట్రవ్యాప్తంగా {n} వార్తలు, {ch['te']}.",
                        f"{il['hi']}: इस हफ़्ते पूरे राज्य में {n} ख़बरें, {ch['hi']}।"),
              "headlines": headlines_for(sb, c["id"], 3), "points": []}
        for g in gaps[:2]:
            th["points"].append(promise_point(g))
        sec = sectors.get(SECT.get(c["id"], ""))
        if sec and sec.get("gaps"):
            gp = sec["gaps"][0]
            te, hi = I.SECTOR.get(sec["id"], (sec["title"], sec["title"]))
            th["points"].append({"kind": "venture_gap", "ref": sec["id"],
                                 "text": L(f"{sec['title']} (Big Government Ventures): {gp['text']}", f"{te} (భారీ ప్రభుత్వ ప్రాజెక్టులు) – లోటు (ఆంగ్ల మూలం): {gp['text']}",
                                           f"{hi} (बड़ी सरकारी परियोजनाएँ) – कमी (अंग्रेज़ी स्रोत): {gp['text']}"),
                                 "sources": srcs([gp.get("source")], 1)})
        if not th["points"]:
            th["note"] = L("No manifesto item in our dataset maps to this issue; speak to the specific headlines.",
                           "మన డేటాలో ఈ అంశానికి సరిపోయే మేనిఫెస్టో హామీ లేదు; వార్తల్లోని నిర్దిష్ట సంఘటనలపైనే మాట్లాడండి.",
                           "हमारे डेटा में इस मसले से जुड़ा कोई घोषणापत्र वादा नहीं; ख़बरों की ख़ास घटनाओं पर ही बोलें।")
        themes.append(th)
    inc = [i for i, it in ITEMS.items() if it["kind"] == "promise" and it.get("party") == "INC"]
    score = {}
    for i in inc:
        score.setdefault(status_of(i), []).append(i)
    order = ["delivered", "partial", "in_progress", "stalled", "not_started", "unverified"]
    scorecard = {"party": "INC", "party_name": (prom.get("parties") or {}).get("INC"), "total": len(inc),
                 "counts": {s: len(score.get(s, [])) for s in order if score.get(s)},
                 "items": [{"ref": i, "status": status_of(i), "label": item_label(i), "status_label": status_l(status_of(i)),
                            "last_checked": checked_of(i), "sources": ev_sources(i, 2)} for s in order for i in score.get(s, [])],
                 "others_tracked": {p: sum(1 for it in ITEMS.values() if it.get("party") == p) for p in ("BRS", "BJP")},
                 "note": prom.get("note")}
    for v in scorecard["counts"].values():
        allow(v)
    allow(len(inc))
    ventures_out = []
    for s in vent.get("sectors", []):
        te, hi = I.SECTOR.get(s["id"], (s["title"], s["title"]))
        gp = (s.get("gaps") or [None])[0]
        ps = (s.get("proposed_solutions") or [None])[0]
        ventures_out.append({"id": s["id"], "title": L(s["title"], te, hi), "gap_en": gp and gp["text"], "gap_source": gp and src(gp.get("source")),
                             "proposal_en": ps and ps["text"], "proposal_label": ps and ps.get("label"), "proposal": True,
                             "horizon": ps and ps.get("horizon"), "cost": ps and ps.get("cost"),
                             "affected_seats": s.get("affected_seats") or []})
    musi = None
    if MUSI:
        musi = {"position": L(MUSI["our_position"], I.MUSI_POSITION[1], I.MUSI_POSITION[2]) if MUSI["our_position"].startswith(I.MUSI_POSITION[0]) else None,
                "position_note": MUSI.get("our_position_source"), "affected_seats": MUSI.get("affected_constituencies")}
    intro = L("Three statewide themes for every candidate this week, chosen from the most-reported issues and tied to the promise record.",
              "ఈ వారం ప్రతి అభ్యర్థీ ప్రస్తావించాల్సిన మూడు రాష్ట్రస్థాయి అంశాలు – ఎక్కువగా వార్తల్లో నిలిచిన సమస్యలు, హామీల అమలు ఆధారంగా.",
              "इस हफ़्ते हर उम्मीदवार के लिए तीन राज्य-स्तरीय मुद्दे – सबसे ज़्यादा ख़बरों वाले मसलों और वादों के रिकॉर्ड के आधार पर।")
    return {"generated_at": issues.get("generated_at") or prom.get("generated_at"), "data_as_of": DATA_AS_OF, "languages": ["en", "te", "hi"],
            "intro": intro, "themes": themes, "scorecard": scorecard, "ventures": ventures_out, "musi": musi, "seats": seat_index,
            "method": "Deterministic templates over public/data files (pipeline/build_talking_points.py). Every number is checked against the data; roadmap items are proposals."}


DATA_AS_OF = {
    "issues": issues.get("generated_at"), "issues_week": (issues.get("current_week") or {}).get("week"),
    "issues_window": [(issues.get("current_week") or {}).get("start"), (issues.get("current_week") or {}).get("end")],
    "promises": prom.get("generated_at"), "ventures": vent.get("generated_at"), "jobs": jobs.get("generated_at"),
    "rolls": state.get("generated_at"),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    idx = []
    for cs in state["constituencies"]:
        cfull = load(f"constituencies/{cs['ac_no']}.json")
        if not cfull:
            continue
        _harvest(cfull)
        _harvest(load(f"jobs/{cs['ac_no']}.json", {}))
        seat = build_seat(cs, cfull)
        check_numbers(seat)
        dump(seat, os.path.join(OUT, f"{cs['ac_no']}.json"))
        op = seat["speech"]["opening"]
        idx.append({"ac_no": cs["ac_no"], "name": seat["name"], "district": cs["district"], "languages": seat["languages"],
                    "top_issue": op and op["issue"], "top_issue_n": op and op["n"], "issue_scope": op and op["scope"]})
    st = build_state(idx)
    check_numbers(st)
    dump(st, os.path.join(OUT, "state.json"))
    print(f"talking points: {len(idx)} seats + state -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()
