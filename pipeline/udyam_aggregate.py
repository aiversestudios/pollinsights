#!/usr/bin/env python3
"""Aggregate the Telangana Industries Dept. Udyam (MSME) registration exports to counts only.

Source: https://industries.telangana.gov.in/UDYAMDATA_FYEAR.aspx  (Udyam Data <FY>.xlsx, one row per registration)
The raw files contain enterprise / owner details (names, phones, e-mails). They are read locally and NEVER copied
into the app: this script keeps only counts per district and per PIN code. Social category is ignored entirely.

Usage: python pipeline/udyam_aggregate.py --src /workspace/telangana-jobs-src/udyam --out /workspace/telangana-jobs-src/udyam_agg.json
Needs openpyxl.
"""
import argparse, glob, json, os, re
from collections import defaultdict
import openpyxl


def blank():
    return {"registrations": 0, "reported_employment": 0, "women_owned": 0,
            "micro": 0, "small": 0, "medium": 0, "manufacturing": 0, "services": 0, "trading": 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="/workspace/telangana-jobs-src/udyam")
    ap.add_argument("--out", default="/workspace/telangana-jobs-src/udyam_agg.json")
    a = ap.parse_args()
    dist = defaultdict(blank); pin = defaultdict(blank); years = {}
    for p in sorted(glob.glob(os.path.join(a.src, "*.xlsx"))):
        fy = os.path.basename(p)[:-5]
        wb = openpyxl.load_workbook(p, read_only=True)
        n = 0
        for ws in wb.worksheets:
            rows = ws.iter_rows(values_only=True)
            hdr = None
            for r in rows:
                if hdr is None:
                    keys = {re.sub(r"[^A-Z0-9]", "", str(x).upper()): i for i, x in enumerate(r or []) if x is not None}
                    if "PINCODE" in keys and ("DISTRICT" in keys or "DISTRICTNAME" in keys):
                        hdr = keys
                    continue
                def g(*ks):
                    for k in ks:
                        i = hdr.get(k)
                        if i is not None and i < len(r) and r[i] not in (None, ""):
                            return r[i]
                    return None
                st = str(g("STATENAME", "STATE") or "TELANGANA").upper()
                if not st.isdigit() and "TELANGANA" not in st:
                    continue
                d = re.sub(r"[\s-]+", " ", str(g("DISTRICTNAME", "DISTRICT") or "UNKNOWN").strip().upper())
                if d.isdigit():
                    d = "UNKNOWN"
                d = {"RANGAREDDY": "RANGA REDDI", "RANGA REDDY": "RANGA REDDI", "MEDCHAL": "MEDCHAL MALKAJGIRI"}.get(d, d)
                pc = re.sub(r"\D", "", str(g("PINCODE") or ""))[:6]
                try:
                    emp = int(float(g("TOTALEMP", "EMPLOYMENT") or 0))
                except ValueError:
                    emp = 0
                emp = max(0, min(emp, 100000))
                women = str(g("GENDER") or "").strip().lower().startswith("f")
                et = str(g("ENTERPRISETYPE") or "").strip().lower()
                act = str(g("MAJORACTIVITY") or "").strip().lower()
                for bucket in (dist[d], pin[pc] if len(pc) == 6 else None):
                    if bucket is None:
                        continue
                    bucket["registrations"] += 1
                    bucket["reported_employment"] += emp
                    bucket["women_owned"] += women
                    if et in ("micro", "small", "medium"):
                        bucket[et] += 1
                    for k in ("manufacturing", "services", "trading"):
                        if act.startswith(k[:5]):
                            bucket[k] += 1
                n += 1
        years[fy] = n
        print(fy, n, flush=True)
    out = {"source": {"title": "Telangana Industries Department — Udyam registration data (FY files)",
                      "url": "https://industries.telangana.gov.in/UDYAMDATA_FYEAR.aspx", "files": sorted(years)},
           "rows_per_file": years, "district": dist, "pincode": pin}
    with open(a.out, "w") as f:
        json.dump(out, f)
    print("wrote", a.out, sum(years.values()), "rows")


if __name__ == "__main__":
    main()
