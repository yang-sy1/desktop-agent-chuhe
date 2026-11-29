"""Hooks：在固定事件上跑确定性代码（硬约束，不是提示词建议）。

三条（对应作业 3.1 ②）：
1. PreToolUse —— 写 .env / *.pem / *.key 直接拒绝，理由是"密钥不入库"。
2. PreToolUse —— rm -rf / git push --force / git reset --hard 拒绝，并给替代方案。
3. PostToolUse —— write / edit 之后自动跑测试，把失败摘要（不是整段 traceback）回注上下文。

ENABLE_HOOKS=0 时 should_run() 为 False，循环完全退回 v1.0 行为。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from .tools import ToolResult, Workspace


@dataclass
class Denied:
    reason: str
    alternative: str = ""


def _is_secret_path(path: str) -> bool:
    name = str(path).replace("\\", "/").rsplit("/", 1)[-1]
    return name == ".env" or name.endswith((".pem", ".key"))


_DANGEROUS = [
    (re.compile(r"\brm\s+-rf\b"), "递归强删", "用 git clean -nd 先看会删什么，或 git revert"),
    (re.compile(r"\brm\s+-r\b"), "递归删除", "用 git clean -nd 先看会删什么"),
    (re.compile(r"git\s+push\b[^\n]*--force"), "强制推送", "用 git revert 生成一条反向提交，或 --force-with-lease"),
    (re.compile(r"git\s+reset\s+--hard"), "硬重置", "用 git restore 撤销改动，别丢工作区"),
]


def _discover_test_command(ws: Workspace) -> str:
    if (ws.root / "test_stats.py").exists():
        return "python test_stats.py"
    if (ws.root / "pytest.ini").exists() or list(ws.root.glob("test_*.py")):
        return "python -m pytest -q"
    return "python test_stats.py"


def _summarize(result: ToolResult, command: str) -> str:
    if result.ok:
        return f"自动测试通过（{command}）"
    lines = [ln for ln in result.text.splitlines() if ln.strip()]
    tail = lines[-1] if lines else "未知失败"
    return (
        f"自动测试失败（{command}）：\n"
        f"- 用例：{command}\n"
        f"- 实际：{tail}"
    )


class AutotestHook:
    """hook 3 的执行体：只回"哪个用例 / 期望 / 实际"，不回整段 traceback。"""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.history: list[str] = []          # 跨 session 累计 "red"/"green"
        self._sessions: list[list[str]] = []
        self._current: list[str] = []
        self.injected_lines: int = 0          # 回注上下文的摘要总行数

    def begin_session(self) -> None:
        self._current = []

    def end_session(self) -> None:
        if self._current:
            self._sessions.append(self._current)
            self._current = []

    def run(self, ws: Workspace) -> Optional[str]:
        if not self.enabled:
            return None
        command = _discover_test_command(ws)
        result = ws.bash(command)
        verdict = "green" if result.ok else "red"
        self.history.append(verdict)
        self._current.append(verdict)
        summary = _summarize(result, command)
        self.injected_lines += summary.count("\n") + 1
        return summary

    # ---- 报告指标 ----
    @property
    def runs(self) -> int:
        return len(self.history)

    @property
    def red(self) -> int:
        return self.history.count("red")

    @property
    def green(self) -> int:
        return self.history.count("green")

    @property
    def red_to_green(self) -> int:
        n = 0
        for sess in self._sessions:
            for i in range(1, len(sess)):
                if sess[i - 1] == "red" and sess[i] == "green":
                    n += 1
        return n


class HookManager:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.autotest = AutotestHook(enabled)

    # ---- PreToolUse ----
    def pre_tool(self, name: str, args: dict) -> Optional[Denied]:
        if not self.enabled:
            return None
        if name in ("write", "edit") and _is_secret_path(args.get("path", "")):
            return Denied("密钥不入库，用环境变量", "把密钥放进 .env（已被 .gitignore 忽略）或系统环境变量")
        if name == "bash":
            cmd = str(args.get("command", ""))
            for pat, label, alt in _DANGEROUS:
                if pat.search(cmd):
                    return Denied(f"已拦截危险命令（{label}）：{cmd}", alt)
        return None

    # ---- PostToolUse ----
    def post_tool(self, name: str, result: ToolResult, ws: Workspace) -> Optional[str]:
        if not self.enabled:
            return None
        if name not in ("write", "edit") or not result.ok:
            return None
        return self.autotest.run(ws)
