"""收集工作区的 git diff（只读）。用法：python collect_diff.py [工作区路径]

技能脚本：能被 bash 工具调起来，输出"改了哪些文件 + 具体 diff"。
"""
from __future__ import annotations

import subprocess
import sys


def _run(root: str, args: list[str]) -> str:
    r = subprocess.run(args, capture_output=True, text=True, cwd=root)
    return (r.stdout or "").strip() or (r.stderr or "").strip()


def main() -> None:
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    files = _run(root, ["git", "diff", "--name-only"])
    diff = _run(root, ["git", "diff"])
    print("=== changed files ===")
    print(files or "(无 git 仓库或无改动)")
    print("=== diff ===")
    print(diff or "(无 diff)")


if __name__ == "__main__":
    main()
