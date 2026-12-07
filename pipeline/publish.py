"""Publishes a built episode through Upload-Post (https://docs.upload-post.com/api/upload-video/).

Long video -> YouTube. Each Short -> YouTube Shorts, TikTok, Instagram Reels.

Environment:
  UPLOAD_POST_API_KEY   API key (GitHub secret). Without it the script only prints what it would post.
  UPLOAD_POST_USER      Upload-Post profile name that has the 3 accounts connected.
  PUBLISH_MODE          "private" (default): YouTube private, TikTok only-me, Instagram skipped
                        (Instagram has no private posts). "public": everything public.
  SHORT_GAP_HOURS       hours between the two Shorts (default 6).

Usage: python pipeline/publish.py out/0001-ariane-5_manifest.json
"""
import datetime as dt, json, os, sys
import requests

API = "https://api.upload-post.com/api/upload"


def post(fields, files):
    key = os.environ.get("UPLOAD_POST_API_KEY")
    if not key:
        print("DRY RUN (no UPLOAD_POST_API_KEY):", json.dumps(fields, indent=1)[:1200], list(files))
        return {"dry_run": True}
    data = []
    for k, v in fields.items():
        for item in (v if isinstance(v, list) else [v]):
            data.append((k, str(item).lower() if isinstance(item, bool) else str(item)))
    opened = {k: open(p, "rb") for k, p in files.items()}
    try:
        r = requests.post(API, headers={"Authorization": f"Apikey {key}"}, data=data, files=opened, timeout=900)
    finally:
        for f in opened.values():
            f.close()
    print(r.status_code, r.text[:800])
    r.raise_for_status()
    return r.json()


def main():
    man_path = sys.argv[1]
    d = os.path.dirname(os.path.abspath(man_path))
    m = json.load(open(man_path))
    user = os.environ.get("UPLOAD_POST_USER", "failurepoint")
    public = os.environ.get("PUBLISH_MODE", "private") == "public"
    gap = float(os.environ.get("SHORT_GAP_HOURS", "6"))
    results = {}

    lg = m["long"]
    results["long"] = post({
        "user": user, "platform[]": ["youtube"], "title": lg["title"][:100],
        "youtube_description": lg["description"][:4900], "tags[]": lg["tags"],
        "privacyStatus": "public" if public else "private", "categoryId": "27",
        "selfDeclaredMadeForKids": False, "async_upload": True,
    }, {"video": f"{d}/{lg['file']}", "thumbnail": f"{d}/{lg['thumbnail']}"})

    now = dt.datetime.now(dt.timezone.utc)
    for i, sh in enumerate(m["shorts"]):
        platforms = ["youtube", "tiktok"] + (["instagram"] if public else [])
        caption = f"{sh['title']} #shorts #engineering #history"
        fields = {
            "user": user, "platform[]": platforms, "title": sh["title"][:90] + " #shorts",
            "youtube_description": f"{sh['title']}. Full story: {lg['title']} on the channel.",
            "privacyStatus": "public" if public else "private",
            "tiktok_title": caption, "privacy_level": "PUBLIC_TO_EVERYONE" if public else "SELF_ONLY",
            "is_aigc": True, "instagram_description": caption, "media_type": "REELS",
            "async_upload": True,
        }
        if i > 0 and public:
            fields["scheduled_date"] = (now + dt.timedelta(hours=gap * i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        results[sh["file"]] = post(fields, {"video": f"{d}/{sh['file']}"})
    json.dump(results, open(f"{d}/{m['id']}_publish_result.json", "w"), indent=1)


if __name__ == "__main__":
    main()
