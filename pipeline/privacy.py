"""Shared privacy guard for every file written to public/data (aggregates only, no personal data)."""
import json, os, re, sys

FORBIDDEN_KEYS = {"name_voter", "epic", "relation_name", "house_no", "raw_text", "serial_no", "page",
                  "article_text", "full_text"}
EPIC_RE = re.compile(r"[A-Z]{3}\d{7}")


def check_privacy(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS:
                raise SystemExit(f"PRIVACY VIOLATION key {k} at {path}")
            check_privacy(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            check_privacy(v, f"{path}[{i}]")
    elif isinstance(obj, str) and EPIC_RE.fullmatch(obj):
        raise SystemExit(f"PRIVACY VIOLATION EPIC-like value at {path}")


def dump(obj, path, indent=None):
    check_privacy(obj)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":"))
    os.replace(tmp, path)


if __name__ == "__main__":
    # scan a directory tree (default public/data) — used by CI before deploy
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "data")
    n = 0
    for d, _, files in os.walk(root):
        for fn in files:
            if fn.endswith(".json"):
                p = os.path.join(d, fn)
                with open(p, encoding="utf-8") as f:
                    check_privacy(json.load(f), p)
                n += 1
    print(f"privacy check OK: {n} JSON files under {root}")
