#!/usr/bin/env python3
"""Context Weigh: how many tokens Claude re-reads on each reply in one chat.

Every reply re-reads the whole chat so far. This script reads the token counts
that Claude Code already wrote into the chat file (.jsonl) and prints the latest
number, the peak and the trend, then says "light" or "heavy".

Standard library only. The chat file is only read, never changed.
The .jsonl format is not a public contract; every reader here is defensive.
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys

__version__ = "1.0.0"
HEAVY_TOKENS = 100000
FOLD_KIT_URL = "https://vivastory4.gumroad.com/l/context-fold-kit?utm_source=github-readme"


def _d(x):
    return x if isinstance(x, dict) else {}


def _int(x):
    return x if isinstance(x, int) and not isinstance(x, bool) else 0


def default_projects_dir():
    return os.path.join(os.path.expanduser("~"), ".claude", "projects")


def project_dir_for(cwd, projects_dir):
    """Claude Code keeps a folder's chats in a folder named after the working directory."""
    return os.path.join(projects_dir, re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(cwd)))


def find_session(arg, projects_dir, cwd=None):
    """A .jsonl path, a session id (first characters are enough) or 'latest' -> path or None."""
    if arg and arg != "latest":
        if os.path.isfile(arg):
            return arg
        hits = glob.glob(os.path.join(projects_dir, "*", glob.escape(arg) + "*.jsonl"))
        return max(hits, key=os.path.getsize) if hits else None
    hits = glob.glob(os.path.join(project_dir_for(cwd or os.getcwd(), projects_dir), "*.jsonl"))
    return max(hits, key=os.path.getmtime) if hits else None


def events(path):
    """Yield (line number, dict) for every line that parses to a JSON object."""
    with open(path, "rb") as f:
        for n, raw in enumerate(f, 1):
            if not raw.lstrip().startswith(b"{"):
                continue
            try:
                ev = json.loads(raw.decode("utf-8", "replace"))
            except Exception:
                continue
            if isinstance(ev, dict):
                yield n, ev


def timestamp(ev):
    ts = ev.get("timestamp")
    if not isinstance(ts, str):
        return None
    try:
        d = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=datetime.timezone.utc)
    return d.astimezone()


def fmt_time(d):
    return d.strftime("%Y-%m-%d %H:%M") if d else "time unknown"


def call_tokens(ev):
    """(message id, tokens re-read for this call). 0 if the line is not a main-chat reply.

    Re-read tokens = fresh input + cache read + cache write. One reply can span
    several lines with the same message id; the caller de-duplicates on that id.
    """
    if ev.get("type") != "assistant" or ev.get("isSidechain"):
        return None, 0
    msg = _d(ev.get("message"))
    u = _d(msg.get("usage"))
    total = (_int(u.get("input_tokens")) + _int(u.get("cache_read_input_tokens"))
             + _int(u.get("cache_creation_input_tokens")))
    mid = msg.get("id")
    return (mid if isinstance(mid, str) else None), total


def fold_marker(ev):
    """'compact' or 'clear' if this line marks a place where the chat was folded."""
    t = ev.get("type")
    if t == "system" and ev.get("subtype") == "compact_boundary":
        return "compact"
    if t == "user":
        if ev.get("isCompactSummary"):
            return "compact"
        c = _d(ev.get("message")).get("content")
        if isinstance(c, str) and "<command-name>/clear" in c:
            return "clear"
    return None


def k(n):
    return "%.1fk" % (n / 1000.0) if n < 100000 else "%dk" % round(n / 1000.0)


def measure(path):
    """Scan a whole chat file. Returns a dict of numbers (all zero if no replies were found)."""
    calls, folds = {}, []
    fresh = True  # at least one reply since the previous fold marker
    for n, ev in events(path):
        mark = fold_marker(ev)
        if mark:
            if fresh:
                folds.append([n, timestamp(ev), mark])
            else:  # several marker lines for one fold: keep the last line
                folds[-1][0] = n
            fresh = False
            continue
        mid, tok = call_tokens(ev)
        if not tok:
            continue
        fresh = True
        key = mid or "line-%d" % n
        if key in calls:
            calls[key][2] = max(calls[key][2], tok)
        else:
            calls[key] = [n, timestamp(ev), tok]
    rows = list(calls.values())
    res = {"session": os.path.basename(path), "size_mb": round(os.path.getsize(path) / 1e6, 2),
           "calls": len(rows), "folds": len(folds), "latest": 0, "peak": 0, "calls_since_fold": 0,
           "trend": [], "growth_per_call": 0, "growth_window": 0, "latest_time": "", "peak_time": ""}
    if not rows:
        return res
    fold_line = folds[-1][0] if folds else 0
    since = [r for r in rows if r[0] > fold_line] or rows
    peak = max(rows, key=lambda r: r[2])
    res.update(latest=rows[-1][2], latest_time=fmt_time(rows[-1][1]), peak=peak[2],
               peak_time=fmt_time(peak[1]), calls_since_fold=len(since))
    parts = min(6, len(since))  # trend: up to 6 averages across the replies since the last fold
    step = len(since) / parts
    for i in range(parts):
        chunk = since[int(i * step):max(int((i + 1) * step), int(i * step) + 1)]
        res["trend"].append(round(sum(r[2] for r in chunk) / len(chunk)))
    recent = since[-20:]
    if len(recent) > 1:
        res["growth_per_call"] = round((recent[-1][2] - recent[0][2]) / (len(recent) - 1))
        res["growth_window"] = len(recent)
    return res


def print_detail(res, heavy):
    print("Chat      %s · %s MB" % (res["session"], res["size_mb"]))
    if not res["calls"]:
        print("No replies with token counts were found in this chat file.")
        return
    print("Latest    %9s tokens re-read by the last reply (%s)" % (format(res["latest"], ","), res["latest_time"]))
    print("Peak      %9s tokens (%s)" % (format(res["peak"], ","), res["peak_time"]))
    print("Replies   %d in total · %d since the last fold · folds seen: %d"
          % (res["calls"], res["calls_since_fold"], res["folds"]))
    line = "Trend     " + " -> ".join(k(x) for x in res["trend"])
    if res["growth_window"]:
        line += "   (%+d tokens per reply over the last %d replies)" % (res["growth_per_call"], res["growth_window"])
    print(line)
    if res["latest"] >= heavy:
        print("Verdict   HEAVY (limit %s). Each further reply re-reads about %s tokens."
              % (format(heavy, ","), k(res["latest"])))
        print("To fold it carefully (notes, full copy, memory quiz), see Context Fold Kit: %s" % FOLD_KIT_URL)
    else:
        print("Verdict   light (limit %s). No fold needed yet." % format(heavy, ","))
    print("Tokens = fresh input + cache read + cache write, as recorded for that reply.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="weigh.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("session", nargs="?", default="latest",
                   help="a .jsonl path, a session id (first characters are enough), or 'latest' "
                        "for the newest chat of the current folder (default: latest)")
    p.add_argument("--projects-dir", help="where Claude Code keeps chat files (default: ~/.claude/projects)")
    p.add_argument("--heavy", type=int, default=HEAVY_TOKENS,
                   help="tokens per reply that count as heavy (default %d)" % HEAVY_TOKENS)
    p.add_argument("--json", action="store_true", help="print the numbers as JSON")
    p.add_argument("--version", action="version", version="Context Weigh " + __version__)
    args = p.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    path = find_session(args.session, args.projects_dir or default_projects_dir())
    if not path:
        print("No chat file found for: %s" % args.session)
        return 2
    try:
        res = measure(path)
    except OSError as e:
        print("Cannot read the chat file: %s" % e)
        return 2
    res["heavy_limit"] = args.heavy
    res["verdict"] = "heavy" if res["latest"] >= args.heavy else "light"
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print_detail(res, args.heavy)
    return 0


if __name__ == "__main__":
    sys.exit(main())
