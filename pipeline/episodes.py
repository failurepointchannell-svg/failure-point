"""Episode queue helpers.

  python pipeline/episodes.py next              -> prints path of the oldest episode with status "ready"
  python pipeline/episodes.py done PATH MODE    -> marks it published (MODE: private|public) with today's date
"""
import datetime as dt, glob, json, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "episodes")

if sys.argv[1] == "next":
    for p in sorted(glob.glob(os.path.join(ROOT, "*.json"))):
        if json.load(open(p)).get("status") == "ready":
            print(os.path.relpath(p)); break
elif sys.argv[1] == "done":
    p = sys.argv[2]; e = json.load(open(p))
    e["status"] = "published" if sys.argv[3] == "public" else "uploaded-private"
    e["published_on"] = dt.date.today().isoformat()
    json.dump(e, open(p, "w"), indent=1, ensure_ascii=False)
