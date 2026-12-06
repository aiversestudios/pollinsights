#!/usr/bin/env python3
"""Weekly news & issues pipeline (stdlib only, runs in GitHub Actions).

Pulls Google News RSS search (English hl=en-IN and Telugu hl=te-IN) for state-level issue queries,
each of our 23 seats and the Musi river, plus free publisher RSS feeds (The Hindu Telangana / Hyderabad,
Telangana Today, Deccan Chronicle, Times of India Hyderabad). Each item is tagged to seat(s) and an issue
category with keyword rules (English + Telugu).

STORES ONLY: headline, url, source, date, language, tags. No article text is stored.

Weeks are ISO weeks (Mon-Sun) in IST. Every run rewrites the current week (week to date) and the previous
week (so it becomes complete). Snapshots: public/data/issues/<yyyy>-W<ww>.json; summary: latest.json.

Counting basis: `n` = all de-duplicated items; `n_gn` = items returned by Google News search. Publisher RSS
feeds only reach back a few days, so week-over-week change and the trend use `n_gn`, which is comparable
across weeks (including back-filled ones).

Usage: python pipeline/news_weekly.py [--backfill N] [--sleep 1.0] [--weeks-only CUR]
"""
import argparse, datetime as dt, email.utils, glob, hashlib, html, json, os, re, sys, time
import urllib.parse, urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from privacy import dump  # noqa: E402

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(APP, "public", "data", "issues")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
UA = "Mozilla/5.0 (compatible; TelanganaPollInsights/1.0; +https://github.com/)"

# ---------------------------------------------------------------- issue categories (EN + TE keywords)
# English: case-insensitive, word-start match; a trailing * means prefix. Telugu: substring match after
# removing spaces and zero-width joiners.
CATEGORIES = [
    ("water", "Water", ["water", "water supply", "drinking water", "drought*", "water crisis", "water shortage", "tanker*", "reservoir*",
                        "borewell*", "groundwater", "hmwssb", "water board", "jalamandali", "pipeline", "water bill*",
                        "contaminated water", "krishna water", "godavari water"],
     ["తాగునీ", "మంచినీ", "జలమండలి", "నీటిసరఫరా", "నీటిఎద్దడి", "నీటికొరత", "కరువు", "ట్యాంకర్", "బోరుబావ", "రిజర్వాయర్", "భూగర్భజల"]),
    ("roads", "Roads & traffic", ["road*", "pothole*", "traffic", "flyover*", "metro", "tgsrtc", "rtc", "bus", "buses", "highway*",
                                  "underpass*", "rob", "rub", "accident*", "signal*", "commut*", "elevated corridor*", "railway",
                                  "mmts", "regional ring road", "outer ring road"],
     ["రోడ్డు", "రోడ్ల", "రహదారి", "ట్రాఫిక్", "ఫ్లైఓవర్", "మెట్రో", "గుంత", "ఆర్టీసీ", "బస్సు", "ప్రమాద", "రైల్వే", "ఎంఎంటీఎస్"]),
    ("housing", "Housing", ["housing", "2bhk", "double bedroom", "indiramma ind*", "indiramma house*", "houses", "demolition*",
                            "demolish*", "hydraa", "hydra", "encroach*", "slum*", "evict*", "layout*", "lrs", "real estate"],
     ["ఇళ్లు", "ఇళ్ల", "ఇందిరమ్మఇ", "డబుల్బెడ్", "కూల్చివ", "కూల్చేస", "హైడ్రా", "ఆక్రమణ", "నిర్వాసిత", "గృహనిర్మాణ"]),
    ("jobs", "Jobs", ["job*", "employment", "unemploy*", "recruit*", "tgpsc", "tspsc", "group-1", "group-i", "group 1",
                      "hiring", "layoff*", "skill*", "it park*", "it corridor", "msme*", "industr*", "investment*", "startup*", "vacanc*"],
     ["ఉద్యోగ", "నిరుద్యోగ", "ఉపాధి", "నోటిఫికేషన్", "నియామక", "గ్రూప్-1", "గ్రూప్1", "పరిశ్రమ", "పెట్టుబడ"]),
    ("health", "Health", ["hospital*", "health", "doctor*", "dengue", "fever*", "aarogyasri", "nims", "malaria", "vaccin*",
                          "basti dawakhana", "food safety", "fssai", "adulterat*", "covid*", "typhoid", "cholera"],
     ["ఆసుపత్రి", "ఆస్పత్రి", "దవాఖాన", "వైద్య", "ఆరోగ్య", "డెంగ్యూ", "డెంగీ", "జ్వర", "రోగుల"]),
    ("education", "Education", ["school*", "college*", "universit*", "student*", "exam*", "teacher*", "fee reimbursement",
                                "osmania university", "ssc", "intermediate", "inter exam*", "eamcet", "education", "hostel*", "school holiday*"],
     ["పాఠశాల", "విద్యార్థ", "కళాశాల", "యూనివర్సిటీ", "విశ్వవిద్యాలయ", "పదోతరగతి", "ఎస్ఎస్సీ", "ఇంటర్మీడియట్", "ఎంసెట్", "ఉపాధ్యాయ", "ఫీజురీయింబర్స", "విద్యాశాఖ", "విద్యారంగ", "విద్యాసంస్థ", "హాస్టల్"]),
    ("power", "Power", ["power cut*", "power supply", "power outage*", "electricity", "tgspdcl", "tsspdcl", "tgnpdcl",
                        "discom*", "transformer*", "outage*", "solar", "power tariff*", "power bill*", "substation*", "genco"],
     ["విద్యుత్", "కరెంట్", "కరెంటు", "ట్రాన్స్ఫార్మర్", "సబ్స్టేషన్", "సోలార్"]),
    ("drainage", "Drainage & floods", ["drain*", "nala*", "nallah*", "sewage", "sewer*", "flood*", "inundat*", "waterlog*",
                                       "rain*", "manhole*", "stormwater", "storm water", "lake*", "monsoon"],
     ["వరద", "నాలా", "మురుగు", "డ్రైనేజీ", "వర్ష", "ముంపు", "మ్యాన్హోల్", "చెరువు"]),
    ("garbage", "Garbage & sanitation", ["garbage", "waste", "sanitation", "dump*", "jawaharnagar", "trash", "swachh",
                                         "litter*", "landfill*", "debris"],
     ["చెత్త", "పారిశుద్ధ్య", "పారిశుధ్య", "డంపింగ్", "వ్యర్థ"]),
    ("law_order", "Law & order", ["police", "murder*", "crime*", "theft*", "thie*", "stolen", "steal*", "robbery", "arrest*", "assault*", "stabbed",
                                  "stabbing", "chain snatch*", "ganja", "drug*", "cyber fraud*", "cybercrime", "fraud*",
                                  "killed", "rape*", "kidnap*", "molest*", "scam*", "acb", "bribe*", "corrupt*"],
     ["పోలీస", "హత్య", "దొంగ", "అరెస్ట", "చోరీ", "నేరం", "నేరాల", "నేరస్థ", "గంజాయి", "సైబర్", "మోసం", "కిడ్నాప్", "అవినీతి", "లంచం"]),
    ("farmers", "Farmers", ["farmer*", "crop*", "paddy", "rythu", "irrigation", "procurement", "fertili*", "urea",
                            "loan waiver", "cotton", "msp", "agricultur*", "kaleshwaram", "harvest*"],
     ["రైతు", "రైతుల", "పంట", "వరి", "ధాన్య", "యూరియా", "రుణమాఫీ", "సాగు", "పత్తి", "కాళేశ్వర", "వ్యవసాయ", "సాగునీ"]),
    ("welfare", "Welfare schemes", ["pension*", "ration card*", "ration shop*", "ration rice", "ration", "scheme*", "mahalakshmi", "gruha jyothi", "gruhajyothi",
                                    "kalyana lakshmi", "aasara", "cheyutha", "free bus", "gas cylinder*", "guarantee*", "welfare",
                                    "self-help group*", "shg*", "indiramma", "rythu bharosa", "beneficiar*", "six guarantees"],
     ["పింఛన్", "పింఛను", "పెన్షన్", "రేషన్", "పథక", "సంక్షేమ", "మహాలక్ష్మి", "గృహజ్యోతి", "కళ్యాణలక్ష్మి", "ఆసరా", "చేయూత",
      "గ్యారంటీ", "లబ్ధిదారు", "ఇందిరమ్మ"]),
    ("musi", "Musi river", ["musi", "moosi", "musi riverfront", "riverfront"], ["మూసీ", "మూసి"]),
]
# ---------------------------------------------------------------- tagging refinements (v2, Dec 2026)
# Tagging uses the HEADLINE ONLY (publisher summaries are never stored, so a re-tag of stored weeks gives the
# same result as a fresh run).
# 1. Noise filter: sports, cinema/entertainment, celebrity, astrology and lifestyle/promotional headlines are
#    flagged `noise` and excluded from every count, seat and headline list (e.g. "IPL match at Uppal stadium").
#    Exception: headlines that also report a stampede/crowd-safety incident are kept.
# 2. Weak terms: generic words (police, student, rain, lake, HYDRAA, railway, IT employees ...) only tag a
#    category when no strong term of ANY category matched. "Traffic police launch e-challans" -> Roads only.
# 3. Phrase rules: ambiguous single words replaced by phrases (exam -> exam/exams/examination, dump* ->
#    dumping yard, waste -> solid waste ...); Telugu substrings that hit unrelated words are masked first
#    (జనవరి/ఫిబ్రవరి contain వరి 'paddy', కొనసాగు contains సాగు, కరెంట్ అఫైర్స్, గుంతకల్, పరుగుల వరద 'flood of runs').
NOISE_EN = ["cricket*", "ipl", "t20*", "twenty20", "fixtures, schedule", "odi", "test match*", "wicket*", "innings", "bcci", "hca", "ranji", "kabaddi",
            "badminton", "tennis", "hockey", "football*", "volleyball", "olympi*", "archery", "chess", "pickleball",
            "tournament*", "championship*", "air rifle", "sports meet", "inter-college meet",
            "movie*", "film", "films", "cinema*", "box office", "box-office", "trailer*", "teaser*", "tollywood", "bollywood",
            "ott", "web series", "bigg boss", "biography", "birthday", "horoscope*", "zodiac", "astrolog*", "rashifal*",
            "panchang*", "movie review", "film director", "music director", "concert*", "dating app", "foodies"]
# soft noise: lifestyle words that only mark noise when no strong issue term matched
NOISE_SOFT_EN = ["khelo india", "stadium*", "sports", "athlet*", "medal*", "match", "matches", "century", "ton", "actor*", "actress*",
                 "celebrit*", "song*", "album*", "recipe*", "cafe*", "cafes", "restaurant*", "cuisine", "fashion", "saree*",
                 "silks", "jewel*", "showroom*", "christmas", "carnival", "carols", "photos, videos", "director", "bungalow"]
NOISE_TE = ["క్రికెట్", "ఐపీఎల్", "టీ20", "వన్డే", "వికెట్", "కబడ్డీ", "బ్యాడ్మింటన్", "టోర్నమెంట్", "టోర్నీ",
            "సినిమా", "సినీ", "మూవీ", "హీరోయిన్", "ట్రైలర్", "టీజర్", "బాక్సాఫీస్", "టాలీవుడ్", "బాలీవుడ్", "ఓటీటీ", "బిగ్బాస్",
            "రాశిఫలాలు", "రాశిఫలం", "జాతకం", "పంచాంగం", "కలెక్షన్స్"]
NOISE_SOFT_TE = ["మ్యాచ్", "సెంచరీ", "దర్శకుడు", "నటుడు", "నటిగా", "నటి!", "రెసిపీ"]
NOISE_KEEP_EN = ["eve-teas*", "dies", "died", "death*", "killed", "injured", "catches fire", "stampede", "crowd crush", "crowd management", "traffic advisory", "traffic restrictions", "traffic diversion*"]
NOISE_KEEP_TE = ["తొక్కిసలాట"]
# generic words that only count when no strong term of any category matched
WEAK = {
    "law_order": (["police", "arrest*", "acb"], ["పోలీస", "అరెస్ట"]),
    "education": (["student*", "school*", "college*", "hostel*"], ["విద్యార్థ", "పాఠశాల", "కళాశాల", "హాస్టల్"]),
    "drainage": (["rain*", "lake*", "monsoon"], ["వర్ష", "చెరువు"]),
    "housing": (["hydraa", "hydra", "houses", "layout*", "real estate"], ["హైడ్రా", "ఇళ్లు"]),
    "roads": (["railway", "rail", "bus", "buses"], ["రైల్వే", "బస్సు"]),
    "jobs": (["it corridor", "it park*", "investment*", "industr*"], ["ఉద్యోగులకు", "ఉద్యోగుల", "పెట్టుబడ", "పరిశ్రమ"]),
    "health": (["medical", "patient*"], ["రోగుల"]),
    "welfare": (["beneficiar*"], ["లబ్ధిదారు"]),
    "water": (["pipeline", "water"], []),
}
# replacements for ambiguous strong terms (removed from the strong lists below, phrases added instead)
DROP_STRONG = {"roads": {"rob", "rub", "signal*", "accident*"}, "education": {"exam*", "ssc"},
               "garbage": {"dump*", "waste"}, "water": {"pipeline", "water"}, "farmers": {"crop*"},
               "law_order": {"killed"}, "jobs": {"skill*"}}
ADD_STRONG = {"roads": (["traffic signal*", "road accident*", "rail over bridge", "road under bridge", "accident spot",
                         "hit-and-run", "pedestrian*", "footpath*", "heavy vehicle*", "bus service*", "bus route*", "bus stop*"], ["రోడ్డుప్రమాద", "ఢీకొ"]),
              "education": (["exam", "exams", "examination*", "tenth class", "ssc exam*", "ssc result*", "skill university",
                             "anganwadi*"], []),
              "garbage": (["dumping yard*", "dump yard*", "dumpyard*", "solid waste", "waste management", "e-waste",
                           "waste-to-energy", "construction waste", "illegal dumping", "dumping"], []),
              "water": (["water pipeline", "pipeline burst*", "pipeline leak*", "water pollution", "drinking-water",
                         "water woes", "water tanker*", "manjeera", "water connection*", "irrigation water", "water scarcity", "water problem*", "water release"], []),
              "farmers": (["crop", "crops", "crop loss*", "crop loan*"], []),
              "jobs": (["skill development", "skilling", "job mela", "job fair*"], [])}
STRONG_TE_DROP = {"farmers": {"సాగు", "వరి"}, "roads": {"ప్రమాద", "గుంత"}, "power": {"కరెంట్"}}
STRONG_TE_ADD = {"farmers": ["వరిధాన్య", "వరికోత", "వరిపంట", "వరిసాగు", "సాగుభూమ", "సాగుదారు"], "roads": ["రోడ్లపైగుంత", "గుంతలరోడ్"],
                 "power": ["కరెంట్కోత", "కరెంటుకోత", "కరెంట్సరఫరా", "కరెంట్బిల్"]}
TE_MASK = ["ఐటీఉద్యోగుల", "జనవరి", "ఫిబ్రవరి", "కొనసాగ", "సాగుతో", "సాగుతున్న", "సాగింది", "సాగనుంది", "కరెంట్అఫైర్స్", "గుంతకల్", "పరుగులవరద",
           "వరదపారించ", "పరుగులవరద", "వరిస్త", "వరించ", "అవరి", "ఎవరి"]

TAGGING_VERSION = "tagging v2 (headline-only, noise filter, weak terms, phrase rules)"
CAT_LABEL = {c[0]: c[1] for c in CATEGORIES}
CAT_IDS = [c[0] for c in CATEGORIES] + ["other"]
CAT_LABEL["other"] = "Other"

# ---------------------------------------------------------------- our 23 seats: names + well-known localities
# Locality lists are deliberately short (areas clearly inside the seat). Tagging is approximate.
SEATS = {
    2: (["Chennur", "Mandamarri"], ["చెన్నూర", "మందమర్రి"]),
    3: (["Bellampalli", "Bellampally"], ["బెల్లంపల్లి"]),
    4: (["Mancherial", "Naspur", "Luxettipet"], ["మంచిర్యాల", "నస్పూర్", "లక్సెట్టిపేట"]),
    43: (["Medchal", "Ghatkesar", "Keesara", "Boduppal", "Peerzadiguda", "Jawaharnagar", "Shamirpet"],
         ["మేడ్చల్", "ఘట్కేసర్", "కీసర", "బోడుప్పల్", "పీర్జాదిగూడ", "జవహర్నగర్", "శామీర్పేట"]),
    44: (["Malkajgiri", "Neredmet", "Moula Ali", "Alwal"], ["మల్కాజిగిరి", "మల్కాజ్గిరి", "నేరేడ్మెట్", "మౌలాలి", "అల్వాల్"]),
    45: (["Quthbullapur", "Qutbullapur", "Jeedimetla", "Suraram", "Gajularamaram"],
         ["కుత్బుల్లాపూర్", "జీడిమెట్ల", "సూరారం", "గాజులరామారం"]),
    46: (["Kukatpally", "KPHB", "Moosapet"], ["కూకట్పల్లి", "కేపీహెచ్బీ", "మూసాపేట"]),
    47: (["Uppal", "Ramanthapur", "Habsiguda", "Nacharam", "Mallapur"], ["ఉప్పల్", "రామంతాపూర్", "హబ్సిగూడ", "నాచారం", "మల్లాపూర్"]),
    57: (["Musheerabad", "Chikkadpally", "Bholakpur", "Kavadiguda"], ["ముషీరాబాద్", "చిక్కడపల్లి", "భోలక్పూర్", "కవాడిగూడ"]),
    58: (["Malakpet", "Saidabad", "Moosarambagh", "Azampura"], ["మలక్పేట", "సైదాబాద్", "మూసారాంబాగ్"]),
    59: (["Amberpet", "Kachiguda", "Nallakunta", "Golnaka"], ["అంబర్పేట", "కాచిగూడ", "నల్లకుంట", "గోల్నాక"]),
    60: (["Khairatabad", "Somajiguda", "Banjara Hills", "Himayatnagar"], ["ఖైరతాబాద్", "సోమాజిగూడ", "బంజారాహిల్స్", "హిమాయత్నగర్"]),
    61: (["Jubilee Hills", "Yousufguda", "Borabanda", "Shaikpet", "Rahmath Nagar", "Rahmathnagar", "Erragadda"],
         ["జూబ్లీహిల్స్", "యూసుఫ్గూడ", "బోరబండ", "షేక్పేట", "రహ్మత్నగర్", "ఎర్రగడ్డ"]),
    62: (["Sanathnagar", "Sanath Nagar", "Begumpet", "Ameerpet"], ["సనత్నగర్", "బేగంపేట", "అమీర్పేట"]),
    63: (["Nampally", "Mallepally"], ["నాంపల్లి", "మల్లేపల్లి"]),
    64: (["Karwan", "Tolichowki", "Langar Houz", "Golconda"], ["కార్వాన్", "టోలిచౌకి", "లంగర్హౌస్", "గోల్కొండ"]),
    65: (["Goshamahal", "Gosha Mahal", "Begum Bazar", "Abids", "Mangalhat"], ["గోషామహల్", "బేగంబజార్", "అబిడ్స్", "మంగళ్హాట్"]),
    66: (["Charminar", "Laad Bazaar", "Patthargatti"], ["చార్మినార్"]),
    67: (["Chandrayangutta", "Chandrayan Gutta", "Barkas", "Bandlaguda", "Uppuguda"], ["చాంద్రాయణగుట్ట", "బార్కస్", "బండ్లగూడ", "ఉప్పుగూడ"]),
    68: (["Yakutpura", "Dabeerpura", "Talabkatta", "Santosh Nagar", "Santoshnagar"], ["యాకుత్పురా", "డబీర్పురా", "సంతోష్నగర్"]),
    69: (["Bahadurpura", "Kishanbagh"], ["బహదూర్పురా", "కిషన్బాగ్"]),
    70: (["Secunderabad", "Sitaphalmandi", "Tarnaka", "Boudhanagar", "Addagutta"], ["సికింద్రాబాద్", "సీతాఫల్మండి", "తార్నాక"]),
    71: (["Secunderabad Cantonment", "Secunderabad Cantt", "Cantonment", "Bowenpally", "Trimulgherry", "Karkhana"],
         ["కంటోన్మెంట్", "కంటోన్మెంట్", "బోయిన్పల్లి", "తిరుమలగిరి", "కార్ఖానా"]),
}
# phrases removed before seat matching so they don't tag the wrong seat
SEAT_STRIP_EN = [r"medchal[\s-]*malkajgiri", r"secunderabad\s+cantonment", r"secunderabad\s+cantt", r"malkajgiri\s+lok\s+sabha",
                 r"musi\s+riverfront"]
SEAT_STRIP_TE = ["మేడ్చల్మల్కాజిగిరి", "మేడ్చల్-మల్కాజిగిరి", "సికింద్రాబాద్కంటోన్మెంట్"]
SEAT_SEARCH_EN = {  # Google News query per seat (English)
    71: '"Secunderabad Cantonment" OR Bowenpally OR Trimulgherry', 70: '"Secunderabad" -Cantonment',
    61: '"Jubilee Hills"', 66: 'Charminar Hyderabad', 47: 'Uppal Hyderabad', 4: 'Mancherial', 2: 'Chennur Mancherial',
    3: 'Bellampalli OR Bellampally', 43: 'Medchal -Malkajgiri OR Ghatkesar OR Boduppal', 44: 'Malkajgiri -Medchal OR Neredmet OR Alwal',
    45: 'Quthbullapur OR Jeedimetla OR Gajularamaram', 46: 'Kukatpally OR KPHB', 67: 'Chandrayangutta OR Barkas',
    62: 'Sanathnagar OR "Sanath Nagar" OR Begumpet', 64: 'Karwan Hyderabad OR Tolichowki', 65: 'Goshamahal OR "Begum Bazar"',
}
SEAT_SEARCH_TE = {71: "కంటోన్మెంట్", 70: "సికింద్రాబాద్", 2: "చెన్నూర్", 66: "చార్మినార్", 61: "జూబ్లీహిల్స్"}

STATE_QUERIES_EN = [
    "Telangana water supply", "Telangana roads traffic", "Hyderabad traffic metro", "Telangana housing Indiramma",
    "Telangana jobs unemployment", "Telangana hospital health", "Telangana schools students", "Telangana power electricity",
    "Hyderabad floods drainage", "Hyderabad garbage", "Telangana police crime", "Telangana farmers", "Telangana welfare scheme",
    "Telangana guarantees", "GHMC", "HYDRAA",
]
STATE_QUERIES_TE = [
    "తెలంగాణ తాగునీరు", "హైదరాబాద్ ట్రాఫిక్", "ఇందిరమ్మ ఇళ్లు", "తెలంగాణ నిరుద్యోగ", "తెలంగాణ ఆస్పత్రి", "తెలంగాణ విద్యార్థులు",
    "తెలంగాణ విద్యుత్", "హైదరాబాద్ వరద", "తెలంగాణ రైతులు", "తెలంగాణ పథకాలు", "జీహెచ్ఎంసీ",
]
MUSI_QUERIES = [("en", '"Musi" river OR riverfront Hyderabad'), ("te", "మూసీ")]

FEEDS = [  # (name, url, telangana_only) — telangana_only=False => keep only Telangana-relevant items
    ("The Hindu — Telangana", "https://www.thehindu.com/news/national/telangana/feeder/default.rss", True),
    ("The Hindu — Hyderabad", "https://www.thehindu.com/news/cities/Hyderabad/feeder/default.rss", True),
    ("Telangana Today", "https://telanganatoday.com/feed", False),
    ("Deccan Chronicle", "https://www.deccanchronicle.com/google_feeds.xml", False),
    ("Times of India — Hyderabad", "https://timesofindia.indiatimes.com/rssfeeds/-2128816011.cms", True),
]
RELEVANT_RE = re.compile(r"\b(telangana|hyderabad|secunderabad|ghmc|hydraa|cyberabad|rachakonda|warangal|karimnagar|"
                         r"khammam|nizamabad|mancherial|medchal|sangareddy|nalgonda|adilabad|revanth|ktr|kcr|brs)\b", re.I)

# ---------------------------------------------------------------- matching helpers
ZW = re.compile(r"[\u200b\u200c\u200d\s]+")


def te_norm(s):
    return ZW.sub("", s)


def en_regex(words):
    parts = []
    for w in words:
        pre = w.endswith("*")
        w = w.rstrip("*")
        esc = r"\s*[-]?\s*".join(re.escape(x) for x in w.split())
        parts.append(r"\b" + esc + (r"\w*" if pre else r"\b"))
    return re.compile("|".join(parts), re.I)


def _strong(cid, en, te):
    weak_en, weak_te = WEAK.get(cid, ([], []))
    en2 = [w for w in en if w not in DROP_STRONG.get(cid, set()) and w not in weak_en] + ADD_STRONG.get(cid, ([], []))[0]
    te2 = [t for t in te if t not in STRONG_TE_DROP.get(cid, set()) and t not in weak_te] + ADD_STRONG.get(cid, ([], []))[1] \
        + STRONG_TE_ADD.get(cid, [])
    return en2, te2


CAT_RULES = []
WEAK_RULES = []
for _cid, _, _en, _te in CATEGORIES:
    _e, _t = _strong(_cid, _en, _te)
    CAT_RULES.append((_cid, en_regex(_e), [te_norm(t) for t in _t]))
    if _cid in WEAK:
        WEAK_RULES.append((_cid, en_regex(WEAK[_cid][0]), [te_norm(t) for t in WEAK[_cid][1]]))
NOISE_RX = en_regex(NOISE_EN)
NOISE_TE_N = [te_norm(t) for t in NOISE_TE]
NOISE_SOFT_RX = en_regex(NOISE_SOFT_EN)
NOISE_SOFT_TE_N = [te_norm(t) for t in NOISE_SOFT_TE]
NOISE_KEEP_RX = en_regex(NOISE_KEEP_EN)
TE_MASK_N = [te_norm(t) for t in TE_MASK]


def _te_masked(text):
    tn = te_norm(text)
    for m in TE_MASK_N:
        tn = tn.replace(m, "|")
    return tn


def is_noise(title):
    """sports / entertainment / astrology / lifestyle headline (not a civic issue)"""
    tn = te_norm(title)
    hit = NOISE_RX.search(title) or any(t in tn for t in NOISE_TE_N)
    if not hit:
        soft = NOISE_SOFT_RX.search(title) or any(t in tn for t in NOISE_SOFT_TE_N)
        if not soft:
            return False
        tm = _te_masked(title)
        if any(rx.search(title) or any(t in tm for t in te) for _, rx, te in CAT_RULES + WEAK_RULES):
            return False  # a real issue term is present (e.g. theft at a jewellery shop, food-safety raid at a cafe)
    return not (NOISE_KEEP_RX.search(title) or any(te_norm(t) in tn for t in NOISE_KEEP_TE))
SEAT_RULES = {ac: (en_regex(en), [te_norm(t) for t in te]) for ac, (en, te) in SEATS.items()}
STRIP_EN = re.compile("|".join(SEAT_STRIP_EN), re.I)


def categorize(text):
    """issue tags for a headline (strong terms first; weak terms only when nothing strong matched)"""
    tn = _te_masked(text)
    cats = [cid for cid, rx, te in CAT_RULES if rx.search(text) or any(t in tn for t in te)]
    if not cats:
        cats = [cid for cid, rx, te in WEAK_RULES if rx.search(text) or any(t in tn for t in te)]
    order = {c: i for i, c in enumerate(CAT_IDS)}
    return sorted(set(cats), key=order.get) or ["other"]


def seats_in(text):
    t = STRIP_EN.sub(" ", text)
    tn = te_norm(text)
    for s in SEAT_STRIP_TE:
        tn = tn.replace(te_norm(s), "")
    out = [ac for ac, (rx, te) in SEAT_RULES.items() if rx.search(t) or any(x in tn for x in te)]
    if re.search(r"secunderabad\s+(cantonment|cantt)", text, re.I) or "కంటోన్మెంట్" in tn:
        out.append(71)
    return sorted(set(out))


# ---------------------------------------------------------------- fetching
def fetch(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml,application/xml,text/xml,*/*"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                print(f"  ! fetch failed {url[:120]}: {e}", file=sys.stderr, flush=True)
                return None
            # back off harder when Google rate-limits (HTTP 429/503)
            time.sleep(float(os.environ.get("NEWS_BACKOFF", "1.5")) * (i + 1))  # Google News intermittently answers 503/429; back off and retry


def parse_date(s):
    if not s:
        return None
    try:
        d = email.utils.parsedate_to_datetime(s.strip())
    except Exception:  # noqa: BLE001
        try:
            d = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        except Exception:  # noqa: BLE001
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(IST)


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", " ", s or "")).strip()


def parse_rss(xml_bytes):
    """yield dicts: title, url, source, date, desc (desc used for tagging only, never stored)"""
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return
    for it in root.iter("item"):
        title = strip_tags(it.findtext("title") or "")
        link = (it.findtext("link") or "").strip()
        src_el = it.find("source")
        src = (src_el.text or "").strip() if src_el is not None and src_el.text else ""
        date = parse_date(it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date"))
        desc = strip_tags(it.findtext("description") or "")[:600]
        if title and link and date:
            yield {"title": title, "url": link, "source": src, "date": date, "desc": desc}


def gn_url(q, lang, start=None, end=None):
    if start:
        q = f"{q} after:{(start - dt.timedelta(days=1)).isoformat()} before:{(end + dt.timedelta(days=1)).isoformat()}"
    else:
        q = f"{q} when:7d"
    if lang == "te":
        p = {"q": q, "hl": "te-IN", "gl": "IN", "ceid": "IN:te"}
    else:
        p = {"q": q, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"}
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(p)


def clean_gn_title(title, source):
    if source and title.endswith(" - " + source):
        return title[: -len(source) - 3].strip()
    m = re.match(r"^(.*) - ([^-]{2,60})$", title)
    return m.group(1).strip() if m else title


def norm_key(title):
    t = te_norm(title.lower())
    return re.sub(r"[^\w]+", "", t)[:120]


# ---------------------------------------------------------------- week helpers
def iso_week(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def week_bounds(key):
    y, w = key.split("-W")
    mon = dt.date.fromisocalendar(int(y), int(w), 1)
    return mon, mon + dt.timedelta(days=6)


def queries():
    qs = []
    for ac in SEATS:
        en = SEAT_SEARCH_EN.get(ac) or f'"{SEATS[ac][0][0]}"'
        te = SEAT_SEARCH_TE.get(ac) or SEATS[ac][1][0]
        qs += [("seat", ac, "en", en), ("seat", ac, "te", te)]
    qs += [("state", None, "en", q) for q in STATE_QUERIES_EN]
    qs += [("state", None, "te", q) for q in STATE_QUERIES_TE]
    qs += [("musi", None, lang, q) for lang, q in MUSI_QUERIES]
    return qs


def collect_week(key, now, sleep, include_feeds, feed_cache):
    start, end = week_bounds(key)
    t0 = dt.datetime.combine(start, dt.time(0), IST)
    t1 = min(dt.datetime.combine(end, dt.time(23, 59, 59), IST), now)
    items = {}
    stats = {"queries": 0, "raw": 0, "failed": 0}

    def add(raw, via, lang, query_seat=None):
        if not (t0 <= raw["date"] <= t1):
            return
        title = clean_gn_title(raw["title"], raw["source"]) if via == "google_news" else raw["title"]
        src = raw["source"] or ""
        k = norm_key(title)
        if not k:
            return
        text = title  # headline only (v2 tagging), see the tagging-refinement notes at the top
        noise = is_noise(title)
        cats = ["other"] if noise else categorize(text)
        seats = [] if noise else seats_in(text)
        it = items.get(k)
        if it is None:
            it = items[k] = {"id": hashlib.sha1(k.encode()).hexdigest()[:12], "title": title, "url": raw["url"],
                             "source": src, "date": raw["date"].isoformat(timespec="minutes"), "lang": lang,
                             "via": [], "seats": [], "seat_match": {}, "cats": [], "noise": noise}
        if via not in it["via"]:
            it["via"].append(via)
        if via != "google_news" and "news.google.com" in it["url"]:
            it["url"] = raw["url"]  # prefer the publisher's own link
        for c in cats:
            if c not in it["cats"]:
                it["cats"].append(c)
        if len(it["cats"]) > 1 and "other" in it["cats"]:
            it["cats"].remove("other")
        for ac in seats:
            it["seat_match"][str(ac)] = "headline"
        if query_seat is not None and not noise and str(query_seat) not in it["seat_match"]:
            it["seat_match"][str(query_seat)] = "search"  # Google matched the seat name in the article
        it["seats"] = sorted(int(a) for a in it["seat_match"])

    # always use dated searches (after:/before:) so every week, live or back-filled, is fetched the same way
    for kind, ac, lang, q in queries():
        url = gn_url(q, lang, start, min(end, now.date()))
        q0 = time.time()
        data = fetch(url)
        stats["queries"] += 1
        if os.environ.get("NEWS_VERBOSE"):
            print(f"    [{stats['queries']:>3}] {time.time() - q0:5.1f}s {'FAIL' if data is None else len(data)} {kind} {ac or ''} {lang} {q[:40]}", flush=True)
        if data is None:
            stats["failed"] += 1
        else:
            for raw in parse_rss(data):
                stats["raw"] += 1
                add(raw, "google_news", lang, ac if kind == "seat" else None)
        time.sleep(sleep)
    feeds_used = []
    if include_feeds:
        for name, url, tg_only in FEEDS:
            if name not in feed_cache:
                feed_cache[name] = fetch(url)
            data = feed_cache[name]
            if data is None:
                continue
            n = 0
            for raw in parse_rss(data):
                if not tg_only and not (RELEVANT_RE.search(raw["title"] + " " + raw["desc"]) or seats_in(raw["title"])):
                    continue
                raw["source"] = raw["source"] or name.split(" — ")[0]
                before = len(items)
                add(raw, "rss", "en")
                n += len(items) - before
            feeds_used.append({"name": name, "url": url, "new_items": n})
    return list(items.values()), stats, feeds_used, (t0, t1)


def summarize(key, items, stats, feeds_used, window, now, backfill):
    def blank():
        return {"n": 0, "n_gn": 0, "cats": {c: 0 for c in CAT_IDS}, "cats_gn": {c: 0 for c in CAT_IDS}}
    state = blank()
    seats = {str(ac): blank() for ac in SEATS}
    for it in items:
        if it.get("noise"):
            continue
        gn = "google_news" in it["via"]
        targets = [state] + [seats[str(a)] for a in it["seats"]]
        for t in targets:
            t["n"] += 1
            t["n_gn"] += gn
            for c in it["cats"]:
                t["cats"][c] += 1
                t["cats_gn"][c] += gn
    items.sort(key=lambda x: x["date"], reverse=True)
    start, end = week_bounds(key)
    return {
        "week": key, "start": start.isoformat(), "end": end.isoformat(),
        "window": [window[0].isoformat(timespec="minutes"), window[1].isoformat(timespec="minutes")],
        "complete": now.date() > end, "backfilled": backfill,
        "generated_at": now.isoformat(timespec="minutes"),
        "method": "Google News RSS search (en-IN, te-IN) + publisher RSS; keyword tagging (English + Telugu). Headlines only.",
        "fetch_stats": stats, "feeds": feeds_used, "tagging": TAGGING_VERSION,
        "n_noise": sum(1 for it in items if it.get("noise")),
        "state": state, "seats": seats, "items": items,
    }


def pct_change(cur, prev):
    if prev == 0:
        return None
    return round((cur - prev) / prev, 3)


def build_latest(now):
    snaps = []
    for p in sorted(glob.glob(os.path.join(OUT, "*-W*.json"))):
        with open(p, encoding="utf-8") as f:
            snaps.append(json.load(f))
    snaps.sort(key=lambda s: s["week"])
    cur = snaps[-1]
    prev = snaps[-2] if len(snaps) > 1 else None
    weeks = [{"week": s["week"], "start": s["start"], "end": s["end"], "complete": s["complete"], "backfilled": s["backfilled"]} for s in snaps]

    def trend(get):
        return [get(s) for s in snaps]

    def scope(get_scope, seat=None):
        c = get_scope(cur)
        p = get_scope(prev) if prev else None
        cats = []
        for cid in CAT_IDS:
            cats.append({"id": cid, "label": CAT_LABEL[cid], "n": c["cats"][cid], "n_gn": c["cats_gn"][cid],
                         "prev_n_gn": p["cats_gn"][cid] if p else None,
                         "change": (c["cats_gn"][cid] - p["cats_gn"][cid]) if p else None,
                         "change_pct": pct_change(c["cats_gn"][cid], p["cats_gn"][cid]) if p else None})
        cats.sort(key=lambda x: (-x["n"], x["id"]))
        sel = [it for it in cur["items"] if not it.get("noise") and (seat is None or seat in it["seats"])]
        heads = [{k: it[k] for k in ("title", "url", "source", "date", "lang", "cats", "seats")} | (
            {"match": it["seat_match"].get(str(seat))} if seat else {}) for it in sel[: (40 if seat else 80)]]
        return {"n": c["n"], "n_gn": c["n_gn"], "prev_n_gn": p["n_gn"] if p else None,
                "change": (c["n_gn"] - p["n_gn"]) if p else None,
                "change_pct": pct_change(c["n_gn"], p["n_gn"]) if p else None,
                "categories": cats,
                "trend": [{"week": s["week"], "n": get_scope(s)["n"], "n_gn": get_scope(s)["n_gn"],
                           **{cid: get_scope(s)["cats_gn"][cid] for cid in CAT_IDS}} for s in snaps],
                "headlines": heads}
    musi = [it for it in cur["items"] if "musi" in it["cats"] and not it.get("noise")]
    latest = {
        "generated_at": now.isoformat(timespec="minutes"), "timezone": "Asia/Kolkata (IST)",
        "current_week": {k: cur[k] for k in ("week", "start", "end", "window", "complete", "backfilled")},
        "previous_week": prev["week"] if prev else None, "weeks": weeks,
        "categories": [{"id": c, "label": CAT_LABEL[c]} for c in CAT_IDS],
        "method": {
            "sources": ["Google News RSS search (English, hl=en-IN; Telugu, hl=te-IN)"] + [f["name"] + " RSS" for f in cur["feeds"]],
            "feeds": cur["feeds"],
            "tagging": f"{TAGGING_VERSION}: keyword rules in English and Telugu on the headline only. Sports, cinema/entertainment, astrology and lifestyle "
                       "headlines are filtered out as noise. Generic words (police, student, rain, lake, HYDRAA, railway ...) only tag a category when no "
                       "specific term matched; ambiguous words use phrase rules. An item can carry several issue tags. "
                       "Seat tags: seat or locality name in the headline ('headline'), or returned by a Google News search for that seat ('search').",
            "counting": "n = all de-duplicated headlines in the week; n_gn = those found via Google News search. Trends and week-over-week change use n_gn "
                        "because publisher RSS feeds only cover the last few days and are not available for back-filled weeks.",
            "stored": "Headline, link, source, date, language and tags only. No article text.",
            "caveat": "Counts measure news coverage, not public opinion. Keyword tagging is approximate; some headlines are mis-tagged.",
        },
        "state": scope(lambda s: s["state"]),
        "seats": {str(ac): scope(lambda s, a=str(ac): s["seats"][a], ac) for ac in SEATS},
        "musi": {"n": len(musi), "headlines": [{k: it[k] for k in ("title", "url", "source", "date", "lang", "cats", "seats")} for it in musi[:30]],
                 "trend": [{"week": s["week"], "n_gn": s["state"]["cats_gn"]["musi"], "n": s["state"]["cats"]["musi"]} for s in snaps]},
    }
    dump(latest, os.path.join(OUT, "latest.json"))
    dump({"weeks": weeks, "generated_at": latest["generated_at"]}, os.path.join(OUT, "index.json"))
    return latest


def retag_all():
    """Re-apply the current tagging rules to every stored weekly snapshot (headline only). Seat matches that came
    from a Google News seat search are kept unless the headline is noise; headline seat matches are recomputed."""
    now = dt.datetime.now(IST)
    for p in sorted(glob.glob(os.path.join(OUT, "*-W*.json"))):
        with open(p, encoding="utf-8") as f:
            snap = json.load(f)
        items = snap["items"]
        for it in items:
            noise = is_noise(it["title"])
            it["noise"] = noise
            it["cats"] = ["other"] if noise else categorize(it["title"])
            sm = {} if noise else {k: v for k, v in it.get("seat_match", {}).items() if v == "search"}
            if not noise:
                for ac in seats_in(it["title"]):
                    sm[str(ac)] = "headline"
            it["seat_match"] = sm
            it["seats"] = sorted(int(a) for a in sm)
        start, end = week_bounds(snap["week"])
        t0, t1 = (dt.datetime.fromisoformat(x) for x in snap["window"])
        gen = dt.datetime.fromisoformat(snap["generated_at"])
        new = summarize(snap["week"], items, snap["fetch_stats"], snap.get("feeds", []), (t0, t1), gen, snap["backfilled"])
        new["retagged_at"] = now.isoformat(timespec="minutes")
        dump(new, p)
        print(f"retagged {snap['week']}: {len(items)} items, noise {new['n_noise']}")
    latest = build_latest(now)
    print(f"latest.json: {latest['current_week']['week']} · weeks {len(latest['weeks'])}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill", type=int, default=0, help="also (re)build N weeks before the previous week")
    ap.add_argument("--sleep", type=float, default=0.8)
    ap.add_argument("--no-previous", action="store_true", help="only rebuild the current week")
    ap.add_argument("--weeks", default="", help="comma-separated ISO weeks to (re)build instead, e.g. 2026-W46,2026-W47")
    ap.add_argument("--retag", action="store_true", help="only re-apply tagging rules to stored weeks (no fetching)")
    a = ap.parse_args()
    if a.retag:
        return retag_all()
    now = dt.datetime.now(IST)
    cur = iso_week(now)
    keys = [cur]
    if not a.no_previous:
        keys.append(iso_week(now - dt.timedelta(days=7)))
    for i in range(a.backfill):
        keys.append(iso_week(now - dt.timedelta(days=7 * (i + 2))))
    if a.weeks:
        keys = [w.strip() for w in a.weeks.split(",") if w.strip()]
    feed_cache = {}
    for key in keys:
        backfill = key not in (cur, iso_week(now - dt.timedelta(days=7)))
        print(f"week {key} ({'backfill' if backfill else 'live'}) …", flush=True)
        items, stats, feeds_used, window = collect_week(key, now, a.sleep, include_feeds=True, feed_cache=feed_cache)
        snap = summarize(key, items, stats, feeds_used, window, now, backfill)
        dump(snap, os.path.join(OUT, f"{key}.json"))
        print(f"  {len(items)} items · {stats}", flush=True)
    latest = build_latest(now)
    print(f"latest.json: week {latest['current_week']['week']} · {latest['state']['n']} items · weeks {len(latest['weeks'])}")


if __name__ == "__main__":
    main()
