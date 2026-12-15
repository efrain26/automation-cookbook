---
name: meta-publish
description: Publish or schedule image posts to the user's Facebook Page and Instagram account with the Meta Graph API, and report reactions and comments. Use when the user says "publish this to Facebook/Instagram", "schedule this post", "post it on IG", "how did my posts do?" or "set up the Meta token".
---

# Publish to Facebook and Instagram

Script: `scripts/meta_publish.py` (Python standard library). Credentials live in `.env` (or the file in `META_ENV_FILE`).

**Never read, print or copy `.env`.** It holds tokens. If something is missing, the script names the key; ask the user to paste it themselves.

## What it can and can't do

- Facebook Page: publish now or schedule (at least 15 minutes ahead). Image + caption.
- Instagram (Business account linked to the Page): publish **now** only. The Instagram API has no scheduling; use Meta Business Suite for that.
- No personal profiles, no Groups (Meta removed the Groups API), no Marketplace.

## Publishing

1. Pick the image and write the captions to temporary files (`fb.txt`, `ig.txt`). On Instagram links aren't clickable: say "link in bio".
2. Dry run first and show the user the image, targets, time and captions:
   ```bash
   python3 scripts/meta_publish.py publish --image path/post.png \
     --caption-fb fb.txt --caption-ig ig.txt --to fb,ig --dry-run
   ```
   To schedule Facebook: `--to fb --schedule "2026-12-16 20:00"` (in `META_TIMEZONE`).
3. **Publish only after the user says yes** to that specific post. Then run the same command without `--dry-run`.
4. Give the user the links the script prints.

## Stats

```bash
python3 scripts/meta_publish.py stats -n 10
```

## First-time setup

Follow the recipe README. When the user says the `.env` has `META_APP_ID`, `META_APP_SECRET` and `META_USER_TOKEN`, run:

```bash
python3 scripts/meta_publish.py token
python3 scripts/meta_publish.py check
```
