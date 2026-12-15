# meta-publish

Publish and schedule image posts to your Facebook Page and Instagram straight from your AI assistant, then ask it how they did.

## Why

Opening Business Suite, uploading the image, pasting two captions and picking a time gets old fast. With this recipe you tell your assistant "publish the giveaway post on Facebook and Instagram" or "schedule these three for 2, 3 and 4 pm", it shows you a dry run, and posts after you say yes.

## What you get

- Publish an image + caption to a Facebook Page, now or scheduled.
- Publish the same image to the Instagram account linked to that Page, with its own caption.
- Pull the latest posts with reactions, comments and shares.
- A non-expiring Page token, obtained once.
- One Python file, standard library only.

## Requirements

- A Facebook Page you manage.
- (Optional) An Instagram **Business** account linked to that Page.
- A Meta developer account (free) at [developers.facebook.com](https://developers.facebook.com).
- Python 3.9+.

## Setup

1. **Create a Meta app.** In developers.facebook.com → My Apps → Create App. When asked for a use case choose **Other**, then app type **Business**, and connect it to the business portfolio that owns your Page. Leave it in **development mode**: you're an admin publishing to your own Page, so no App Review is needed.
   - Tip: if you already have a production app (for example one running WhatsApp), create a separate one for this. A mistake here shouldn't put your production app at risk, and its secret shouldn't live in more places than it has to.
2. **Copy the credentials.** App settings → Basic: copy the **App ID** and **App Secret** into `.env` (start from `.env.example`).
3. **Get a user token.** Open the [Graph API Explorer](https://developers.facebook.com/tools/explorer), pick your app, choose "Get User Access Token" and add these permissions:
   `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management`, `instagram_basic`, `instagram_content_publish`.
   Generate it, select your Page (and Instagram account), and paste the token into `.env` as `META_USER_TOKEN`. It lasts about an hour, which is fine: the next step replaces it.
4. **Exchange it for a permanent Page token.**
   ```bash
   python3 scripts/meta_publish.py token
   python3 scripts/meta_publish.py check
   ```
   `token` swaps the short user token for a long-lived one, uses it to fetch your Page token (which doesn't expire), saves `META_PAGE_ID`, `META_PAGE_TOKEN` and `META_IG_ID`, and deletes the short token.
5. **Set your timezone** for scheduling, e.g. `META_TIMEZONE=America/Mexico_City`.
6. **Install the skill.** Copy `skill/` to `.claude/skills/meta-publish/` (and `scripts/` next to it), or paste `skill/SKILL.md` into your assistant's instructions.

## Usage

```bash
# dry run on both networks
python3 scripts/meta_publish.py publish --image post.png --caption-fb fb.txt --caption-ig ig.txt --to fb,ig --dry-run

# schedule on Facebook
python3 scripts/meta_publish.py publish --image post.png --caption-fb fb.txt --to fb --schedule "2026-12-16 20:00"

# results
python3 scripts/meta_publish.py stats -n 10
```

Or ask your assistant: "publish post.png on Facebook and Instagram", "schedule these for tomorrow at 8 pm", "how did last week's posts do?".

## Limits

- **Instagram can't be scheduled through the API.** Facebook accepts a future publish time; Instagram's publishing API only publishes now. Business Suite can schedule Instagram because it uses Meta's internal systems. Tools like Buffer schedule Instagram by holding the post on their servers and publishing it at the right time.
- **Instagram needs a public image URL.** The script uploads the image to your Page as an unpublished photo and hands that URL to Instagram, so you don't need hosting.
- **No personal profiles, Groups or Marketplace.** The API only acts as the Page. Meta removed the Groups API in 2024.
- Replying to comments and messages from other people needs extra permissions and usually App Review; this recipe doesn't do it.

## Troubleshooting

- `CERTIFICATE_VERIFY_FAILED` on macOS: the script already falls back to `/etc/ssl/cert.pem`; if it persists, run the "Install Certificates" command that ships with python.org Python.
- `code 190`: token expired or revoked (password change, permissions removed) → repeat steps 3 and 4.
- `code 10` or `200`: a permission is missing → repeat step 3 with all permissions.
- Instagram aspect ratio error: images must be between 4:5 and 1.91:1 (1080×1080 and 1080×1350 work).
