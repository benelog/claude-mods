# claude-mods

Mods for Claude Code, published as one plugin marketplace.
Each mod is a plugin under `plugins/`, installed on its own.

## Mods

| Mod | What it does |
| --- | --- |
| [hud](plugins/hud) | Shows the plan, organization, model, effort, context usage, prompt-cache state and rate-limit quota in a colored line above the prompt. |

## Install

Type this at the prompt of a Claude Code terminal session:

```
/plugin install hud --marketplace benelog/claude-mods
```

Answer `y` to add the marketplace, then pick the user scope so the mod loads in every session.

## hud

Installed and running in a Claude Code session, after one turn:

![hud above the prompt of a Claude Code session](docs/hud.svg)

The line above the prompt reads like this:

```
Max 20x · personal │ claude-mods (main) │ claude-opus-5-5 (high) │ ctx 42% │ cache ✓ 96% · ttl 1h │ 5h 23.5% · 7d 7%
```

Each entry has a color of its own, taken from the theme's keys so it follows `/theme`: the plan in purple, the directory in blue and its branch in pink, the model in Claude's orange, and labels and separators in gray.
Usage is green under 50%, yellow under 80% and red from there; a cache hit is green, a miss red, and an idle expiry yellow.
The status line under the prompt draws its text as given, without colors, so the mod draws in the band above the prompt instead; a survey takes the band while it is open, and `ctrl+x ctrl+a` or the `[-]` folds it.

- The plan and organization come from `oauthAccount` in `~/.claude.json` (or `$CLAUDE_CONFIG_DIR/.claude.json`), read once when the session starts.
  A personal plan's organization, named after the account's email, shows as `personal`.
- The working directory and, inside a git repository, its current branch come from the session's `cwd` and `.git/HEAD`, read again before each model request and measurement.
- The model and effort start from `/model` and the `effortLevel` settings (`modelSettings.<model>.effortLevel` first), then follow each model request.
- Context usage and the 5-hour and 7-day quota windows come from the engine's measurements after each turn; no extra API call is made.
  The quota windows appear only on a subscription.
- The cache entry judges each main-thread request by its response's cache tokens; subagents keep caches of their own and are left out.
  `✓ 96%` is the share of the prompt read from the cache.
  `✗` marks a request that did not reuse the prefix the one before it cached, with the cause: `model changed`, `compacted`, `expired` (idle past the TTL) or `broken` (anything else, such as a changed system prompt or tool list).
  `⌛ expired` appears once the session has been idle past the TTL, before the next request pays for it.
- The engine does not report the cache TTL, so the mod works it out, from the strongest evidence it has:
  - A request: a hit after more than five idle minutes means `1h`, and a miss inside the hour after more than five idle minutes means `5m`.
  - Overage: on a subscription past a rate-limit window, requests drop to `5m`, shown as `5m (overage)`, until the window resets.
  - The GrowthBook flag `tengu_prompt_cache_1h_config` that Claude Code caches in `~/.claude.json` under `cachedGrowthBookFeatures`: its `allowlist` gives the one-hour TTL to the request sources it names, and `repl_main_thread*` covers an interactive session's main thread.
    The flag is internal to Claude Code and undocumented, so its name or shape may change; the mod then falls back to the plan.
  - The plan alone: `1h` on a subscription and `5m` otherwise, marked `?`.

## Development

```
claude plugin validate plugins/hud
claude plugin test plugins/hud
claude --plugin-dir plugins/hud
```

`scripts/capture-hud.sh` redraws `docs/hud.svg`: it runs the mod in a detached tmux session, sends one prompt (a real request), and renders the screen from the hud line down with `scripts/ansi2svg.py`.
