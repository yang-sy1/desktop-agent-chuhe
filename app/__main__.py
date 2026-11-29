"""python -m app 的入口：打印可用的子命令。"""
from __future__ import annotations

import sys


def main() -> int:
    print(
        "用法：\n"
        "  python -m app.selftest                 # 回归自检（v1.0 的四工具 + 循环）\n"
        "  python -m app.inspect skills --out skill_report.json\n"
        "  python -m app.inspect custom --out custom_report.json\n"
        "  python -m app.inspect daemon --out daemon_report.json\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
