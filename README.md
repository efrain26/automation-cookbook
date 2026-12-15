# automation-cookbook

Small, working automations born from real projects, packaged so you can drop them into your own workflow in minutes.

Each recipe is self-contained: a README with setup steps, an agent skill (works as-is with Claude Code and as plain instructions for any other AI assistant), the scripts it needs, and a `.env.example`. No secrets, no lock-in, no heavy dependencies.

## Recipes

| Recipe | What it does | Stack |
| --- | --- | --- |
| [meta-publish](recipes/meta-publish/) | Publish or schedule image posts to a Facebook Page and Instagram from your AI assistant, and pull back reactions and comments | Python stdlib · Meta Graph API |

## Using a recipe

1. Open the recipe folder and follow its README.
2. Copy `skill/` into your agent's skills folder (for Claude Code: `.claude/skills/<recipe>/` in your project, or `~/.claude/skills/<recipe>/` globally). Using another assistant? Paste `skill/SKILL.md` into its instructions.
3. Copy `.env.example` to `.env`, fill it in, and keep `.env` out of git.

## Recipe layout

```
recipes/<recipe>/
├── README.md        problem, result, setup, limits
├── skill/SKILL.md   agent instructions
├── scripts/         the code
└── .env.example     variable names only, never values
```

New recipes start from [`templates/recipe/`](templates/recipe/). See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
