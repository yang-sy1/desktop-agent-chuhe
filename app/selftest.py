"""v1.0 回归自检：四个工具 + 循环护栏 + 新增的技能/hook 测试。

增量作业硬约束 ③：不能破坏 v1.0。交付前跑一遍，全绿才算底座没坏。
"""
from __future__ import annotations

import importlib.util
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_module(mod) -> tuple[int, int]:
    fns = [v for k, v in sorted(vars(mod).items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        try:
            fn()
            passed += 1
            print(f"PASS {fn.__name__}")
        except Exception:
            print(f"FAIL {fn.__name__}")
            traceback.print_exc()
    return passed, len(fns)


def main() -> int:
    modules = [
        _load("test_tools", ROOT / "tests" / "test_tools.py"),
        _load("test_loop", ROOT / "tests" / "test_loop.py"),
    ]
    # 新增的增量测试（存在才跑）
    for name in ("test_skills", "test_hooks"):
        p = ROOT / "tests" / f"{name}.py"
        if p.exists():
            modules.append(_load(name, p))

    total = passed = 0
    for mod in modules:
        p, n = _run_module(mod)
        passed += p
        total += n
    print(f"\n{passed}/{total} passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
