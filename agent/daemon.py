"""常驻能力（选做）：崩溃续跑 + 完成通知。

思路来自第 2 讲 "可续跑工作流"：每一步 turn 落盘 checkpoint，
新进程从断点接着走，而不是从头再来。发通知这种"副作用"用
"先查发过没有"保证幂等。
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional


class Checkpoint:
    """把 run_agent 的中间状态（已完成的 transcript + 当前步数）落盘。"""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def save(self, step: int, task: str, transcript: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(
                {"step": step, "task": task, "transcript": transcript, "ts": time.time()},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def load(self) -> Optional[dict]:
        if not self.path.exists():
            return None
        return json.loads(self.path.read_text(encoding="utf-8"))

    def clear(self) -> None:
        try:
            self.path.unlink(missing_ok=True)
        except Exception:
            pass


def notify(title: str, message: str, dry_run: bool = False) -> bool:
    """完成通知：尽力而为的系统通知，绝不阻塞主流程。

    dry_run=True 只验证"能力已接好"，不真正弹窗（供 app.inspect 离线生成报告用）。
    """
    if dry_run:
        return True
    try:
        if sys.platform == "win32":
            subprocess.Popen(
                ["powershell", "-NoProfile", "-Command",
                 f"Add-Type -AssemblyName System.Windows.Forms;"
                 f"[System.Windows.Forms.MessageBox]::Show('{message}','{title}') | Out-Null"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            return True
        if sys.platform == "darwin":
            subprocess.Popen(["osascript", "-e", f'display notification "{message}" with title "{title}"'],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        subprocess.Popen(["notify-send", title, message],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False
