# Contributing a recipe

## What makes a good recipe

- It solved a real problem and it works today.
- It is generic: anyone can use it after filling in their own `.env`.
- It is small: one clear job, minimal dependencies (standard library first).

## Steps

1. Copy `templates/recipe/` to `recipes/<kebab-case-name>/`.
2. Write the code and the skill **from scratch** for a generic user. Do not copy files from a private project.
3. Use placeholders everywhere: `YOUR_PAGE_ID`, `example.com`, `Acme Studio`, `~/your-project`.
4. Add the recipe to the table in the root `README.md`.
5. Run `scripts/check-secrets.sh` (the pre-commit hook runs it too).

## Never commit

- `.env` files, tokens, API keys, app secrets, private keys, certificates.
- Real account identifiers: page, user, app, phone-number or business IDs.
- Emails, phone numbers, customer or user data.
- Absolute paths from your machine, hostnames, internal domains, database URLs.
- Details of private infrastructure (servers, providers, deploy setup).
- Screenshots that were not reviewed for IDs, emails or open tabs.

If a secret ever lands in a commit: **rotate it first**, then rewrite history. A public commit should be treated as already copied.

## Setup after cloning

```bash
git config core.hooksPath .githooks
```

This enables the pre-commit secret check. It uses [gitleaks](https://github.com/gitleaks/gitleaks) when installed, plus extra patterns, plus an optional private denylist at `~/.config/automation-cookbook/denylist.txt` (one word per line: your project names, IDs, domains). The denylist never goes in the repo.
