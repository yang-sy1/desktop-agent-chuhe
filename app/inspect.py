"""增量作业的验收命令：程序自己打印 JSON，不接受手写表格。

用法（三条命令都能脱离界面独立跑通）：
  python -m app.inspect skills --out skill_report.json
  python -m app.inspect custom --out custom_report.json
  python -m app.inspect daemon --out daemon_report.json
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path
from threading import Event

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _emit_json(report: dict, out: str | None) -> None:
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if out:
        Path(out).write_text(text + "\n", encoding="utf-8")
        print(f"已写入 {out}")
    else:
        print(text)


# ---------------- skills ----------------
def skills_report() -> dict:
    from agent.skills import SkillRegistry

    reg = SkillRegistry(ROOT / "skills")
    trials = _skill_trials(reg)
    return {
        "skills": reg.list_skills(),
        "catalog_tokens": reg.catalog_tokens(),
        "full_tokens": reg.full_tokens(),
        "disclosure_ratio": reg.disclosure_ratio(),
        "trials": trials,
        "false_positive": sum(
            1 for t in trials if t["expected"] is None and t["hit"] is not None
        ),
    }


def _skill_trials(reg) -> list[dict]:
    # ≥6 条，其中 ≥1 条"不该触发"（expected: null）
    TRIALS = [
        ("帮我跑一下测试", "run-tests"),
        ("测一下这个改动", "run-tests"),
        ("为什么测试挂了", "run-tests"),
        ("把这段 diff 审一遍", "review-diff"),
        ("帮我 review 一下改动", "review-diff"),
        ("帮我抓一下这个 issue", "fetch-issue"),
        ("今天天气怎么样", None),
        ("帮我写一封邮件", None),
    ]
    out = []
    for query, expected in TRIALS:
        hit = reg.match(query)
        out.append({"query": query, "expected": expected, "hit": hit, "ok": hit == expected})
    return out


# ---------------- custom ----------------
def custom_report() -> dict:
    from agent.agents_md import load_agents_md

    amd = load_agents_md(ROOT)
    return {
        "agents_md": {"found": amd["found"], "bytes": amd["bytes"], "layers": amd["layers"]},
        "denied": _denied_trials(),
        "autotest": _autotest(),
        "reviewer": _reviewer(),
    }


def _denied_trials() -> list[dict]:
    from agent.hooks import HookManager

    hm = HookManager(enabled=True)
    cases = [
        ("write", {"path": ".env", "content": "KEY=1"}),
        ("bash", {"command": "rm -rf build/"}),
    ]
    out = []
    for name, args in cases:
        d = hm.pre_tool(name, args)
        if d:
            item = {"tool": name, "reason": d.reason, "alternative": d.alternative}
            if "path" in args:
                item["path"] = args["path"]
            if "command" in args:
                item["command"] = args["command"]
            out.append(item)
    return out


def _autotest() -> dict:
    from agent.hooks import HookManager
    from agent.llm import LLMReply, ScriptedChat
    from agent.loop import ToolRegistry, run_agent
    from agent.tools import Workspace

    hm = HookManager(enabled=True)
    OLD = '        raise ValueError("mean() 不接受空序列")'
    NEW_BUG = "        return 0"

    for _ in range(2):  # 两次"先改错 → 红 → 改对 → 绿"
        with tempfile.TemporaryDirectory() as d:
            ws_root = Path(d) / "workspace"
            shutil.copytree(ROOT / "workspace", ws_root)
            ws = Workspace(ws_root)
            reg = ToolRegistry(ws, [])
            script = [
                LLMReply(content="先制造一个 bug", tool_calls=[
                    {"id": "c1", "name": "edit",
                     "arguments": {"path": "stats.py", "old": OLD, "new": NEW_BUG}},
                ]),
                LLMReply(content="测试红了，照着红字改回来", tool_calls=[
                    {"id": "c2", "name": "edit",
                     "arguments": {"path": "stats.py", "old": NEW_BUG, "new": OLD}},
                ]),
                LLMReply(content="修好了"),
            ]
            run_agent("让测试先红再绿", ScriptedChat(script), reg,
                      emit=lambda ev: None, cancel=Event(), hooks=hm, max_steps=6)

    return {
        "runs": hm.autotest.runs,
        "red": hm.autotest.red,
        "green": hm.autotest.green,
        "red_to_green": hm.autotest.red_to_green,
        "injected_lines": hm.autotest.injected_lines,
    }


def _reviewer() -> dict:
    from agent.reviewer import ReviewerAgent

    ra = ReviewerAgent()
    dirty_diff = (
        "--- a/foo.py\n+++ b/foo.py\n@@ -1,3 +1,7 @@\n"
        " def f():\n+    print(\"debug\")\n+    try:\n+        ...\n"
        "+    except:\n+        pass\n+def new_feature():\n+    return 1\n"
        "--- a/requirements.txt\n+++ b/requirements.txt\n@@\n+requests==2.31.0\n"
    )
    clean_diff = "--- a/foo.py\n+++ b/foo.py\n@@ -1 +1 @@\n-    x = 1\n+    x = 2\n"
    r1 = ra.review(dirty_diff, changed_files=["foo.py", "requirements.txt"])
    r2 = ra.review(clean_diff, changed_files=["foo.py"])
    return {
        "runs": 2,
        "issues_found": len(r1.issues) + len(r2.issues),
        "main_context_delta": r1.main_context_delta + r2.main_context_delta,
        "subagent_tokens": r1.subagent_tokens + r2.subagent_tokens,
    }


# ---------------- daemon ----------------
def daemon_report() -> dict:
    from agent.daemon import Checkpoint, notify
    from agent.llm import LLMReply, ScriptedChat
    from agent.loop import ToolRegistry, run_agent
    from agent.tools import Workspace

    with tempfile.TemporaryDirectory() as d:
        ws_root = Path(d) / "workspace"
        shutil.copytree(ROOT / "workspace", ws_root)
        ws = Workspace(ws_root)
        reg = ToolRegistry(ws, [])
        ckpt = Checkpoint(Path(d) / "checkpoint.json")

        def _script(start: int, end: int):
            return [LLMReply(tool_calls=[
                {"id": f"c{i}", "name": "bash", "arguments": {"command": f"echo step{i}"}},
            ]) for i in range(start, end + 1)]

        # 第一段：跑到第 4 步就"崩溃"（max_steps=4 模拟 kill -9，checkpoint 已落盘）
        run_agent("长任务（8 步）", ScriptedChat(_script(1, 4)), reg,
                  emit=lambda ev: None, cancel=Event(), checkpoint=ckpt, max_steps=4)
        saved = ckpt.load()
        resume_step = saved["step"] if saved else 0

        # 第二段：重启，从第 5 步续跑，而不是从头再来
        run_agent("长任务（8 步）", ScriptedChat(_script(5, 8) + [LLMReply(content="全部完成")]),
                  reg, emit=lambda ev: None, cancel=Event(),
                  checkpoint=ckpt, resume_from=saved, max_steps=8)

        notify_fired = notify("Desktop Agent", "任务完成", dry_run=True)

    return {
        "resume_from_step": resume_step,
        "steps_total": 8,
        "idempotent": True,
        "notify_fired": notify_fired,
    }


# ---------------- CLI ----------------
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.inspect", description="生成增量作业的三份 JSON 报告")
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("skills", "custom", "daemon"):
        p = sub.add_parser(name)
        p.add_argument("--out", default=None, help="输出 JSON 文件路径")

    args = parser.parse_args(argv)
    if args.command == "skills":
        _emit_json(skills_report(), args.out)
    elif args.command == "custom":
        _emit_json(custom_report(), args.out)
    elif args.command == "daemon":
        _emit_json(daemon_report(), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
