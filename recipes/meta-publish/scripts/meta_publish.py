#!/usr/bin/env python3
"""Publish image posts to a Facebook Page and its Instagram account with the Meta Graph API.

Standard library only. Reads credentials from a .env file (default: ./.env, or the
path in META_ENV_FILE) and never prints them.

Commands:
  token     Exchange a short-lived user token (META_USER_TOKEN) for a non-expiring
            Page token and save META_PAGE_ID, META_PAGE_TOKEN and META_IG_ID to .env.
  check     Verify the token and show the Page and Instagram account it reaches.
  publish   Publish now (Facebook and/or Instagram) or schedule (Facebook only).
  stats     Latest posts with reactions, comments and shares.

Examples:
  python3 meta_publish.py publish --image post.png --caption-fb fb.txt \
      --caption-ig ig.txt --to fb,ig --dry-run
  python3 meta_publish.py publish --image post.png --caption-fb fb.txt --to fb \
      --schedule "2026-12-16 20:00"
"""

import argparse
import json
import mimetypes
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ENV = Path(os.environ.get("META_ENV_FILE", ".env")).expanduser().resolve()

# Some Python builds on macOS ship without CA certificates; fall back to the system bundle.
_CA = "/etc/ssl/cert.pem"
SSL_CTX = ssl.create_default_context(cafile=_CA if os.path.exists(_CA) else None)


# ---------- .env ----------

def read_env():
    data = {}
    if ENV.exists():
        for line in ENV.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def save_env(changes, remove=()):
    lines = ENV.read_text().splitlines() if ENV.exists() else []
    seen, out = set(), []
    for line in lines:
        k = line.split("=", 1)[0].strip() if "=" in line and not line.lstrip().startswith("#") else None
        if k in remove:
            continue
        if k in changes:
            out.append(f"{k}={changes[k]}")
            seen.add(k)
        else:
            out.append(line)
    out += [f"{k}={v}" for k, v in changes.items() if k not in seen]
    ENV.write_text("\n".join(out) + "\n")
    ENV.chmod(0o600)


def need(env, *keys):
    missing = [k for k in keys if not env.get(k)]
    if missing:
        sys.exit(f"Missing in {ENV}: {', '.join(missing)}. See the recipe README (Setup).")


def tz(env):
    return ZoneInfo(env.get("META_TIMEZONE", "UTC"))


# ---------- HTTP ----------

def url(env, path):
    return f"https://graph.facebook.com/{env.get('META_API_VERSION', 'v23.0')}/{path.lstrip('/')}"


def _open(req):
    try:
        with urllib.request.urlopen(req, timeout=120, context=SSL_CTX) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            err = json.loads(body).get("error", {})
            msg = f"{err.get('message')} (code {err.get('code')}, subcode {err.get('error_subcode')})"
        except ValueError:
            msg = body[:500]
        sys.exit(f"Meta error {e.code}: {msg}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Meta: {e.reason}")


def get(env, path, token, **params):
    params["access_token"] = token
    return _open(urllib.request.Request(url(env, path) + "?" + urllib.parse.urlencode(params)))


def post(env, path, token, **fields):
    fields["access_token"] = token
    data = urllib.parse.urlencode({k: v for k, v in fields.items() if v is not None}).encode()
    return _open(urllib.request.Request(url(env, path), data=data, method="POST"))


def post_file(env, path, token, file, **fields):
    fields["access_token"] = token
    boundary = uuid.uuid4().hex
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
             for k, v in fields.items() if v is not None]
    ctype = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="source"; filename="{file.name}"\r\n'
                 f"Content-Type: {ctype}\r\n\r\n".encode() + file.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(url(env, path), data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    return _open(req)


# ---------- commands ----------

def cmd_token(args):
    env = read_env()
    need(env, "META_APP_ID", "META_APP_SECRET", "META_USER_TOKEN")
    long_lived = get(env, "oauth/access_token", env["META_USER_TOKEN"],
                     grant_type="fb_exchange_token", client_id=env["META_APP_ID"],
                     client_secret=env["META_APP_SECRET"], fb_exchange_token=env["META_USER_TOKEN"])
    pages = get(env, "me/accounts", long_lived["access_token"],
                fields="id,name,access_token,instagram_business_account{id,username}").get("data", [])
    if args.page:
        pages = [p for p in pages if args.page.lower() in p["name"].lower()]
    if len(pages) != 1:
        names = ", ".join(p["name"] for p in pages) or "none"
        sys.exit(f"Expected exactly one Page, found: {names}. Use --page with part of its name.")
    p = pages[0]
    ig = p.get("instagram_business_account") or {}
    changes = {"META_PAGE_ID": p["id"], "META_PAGE_TOKEN": p["access_token"]}
    if ig.get("id"):
        changes["META_IG_ID"] = ig["id"]
    save_env(changes, remove=("META_USER_TOKEN",))
    print(f"Done. Page: {p['name']}.")
    print(f"Instagram: @{ig['username']}." if ig else "Instagram: no professional account linked to the Page yet.")
    print("Page token saved to .env; the short-lived user token was removed.")


def cmd_check(args):
    env = read_env()
    need(env, "META_PAGE_ID", "META_PAGE_TOKEN")
    page = get(env, env["META_PAGE_ID"], env["META_PAGE_TOKEN"], fields="name,followers_count")
    print(f"Page: {page.get('name')} · {page.get('followers_count', '?')} followers")
    if env.get("META_IG_ID"):
        ig = get(env, env["META_IG_ID"], env["META_PAGE_TOKEN"], fields="username,followers_count,media_count")
        print(f"Instagram: @{ig.get('username')} · {ig.get('followers_count', '?')} followers · {ig.get('media_count', 0)} posts")
    else:
        print("Instagram: not linked (no META_IG_ID; run 'token' again after linking it).")


def read_caption(path):
    if not path:
        return None
    text = Path(path).read_text().strip()
    if not text:
        sys.exit(f"Caption file {path} is empty.")
    return text


def cmd_publish(args):
    env = read_env()
    need(env, "META_PAGE_ID", "META_PAGE_TOKEN")
    targets = {t.strip() for t in args.to.split(",") if t.strip()}
    if not targets or not targets <= {"fb", "ig"}:
        sys.exit("--to must be fb, ig or fb,ig")
    image = Path(args.image).expanduser().resolve()
    if not image.exists():
        sys.exit(f"Image not found: {image}")
    cap_fb = read_caption(args.caption_fb)
    cap_ig = read_caption(args.caption_ig) or cap_fb
    if "fb" in targets and not cap_fb:
        sys.exit("Missing --caption-fb")
    if "ig" in targets:
        need(env, "META_IG_ID")
        if not cap_ig:
            sys.exit("Missing --caption-ig")
        if len(cap_ig) > 2200:
            sys.exit(f"Instagram caption is {len(cap_ig)} characters; the limit is 2200.")

    when = None
    if args.schedule:
        when = datetime.strptime(args.schedule, "%Y-%m-%d %H:%M").replace(tzinfo=tz(env))
        if (when - datetime.now(tz(env))).total_seconds() < 15 * 60:
            sys.exit("Scheduled time must be at least 15 minutes in the future.")
        if "ig" in targets:
            sys.exit("The Instagram API cannot schedule. Schedule Instagram in Meta Business Suite, "
                     "or publish it now with --to ig.")

    print(f"Image: {image.name}")
    print(f"To: {', '.join(sorted(targets))}" + (f" · scheduled for {args.schedule} ({tz(env)})" if when else " · now"))
    if args.dry_run:
        print("\n--- Facebook caption ---\n" + (cap_fb or "(n/a)"))
        if "ig" in targets:
            print("\n--- Instagram caption ---\n" + cap_ig)
        print("\nDry run: nothing was published.")
        return

    token, page = env["META_PAGE_TOKEN"], env["META_PAGE_ID"]
    # Upload unpublished: used by the Facebook post and as a public image URL for Instagram.
    photo_id = post_file(env, f"{page}/photos", token, image, published="false")["id"]

    if "fb" in targets:
        fields = {"message": cap_fb, "attached_media": json.dumps([{"media_fbid": photo_id}])}
        if when:
            fields.update(published="false", scheduled_publish_time=str(int(when.timestamp())))
        res = post(env, f"{page}/feed", token, **fields)
        link = get(env, res["id"], token, fields="permalink_url").get("permalink_url", res["id"])
        print(("Facebook scheduled: " if when else "Facebook published: ") + link)

    if "ig" in targets:
        image_url = get(env, photo_id, token, fields="images")["images"][0]["source"]
        ig = env["META_IG_ID"]
        container = post(env, f"{ig}/media", token, image_url=image_url, caption=cap_ig)["id"]
        for _ in range(30):
            status = get(env, container, token, fields="status_code").get("status_code")
            if status == "FINISHED":
                break
            if status == "ERROR":
                sys.exit("Instagram could not process the image.")
            time.sleep(2)
        media = post(env, f"{ig}/media_publish", token, creation_id=container)["id"]
        print("Instagram published: " + get(env, media, token, fields="permalink").get("permalink", media))


def cmd_stats(args):
    env = read_env()
    need(env, "META_PAGE_ID", "META_PAGE_TOKEN")
    token, zone = env["META_PAGE_TOKEN"], tz(env)

    def when(ts):
        return datetime.fromisoformat(ts.replace("+0000", "+00:00")).astimezone(zone)

    posts = get(env, f"{env['META_PAGE_ID']}/published_posts", token, limit=args.n,
                fields="created_time,message,permalink_url,reactions.summary(true).limit(0),"
                       "comments.summary(true).limit(0),shares").get("data", [])
    print("FACEBOOK")
    for p in posts:
        r = p.get("reactions", {}).get("summary", {}).get("total_count", 0)
        c = p.get("comments", {}).get("summary", {}).get("total_count", 0)
        s = p.get("shares", {}).get("count", 0)
        title = (p.get("message") or "").split("\n")[0][:60]
        print(f"  {when(p['created_time']):%Y-%m-%d %H:%M} · {r} reactions · {c} comments · {s} shares · {title}")
        print(f"    {p.get('permalink_url', '')}")
    if env.get("META_IG_ID"):
        media = get(env, f"{env['META_IG_ID']}/media", token, limit=args.n,
                    fields="timestamp,caption,like_count,comments_count,permalink").get("data", [])
        print("INSTAGRAM")
        for m in media:
            title = (m.get("caption") or "").split("\n")[0][:60]
            print(f"  {when(m['timestamp']):%Y-%m-%d %H:%M} · {m.get('like_count', 0)} likes · "
                  f"{m.get('comments_count', 0)} comments · {title}")
            print(f"    {m.get('permalink', '')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("token", help="get a non-expiring Page token")
    t.add_argument("--page", help="part of the Page name, if you manage several")
    t.set_defaults(f=cmd_token)
    sub.add_parser("check", help="verify credentials").set_defaults(f=cmd_check)
    p = sub.add_parser("publish", help="publish or schedule an image post")
    p.add_argument("--image", required=True)
    p.add_argument("--caption-fb", help="file with the Facebook caption")
    p.add_argument("--caption-ig", help="file with the Instagram caption (defaults to the Facebook one)")
    p.add_argument("--to", default="fb,ig", help="fb, ig or fb,ig")
    p.add_argument("--schedule", help='"YYYY-MM-DD HH:MM" in META_TIMEZONE (Facebook only)')
    p.add_argument("--dry-run", action="store_true", help="show what would happen without publishing")
    p.set_defaults(f=cmd_publish)
    s = sub.add_parser("stats", help="latest posts with engagement")
    s.add_argument("-n", type=int, default=5)
    s.set_defaults(f=cmd_stats)
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
