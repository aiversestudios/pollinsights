"""Jobs SUPPLY side near our 23 seats: industrial estates, IT SEZs / IT parks, ITIs and large employers.

Curated from official lists (links below). Seat (AC) assignment uses the locality named in the source, checked
against the polling-station names/addresses of our booths (pipeline/build_jobs.py reports the basis).
Facts are copied from the source as published (plots, acres, manpower ...) with the source's date; nothing is
estimated here. Principal names / phone numbers in the ITI list are deliberately NOT copied.
"""

SOURCES = {
    "tgiic_medchal": {"title": "District Industrial Profile — Medchal-Malkajgiri (TSIIC industrial estates: plots, acres, occupancy)",
                      "publisher": "Industries Department, Govt of Telangana", "url": "https://industries.telangana.gov.in/Library/DistrictNew/MEDCHAL.pdf",
                      "date": "2019-02 (PDF dated 14 Feb 2019)"},
    "dic_hyderabad": {"title": "District Profile — Hyderabad (industrial estates, large enterprises)", "publisher": "District Industries Centre, Hyderabad",
                      "url": "https://industries.telangana.gov.in/Library/DistrictNew/HYDERABAD.pdf", "date": "2019-02 (PDF dated 14 Feb 2019)"},
    "dic_mancherial": {"title": "District Profile — Mancherial (large enterprises with manpower, land bank)", "publisher": "District Industries Centre, Mancherial",
                       "url": "https://industries.telangana.gov.in/Library/DistrictNew/MANCHERIAL.pdf", "date": "2019-02 (PDF dated 14 Feb 2019)"},
    "iti_list_2025": {"title": "ITI Admissions 2025 — Annexure-I: List of ATCs, Government ITIs and Private ITIs in Telangana",
                      "publisher": "Department of Employment & Training, Govt of Telangana", "url": "https://iti.telangana.gov.in/assets/pdf2025/Annexure-I.pdf",
                      "date": "2025"},
    "sez_operational": {"title": "List of Operational SEZs (280)", "publisher": "Department of Commerce, Govt of India (SEZ India)",
                        "url": "https://sezindia.gov.in/sites/default/files/operational_SEZ/Operational_SEZs_280.pdf", "date": "2024-05-31"},
    "tt_it_towers": {"title": "Telangana: Congress government ignores construction of IT Towers at Kandlakoya, Malakpet", "publisher": "Telangana Today",
                     "url": "https://telanganatoday.com/telangana-congress-government-ignores-construction-of-it-towers-at-kandlakoya-malakpet", "date": "2025-04-06"},
    "hm_kandlakoya": {"title": "North Hyderabad IT hub dream on hold as Kandlakoya IT park faces delays", "publisher": "Hyderabad Mail",
                      "url": "https://hyderabadmail.com/kandlakoya-it-park-north-hyderabad-stalled-approval-delays/", "date": "2026-01-12"},
}


def _e(id, kind, name, locality, district, ac, basis, src, status="operational", facts=None, note=None):
    return {"id": id, "kind": kind, "name": name, "locality": locality, "district": district, "ac_nos": ac, "ac_basis": basis,
            "status": status, "facts": facts or {}, "note": note, "sources": src}


MED = "Medchal Malkajgiri"
HYD = "Hyderabad"
MAN = "Mancherial"
BOOTHS = "Locality appears in the polling-station names of this seat's booths"

ENTRIES = [
    # ---------------- TSIIC / TGIIC industrial estates (Medchal-Malkajgiri profile, plots / acres as published)
    *[_e(f"ie-jeedimetla-{p.lower()}", "industrial_estate", f"IDA Jeedimetla Phase-{p}", "Jeedimetla", MED, [45], BOOTHS + " (276 booths mention Jeedimetla).",
         ["tgiic_medchal"], facts={"plots": pl, "acres": ac, "plots_occupied": oc})
      for p, pl, ac, oc in [("I", 206, 209.8, 206), ("III", 124, 87.02, 124), ("IV", 98, 69.06, 98), ("V", 100, 53.1, 100), ("VI", 33, 15.0, 0)]],
    _e("ie-gajularamaram-aleap", "industrial_estate", "ALEAP Industrial Estate, Gajularamaram", "Gajularamaram", MED, [45], BOOTHS + ".", ["tgiic_medchal"],
       facts={"plots": 136, "acres": 32, "plots_occupied": 136}, note="ALEAP: women entrepreneurs' industrial estate."),
    _e("ie-medchal", "industrial_estate", "IDA Medchal", "Medchal", MED, [43], "Medchal town.", ["tgiic_medchal"], facts={"plots": 130, "acres": 69.73, "plots_occupied": 130}),
    _e("ie-gundlapochampally", "industrial_estate", "AEP Gundlapochampally", "Gundlapochampally", MED, [43], BOOTHS + ".", ["tgiic_medchal"],
       facts={"plots": 121, "acres": 226.56, "plots_occupied": 121}),
    _e("ie-kukatpally", "industrial_estate", "IDA Kukatpally", "Kukatpally", MED, [46], BOOTHS + ".", ["tgiic_medchal"], facts={"plots": 76, "acres": 72.07, "plots_occupied": 76}),
    _e("ie-kukatpally-ie", "industrial_estate", "IE Kukatpally", "Kukatpally", MED, [46], BOOTHS + ".", ["tgiic_medchal"],
       facts={"plots": 2, "acres": 20.47, "plots_occupied": 2, "sheds": 132, "sheds_occupied": 132}),
    *[_e(f"ie-balanagar-{i}", "industrial_estate", n, "Balanagar", MED, [45, 46], "Balanagar appears in booth names of both Quthbullapur (50) and Kukatpally (36).",
         ["tgiic_medchal"], facts=f)
      for i, (n, f) in enumerate([("APIE / SIE Balanagar", {"plots": 155, "acres": 102.38, "plots_occupied": 155}),
                                  ("CIE Balanagar Ph-I", {"plots": 60, "acres": 47, "plots_occupied": 60}),
                                  ("CIE Balanagar Ph-II (Gandhi Nagar)", {"plots": 103, "acres": 106.787, "plots_occupied": 103}),
                                  ("SVCIE Balanagar", {"plots": 160, "acres": 52, "plots_occupied": 160}),
                                  ("TIE Balanagar", {"plots": 41, "acres": 24.8, "plots_occupied": 41}),
                                  ("IDA Balanagar", {"plots": 60, "acres": 49.94, "plots_occupied": 60}),
                                  ("SIE Balanagar", {"plots": 10, "acres": 6, "plots_occupied": 10})])],
    _e("ie-moulali", "industrial_estate", "IE Moulali", "Moula Ali", MED, [44], BOOTHS + " (Moula Ali: 42 booths in Malkajgiri).", ["tgiic_medchal"],
       facts={"plots": 74, "acres": 45.77, "plots_occupied": 74}),
    _e("ie-ida-moulali", "industrial_estate", "IDA Moulali", "Moula Ali", MED, [44], BOOTHS + ".", ["tgiic_medchal"],
       facts={"plots": 36, "acres": 152.31, "plots_occupied": 36, "sheds": 14, "sheds_occupied": 14}),
    _e("ie-nacharam", "industrial_estate", "IDA Nacharam", "Nacharam", MED, [47], BOOTHS + " (95 booths).", ["tgiic_medchal"], facts={"plots": 422, "acres": 526.08, "plots_occupied": 422}),
    _e("ie-uppal", "industrial_estate", "IDA Uppal", "Uppal", MED, [47], BOOTHS + ".", ["tgiic_medchal"], facts={"plots": 110, "acres": 340.2, "plots_occupied": 110}),
    _e("ie-mallapur", "industrial_estate", "IDA Mallapur", "Mallapur", MED, [47], BOOTHS + ".", ["tgiic_medchal"], facts={"plots": 198, "acres": 113.38, "plots_occupied": 198}),
    _e("ie-kushaiguda", "industrial_estate", "Electronic Complex (EC) Kushaiguda", "Kushaiguda", MED, [47], BOOTHS + " (97 booths).", ["tgiic_medchal"],
       facts={"plots": 122, "acres": 30.68, "plots_occupied": 122}),
    *[_e(f"ie-cherlapally-{p.lower().replace(' ', '-').replace('(', '').replace(')', '')}", "industrial_estate", f"IDA Cherlapally Ph-{p}", "Cherlapally", MED, [47],
         BOOTHS + " (Cherlapally / Kapra area).", ["tgiic_medchal"], facts=f)
      for p, f in [("I", {"plots": 79, "acres": 96.80, "plots_occupied": 79, "sheds": 34, "sheds_occupied": 34}),
                   ("II", {"plots": 424, "acres": 441.08, "plots_occupied": 424, "sheds": 72, "sheds_occupied": 72}),
                   ("II (Extn)", {"plots": 32, "acres": 26.23, "plots_occupied": 32}),
                   ("III", {"plots": 159, "acres": 135.35, "plots_occupied": 159, "sheds": 6, "sheds_occupied": 6}),
                   ("IV", {"plots": 72, "acres": 22.40, "plots_occupied": 72, "sheds": 10, "sheds_occupied": 10}),
                   ("V", {"plots": 80, "acres": 66.12, "plots_occupied": 80})]],
    _e("ie-sp-biotech-1", "industrial_estate", "SP Biotech Park Ph-I (Genome Valley)", "Turkapally / Shamirpet", MED, [43], "Genome Valley, Shamirpet mandal (Medchal AC).",
       ["tgiic_medchal"], facts={"plots": 18, "acres": 145.0, "plots_occupied": 18}),
    _e("ie-sp-biotech-2", "industrial_estate", "SP Biotech Park Ph-II (Genome Valley)", "Turkapally / Shamirpet", MED, [43], "Genome Valley, Shamirpet mandal (Medchal AC).",
       ["tgiic_medchal"], facts={"plots": 10, "acres": 165.0, "plots_occupied": 10}),
    _e("ie-icici-knowledge-park", "industrial_estate", "ICICI Knowledge Park (Genome Valley)", "Turkapally / Shamirpet", MED, [43], "Genome Valley, Shamirpet mandal (Medchal AC).",
       ["tgiic_medchal"], facts={"plots": 28, "acres": 200, "plots_occupied": 28}),
    # Hyderabad district: three industrial estates (full occupancy, no plot table in the profile)
    _e("ie-sanathnagar", "industrial_estate", "Industrial Estate Sanathnagar", "Sanathnagar", HYD, [62], BOOTHS + ".", ["dic_hyderabad"], facts={"occupancy": "full (as stated)"}),
    _e("ie-azamabad", "industrial_estate", "Industrial Estate Azamabad", "Azamabad", HYD, [57], BOOTHS + " (Azamabad: 7 booths in Musheerabad).", ["dic_hyderabad"],
       facts={"occupancy": "full (as stated)"}),
    _e("ie-chandulal-baradari", "industrial_estate", "Industrial Estate Chandulal Baradari", "Chandulal Baradari", HYD, [69], BOOTHS + " (7 booths in Bahadurpura).",
       ["dic_hyderabad"], facts={"occupancy": "full (as stated)"}),
    # ---------------- IT / biotech SEZs (operational list, May 2024)
    _e("sez-nsl-uppal", "it_sez", "NSL SEZ (Hyd) Pvt Ltd — IT/ITES SEZ, IDA Uppal", "IDA Uppal", MED, [47], "Located inside IDA Uppal.", ["sez_operational"]),
    _e("sez-infosys-pocharam", "it_sez", "Infosys Ltd — IT SEZ, Pocharam", "Pocharam, Ghatkesar mandal", MED, [43], BOOTHS + " (Pocharam: 33 booths in Medchal).", ["sez_operational"]),
    _e("sez-genome-valley", "it_sez", "TSIIC Biotechnology SEZ, Genome Valley (Lalgadi Malakpet, Shameerpet)", "Shamirpet", MED, [43], "Shamirpet mandal (Medchal AC).",
       ["sez_operational"], note="Biotechnology SEZ (not IT), listed for completeness."),
    # ---------------- IT parks / towers (announced; status from news)
    _e("itp-kandlakoya", "it_park", "Kandlakoya IT Tower / Gateway IT Park (Kompally)", "Kandlakoya, Medchal mandal", MED, [43, 45],
       "Kandlakoya / Kompally appear in booth names of Medchal (1) and Quthbullapur (18).", ["tt_it_towers", "hm_kandlakoya"], status="delayed",
       facts={"foundation": "Feb 2022", "land_acres": "over 8 (TGIIC, Survey no 125)", "min_development_cost_inr_crore": 500, "claimed_jobs": "30,000 (association claim)"},
       note="Status: Apr 2025 and Jan 2026 reports say work and approvals are delayed. The 30,000-jobs figure is the local IT association's claim, not an official estimate."),
    _e("itp-malakpet", "it_park", "Malakpet IT Tower", "Malakpet", HYD, [58], "Malakpet (197 booths mention Malakpet).", ["tt_it_towers"], status="delayed",
       facts={"foundation": "2 Oct 2023"}, note="Apr 2025 report: work neglected since foundation; no later progress found."),
    # ---------------- large employers (Mancherial profile, manpower as published)
    _e("emp-sccl", "large_employer", "Singareni Collieries Company Ltd (coal mining)", "Srirampur, Mandamarri, Bellampally", MAN, [2, 3, 4],
       "Mines named in Srirampur (Mancherial AC), Mandamarri (Chennur AC) and Bellampally.", ["dic_mancherial"], facts={"manpower": 15000}),
    _e("emp-orient-cement", "large_employer", "Orient Cements, Devapur (Kasipet)", "Devapur, Kasipet", MAN, [3], "Kasipet mandal (Bellampalli AC).", ["dic_mancherial"],
       facts={"manpower": 1140}),
    _e("emp-mancherial-cement", "large_employer", "Mancherial Cement Company", "Mancherial", MAN, [4], "Mancherial.", ["dic_mancherial"], facts={"manpower": 609}),
]

# ---------------- ITIs (Department of Employment & Training list, 2025). type: ATC = Govt ITI upgraded to an Advanced Technology Centre
ITIS = [  # code, name, type, locality, district, ac_nos, basis
    ("GR36000019", "Govt. ITI, Mancherial", "Govt", "Mancherial", MAN, [4], "Mancherial town."),
    ("GR36000195", "Govt. ITI, Mandamarri", "Govt (ATC)", "Mandamarri", MAN, [2], BOOTHS + "."),
    ("GR36000196", "Govt. ITI, Srirampur", "Govt", "Srirampur, Naspur mandal", MAN, [4], BOOTHS + "."),
    ("PR36000058", "Shakti Private ITI, Mancherial", "Private", "Mancherial", MAN, [4], "Mancherial town."),
    ("PR36000138", "Albert Private ITI, Bellampally", "Private", "Bellampally", MAN, [3], "Bellampally town."),
    ("PR36000145", "St. Louis Private ITI, Bellampally", "Private", "Bellampally", MAN, [3], "Bellampally town."),
    ("PR36000174", "St. Josephs Private ITI, Repallewada", "Private", "Repallewada, Tandur mandal", MAN, [3], BOOTHS + "."),
    ("PR36000215", "Sri Sai Private ITI, Mandamarri", "Private", "Mandamarri", MAN, [2], BOOTHS + "."),
    ("GU36000024", "Govt. ITI, Medchal", "Govt (ATC)", "Medchal", MED, [43], "Medchal town."),
    ("GU36000503", "Govt. ITI, Shameerpet", "Govt", "Shamirpet", MED, [43], BOOTHS + "."),
    ("GU36000122", "Govt. ITI, Alwal", "Govt (ATC)", "Lothukunta, Alwal", MED, [44], BOOTHS + "."),
    ("PR36000238", "Satya Private ITI, Keesara", "Private", "Keesara", MED, [43], BOOTHS + "."),
    ("PR36000494", "Siddartha Private ITI, Chowdariguda, Ghatkesar", "Private", "Chowdariguda, Ghatkesar", MED, [43], BOOTHS + "."),
    ("PU28000473", "Ashlesha Private ITI, Majidpur (Aliabad)", "Private", "Aliabad, Shamirpet mandal", MED, [43], BOOTHS + "."),
    ("PU36000234", "Riddhi Private ITI, Medipally", "Private", "Medipally / Peerzadiguda", MED, [43], BOOTHS + " (Medipally: 134 booths in Medchal)."),
    ("PU36000042", "Vivekananda Private ITI, Moula-Ali", "Private", "Moula Ali", MED, [44], BOOTHS + "."),
    ("PU36000114", "Sri Lalitha Private ITI, Safilguda", "Private", "Safilguda", MED, [44], BOOTHS + "."),
    ("PU36000072", "Bharath Private ITI, IDA Jeedimetla", "Private", "IDA Jeedimetla", MED, [45], BOOTHS + "."),
    ("PU36000127", "PNR Memorial Private ITI, Shapurnagar", "Private", "Shapur Nagar", MED, [45], BOOTHS + "."),
    ("PU36000143", "Kakatiya Private ITI, Bahadurpally", "Private", "Bahadurpally", MED, [45], BOOTHS + "."),
    ("PU36000115", "St. Francis Xavier's Private ITI, Balanagar (IALA)", "Private", "Balanagar", MED, [45, 46], "Balanagar: booths in Quthbullapur and Kukatpally."),
    ("PU36000083", "Nagarjuna Private ITI, Kukatpally", "Private", "Jaya Nagar, Kukatpally", MED, [46], "Kukatpally."),
    ("PU36000154", "Royal Private ITI, Mallapur, Nacharam", "Private", "Mallapur", MED, [47], BOOTHS + "."),
    ("PU36000103", "Satya Sri Private ITI, Nagole", "Private", "Nagole", MED, [], "Nagole is not in our booth names (likely LB Nagar AC); listed as near Uppal."),
    ("GU36000013", "Govt. ITI, Musheerabad", "Govt", "RTC X Roads, Musheerabad", HYD, [57], "Musheerabad."),
    ("PU36000054", "Anjuman's Omer Private ITI, Bakaram", "Private", "Bakaram, Musheerabad", HYD, [57], BOOTHS + "."),
    ("PU36000066", "Sai Krupa Private ITI, Moosarambagh", "Private", "Sripuram Colony, Malakpet", HYD, [58], BOOTHS + "."),
    ("PU36000068", "Manorama Private ITI, Malakpet", "Private", "Shalivahana Nagar, Dilsukhnagar", HYD, [58], "Shalivahana Nagar appears in 4 Malakpet booth names (not verified)."),
    ("PU36000089", "Millath Private ITI, New Malakpet", "Private", "Saleem Nagar, Malakpet", HYD, [58], BOOTHS + "."),
    ("PU36000135", "Sri Ramachandra Private ITI, Moosarambagh", "Private", "Moosarambagh", HYD, [58], BOOTHS + "."),
    ("GU36000037", "Govt. ITI, Sanathnagar", "Govt", "Czech Colony, Sanathnagar", HYD, [62], "Sanathnagar."),
    ("GU36000018", "Govt. ITI, Mallepally", "Govt (ATC)", "Vijay Nagar Colony, Mallepally", HYD, [63], BOOTHS + "."),
    ("GU36000023", "Govt. ITI, Shanthinagar", "Govt", "Shanthinagar, Vijayanagar Colony", HYD, [63], "Next to the Mallepally ITI (Nampally AC)."),
    ("GU36000056", "Govt. ITI, VN Colony", "Govt", "Shanthinagar, Vijayanagar Colony", HYD, [63], "Next to the Mallepally ITI (Nampally AC)."),
    ("GU36000506", "Govt. ITI, Khairatabad (Mallepally campus)", "Govt", "Mallepally campus", HYD, [63], "Runs from the Mallepally campus (Nampally AC)."),
    ("PU36000007", "HEH The Nizam & Allain Private ITI, Boggulakunta", "Private", "Boggulakunta, Abids", HYD, [65], BOOTHS + "."),
    ("PU36000048", "Annapoorna Private ITI, Karwan", "Private", "Ramsinghpura, Karwan", HYD, [64], "Karwan."),
    ("PU36000027", "Jaferia Private ITI, Darulshifa", "Private", "Darulshifa", HYD, [66], BOOTHS + " (3 booths in Charminar)."),
    ("GU36000021", "Govt. ITI, Old City", "Govt", "Near Zoo Park, Bahadurpura", HYD, [69], "Bahadurpura."),
    ("PU36000025", "National Institute of Crafts and Technology Private ITI, Tarnaka", "Private", "Vijayapuri Colony, Tarnaka", HYD, [70], BOOTHS + "."),
]
for code, name, typ, loc, dist, ac, basis in ITIS:
    ENTRIES.append(_e(f"iti-{code.lower()}", "iti", name, loc, dist, ac, basis, ["iti_list_2025"], facts={"iti_code": code, "type": typ}))

KINDS = {"industrial_estate": "Industrial estates / parks (TSIIC)", "it_sez": "SEZs (IT / biotech)", "it_park": "IT towers / parks (announced)",
         "iti": "ITIs (skill training)", "large_employer": "Large employers"}
