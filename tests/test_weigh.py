"""Self-check: build a pretend chat file and weigh it.

Run from the repository folder:  python -B -I -X utf8 tests/test_weigh.py
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "context-weigh", "weigh.py")
spec = importlib.util.spec_from_file_location("weigh", SCRIPT)
weigh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(weigh)


def reply(mid, minute, fresh, cache_read, cache_write=0, sidechain=False):
    return {"type": "assistant", "isSidechain": sidechain, "timestamp": "2026-01-05T10:%02d:00Z" % minute,
            "message": {"id": mid, "content": [{"type": "text", "text": "ok"}],
                        "usage": {"input_tokens": fresh, "cache_read_input_tokens": cache_read,
                                  "cache_creation_input_tokens": cache_write}}}


def write_chat(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(r if isinstance(r, str) else json.dumps(r))
            f.write("\n")


def run_cli(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = weigh.main(list(argv))
    return code, out.getvalue()


def main():
    tmp = tempfile.mkdtemp(prefix="context_weigh_test_")
    try:
        # 1) a chat that grows past the heavy limit
        heavy = os.path.join(tmp, "heavy-chat.jsonl")
        write_chat(heavy, [
            {"type": "user", "message": {"content": "hello"}},
            reply("m1", 1, 10, 20000),
            "this line is not JSON",
            reply("m2", 2, 10, 60000, 1000),
            reply("m2", 2, 10, 60000, 1000),               # same reply stored twice
            reply("side", 3, 5, 900000, sidechain=True),   # a subagent, must not count
            reply("m3", 4, 100, 150000, 4900),
            reply("m4", 5, 50, 120000),
        ])
        res = weigh.measure(heavy)
        assert res["calls"] == 4, res
        assert res["latest"] == 120050, res
        assert res["peak"] == 155000, res
        assert res["trend"] == [20010, 61010, 155000, 120050], res
        assert res["folds"] == 0, res
        code, text = run_cli(heavy)
        assert code == 0
        assert "HEAVY" in text and "120,050" in text and "155,000" in text, text
        assert "context-fold-kit?utm_source=github-readme" in text, text
        code, text = run_cli(heavy, "--json")
        assert json.loads(text)["verdict"] == "heavy", text

        # 2) a chat that was folded: light again, peak remembered
        light = os.path.join(tmp, "light-chat.jsonl")
        write_chat(light, [
            reply("a1", 1, 10, 130000),
            {"type": "system", "subtype": "compact_boundary", "timestamp": "2026-01-05T10:02:00Z"},
            {"type": "user", "isCompactSummary": True, "message": {"content": "summary"}},
            reply("a2", 3, 10, 9000),
            reply("a3", 4, 10, 12000),
        ])
        res = weigh.measure(light)
        assert (res["folds"], res["calls_since_fold"], res["latest"], res["peak"]) == (1, 2, 12010, 130010), res
        assert res["growth_per_call"] == 3000, res
        code, text = run_cli(light)
        assert code == 0 and "light" in text and "HEAVY" not in text and "gumroad" not in text, text
        code, text = run_cli(light, "--heavy", "10000")
        assert "HEAVY" in text, text

        # 3) 'latest' finds the newest chat of the current folder
        projects = os.path.join(tmp, "projects")
        folder = weigh.project_dir_for(os.getcwd(), projects)
        os.makedirs(folder)
        shutil.copy(light, os.path.join(folder, "abc123.jsonl"))
        code, text = run_cli("latest", "--projects-dir", projects)
        assert code == 0 and "abc123.jsonl" in text, text
        code, text = run_cli("abc", "--projects-dir", projects)
        assert code == 0 and "12,010" in text, text

        # 4) nothing to weigh
        empty = os.path.join(tmp, "empty.jsonl")
        write_chat(empty, [{"type": "user", "message": {"content": "hi"}}])
        code, text = run_cli(empty)
        assert code == 0 and "No replies" in text, text
        code, text = run_cli("no-such-chat", "--projects-dir", projects)
        assert code == 2 and "No chat file found" in text, text
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("PASS: 4 groups, all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
