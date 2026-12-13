# Context Weigh

**"Is my Claude chat getting too heavy?"**

Replies are slower than last week. Your usage runs out before the day does. You suspect the chat is too long, but nothing shows you how long.

Context Weigh shows you the number. It is free.

**Want more?** [Context Fold Kit](https://vivastory4.gumroad.com/l/context-fold-kit?utm_source=github-readme&utm_campaign=context-weigh) is the careful way to fold a heavy chat, $12 one-time. Or get [all 16 Pro tools for $49](https://vivastory4.gumroad.com/l/pro-everything?utm_source=github-readme&utm_campaign=bundle), one payment.

<img src="docs/weigh-output.png" width="760" alt="Context Weigh answering 'How heavy is this chat?' on one of our own work chats: about 273,000 tokens re-read per reply, verdict HEAVY">

*Real output on one of our own work chats. It was re-reading about 273,000 tokens on every reply.*

## Why long chats get slow

Claude re-reads the whole chat every time it answers. The longer the chat, the more it reads on each reply. That reading is counted in tokens. (A token is a small piece of a word. Your usage limit is measured in tokens.)

When we weighed one of our own chats, Claude was re-reading about 305,000 tokens on every single reply.

## How you use it

You type plain sentences to Claude. Your agent does the rest.

1. **Install it once.** Download this repository (the green **Code** button, then **Download ZIP**) and unzip it in your Downloads folder. Open Claude Desktop (the Code tab) or Claude Code and type:
   `Install Context Weigh from my Downloads so it works in all my chats.`
   (For Claude: copy skills/context-weigh into ~/.claude/skills/)
2. **Ask.** In any chat, type:
   `How heavy is this chat? Use Context Weigh.`

Your agent answers in plain words:

- **Latest**: how many tokens Claude re-reads on each reply right now
- **Peak**: the highest it has been
- **Trend**: climbing, flat, or lighter after a fold
- **Light or heavy**: heavy starts at about 100,000 tokens per reply

## Want to fold it carefully?

A heavy chat gets light again when you fold it: Claude squeezes it into a short summary, or you start a fresh chat. The worry is what the summary drops. A decision from last Tuesday. The reason behind it.

[Context Fold Kit](https://vivastory4.gumroad.com/l/context-fold-kit?utm_source=github-readme) is the careful way to fold. It adds:

- **Notes of your decisions.** Your agent writes down what was decided and why, before anything gets squeezed.
- **A full copy you can search.** The whole old chat is saved, and your agent can look up old details by word.
- **A memory quiz with a score.** The fresh chat answers questions about the old one, and you see how many it got right.

Get it here: https://vivastory4.gumroad.com/l/context-fold-kit?utm_source=github-readme

**Want every Pro tool?** [Pro - Everything](https://vivastory4.gumroad.com/l/pro-everything?utm_source=github-readme&utm_campaign=bundle) puts all 16 in one bundle for $49, one payment.

## Good to know

- **It needs Python 3.9 or newer.** Python is a free program many tools use. Your agent checks if you have it. If you don't, it asks first and then helps you install it.
- **The helper runs on your own computer and only reads your chat file.**
- **It works on Windows and Mac.**

## For the curious

| Path | What it is |
|---|---|
| `skills/context-weigh/SKILL.md` | The steps your agent follows. |
| `skills/context-weigh/weigh.py` | The small program it runs. Standard Python only, nothing extra to download. |
| `tests/test_weigh.py` | Builds a pretend chat and weighs it. Run it from this folder with `python -B -I -X utf8 tests/test_weigh.py`. |

MIT License. See `LICENSE`.
